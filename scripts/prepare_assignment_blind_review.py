"""Prepare an outcome-blinded assignment audit; never generate review judgments.

Fixed protocol v1: validation weeks 5–6 only, seed 42, up to four records per
source scheme x recorded-distance band x model-agreement stratum. A separate
four-per-scheme supplement samples missing-primary, confirmed non-initial-rush
records. Sampling weights remain private. Domains are never pooled for accuracy.
The labelled target population is the existing 4,288 retained validation cases,
not all coverage snaps. Reserved assignment-test labels are never loaded.
"""

import argparse
from hashlib import sha256
import html
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import polars as pl

from validate_assignment_rules import PROJECT, KEYS

VERSION, SEED, PER_STRATUM = "assignment-blind-v1", 42, 4
STAGE = PROJECT/"data/staging/assignment_blind_review_2022"
PUBLIC = PROJECT/"reports/assignment_blind_review_2022/public"
PUBLIC_CASE_COLUMNS = ["case_id", "gameId", "playId", "cb_id", "cb_name", "week", "quarter", "gameClock",
                       "possessionTeam", "defensiveTeam", "start_frame", "end_frame", "tracking_status"]
REVIEW_COLUMNS = ["case_id", "reviewer_id", "decision", "primary_receiver_id", "shared_receiver_ids",
                  "evidence_kind", "evidence_reference", "prior_label_exposure", "notes"]
DECISIONS = ["not_reviewed", "single_receiver", "shared", "zone_no_single_receiver", "unclear"]


def digest(path):
    h = sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()


def case_id(game, play, cb):
    return "case_"+sha256(f"{VERSION}:{int(game)}:{int(play)}:{int(cb)}".encode()).hexdigest()[:12]


def draw_strata(frame, keys, seed=SEED, per_stratum=PER_STRATUM):
    if per_stratum < 1 or frame.duplicated(KEYS).any():
        raise ValueError("Need positive sample size and unique CB-play identities")
    rng = np.random.default_rng(seed)
    selected, inventory = [], []
    frame = frame.sort_values(KEYS, kind="stable")
    for values, part in frame.groupby(keys, observed=True, dropna=False, sort=True):
        if not isinstance(values, tuple):
            values = (values,)
        n, population = min(per_stratum, len(part)), len(part)
        take = rng.choice(len(part), size=n, replace=False)
        chosen = part.iloc[take].copy()
        chosen["stratum"] = "|".join(str(v) for v in values)
        chosen["stratum_population"], chosen["stratum_sample"] = population, n
        chosen["inclusion_probability"], chosen["design_weight"] = n/population, population/n
        selected.append(chosen)
        inventory.append({"stratum": chosen.stratum.iloc[0], "population": population, "sample": n})
    if not selected:
        raise ValueError("Empty sampling domain")
    result = pd.concat(selected, ignore_index=True)
    np.testing.assert_allclose(result.design_weight.sum(), len(frame), atol=1e-10)
    return result, pd.DataFrame(inventory)


def sample_cases(predictions, participation):
    if not predictions.week.between(5, 6).all() or not predictions.phase.eq("validation").all():
        raise ValueError("Only validation records may enter the sampling frame")
    if predictions[["assigned_receiver_id", "proposed_receiver_id", "recorded_separation_band", "pff_manZone"]].isna().any(axis=None):
        raise ValueError("Incomplete private stratification fields")
    first, strata = draw_strata(predictions, ["pff_manZone", "recorded_separation_band", "primary_agrees"])
    first["population_domain"] = "labelled_validation"
    strata["population_domain"] = "labelled_validation"
    missing = participation.loc[participation.week.between(5, 6) & participation.primary_receiver_id.isna()
                                & participation.wasInitialPassRusher.eq(0)].copy()
    supplement, other = draw_strata(missing, ["pff_manZone"], seed=SEED+1)
    supplement["assigned_receiver_id"] = np.nan
    supplement["proposed_receiver_id"] = np.nan
    supplement["population_domain"] = "missing_primary_non_initial_rush_validation"
    other["population_domain"] = "missing_primary_non_initial_rush_validation"
    key = pd.concat([first, supplement], ignore_index=True)
    if key.duplicated(KEYS).any():
        raise ValueError("Sampling domains overlap")
    key["case_id"] = [case_id(*row) for row in key[KEYS].to_numpy()]
    if key.case_id.duplicated().any():
        raise ValueError("Opaque case ID collision")
    # Independent shuffle hides source stratum and agreement ordering.
    key = key.sample(frac=1, random_state=SEED+2).reset_index(drop=True)
    return key, pd.concat([strata, other], ignore_index=True)


def neutral_cases(key, plays, names):
    keep = ["case_id"]+KEYS+["week"]
    result = key[keep].merge(plays[["gameId", "playId", "quarter", "gameClock", "possessionTeam", "defensiveTeam"]],
        on=["gameId", "playId"], how="left", validate="many_to_one")
    result["cb_name"] = result.cb_id.map(names)
    if result[["cb_name", "possessionTeam", "defensiveTeam", "quarter", "gameClock"]].isna().any(axis=None):
        raise ValueError("Unresolved reviewer-facing context")
    if not result.week.between(5, 6).all():
        raise ValueError("Reviewer packet would expose reserved or development games")
    return result


def boundaries(cases):
    base = PROJECT/"data/staging/tracking_2022"
    snap = pd.read_parquet(base/"snap_ball_positions.parquet", columns=["gameId", "playId", "frameId"])
    release = pd.read_parquet(base/"release_player_positions.parquet", columns=["gameId", "playId", "frameId"])
    snap, release = snap.drop_duplicates(), release.drop_duplicates()
    snap = snap.loc[~snap.duplicated(["gameId", "playId"], keep=False)].rename(columns={"frameId": "start_frame"})
    release = release.loc[~release.duplicated(["gameId", "playId"], keep=False)].rename(columns={"frameId": "release_frame"})
    result = cases.merge(snap, on=["gameId", "playId"], how="left", validate="many_to_one").merge(
        release, on=["gameId", "playId"], how="left", validate="many_to_one")
    result["end_frame"] = result.release_frame-1
    valid = result.start_frame.notna() & result.end_frame.notna() & result.end_frame.gt(result.start_frame)
    result["tracking_status"] = np.where(valid, "available", "boundary_unavailable_film_required")
    return result.drop(columns="release_frame")


def extract_tracking(cases):
    parts, hashes = [], {}
    for week in sorted(cases.week.unique()):
        if week not in [5, 6]:
            raise ValueError("Attempted raw scan outside validation weeks")
        selected = cases.loc[cases.week.eq(week) & cases.tracking_status.eq("available"),
                             ["gameId", "playId", "start_frame", "end_frame"]].drop_duplicates()
        if selected.duplicated(["gameId", "playId"]).any():
            raise ValueError("Inconsistent boundaries on shared play")
        if selected.empty:
            continue
        selected = selected.astype("int64")
        path = PROJECT/f"data/raw/bdb2025/tracking_week_{week}.csv"
        hashes[str(path.relative_to(PROJECT))] = digest(path)
        points = (pl.scan_csv(path, null_values=["NA", "NaN"])
            .select(["gameId", "playId", "frameId", "nflId", "x", "y", "club", "jerseyNumber"])
            .join(pl.from_pandas(selected).lazy(), on=["gameId", "playId"], how="inner")
            .filter(pl.col("frameId").is_between(pl.col("start_frame"), pl.col("end_frame")))
            .collect().to_pandas())
        if points.duplicated(["gameId", "playId", "frameId", "nflId"]).any():
            raise ValueError("Duplicate reviewer tracking coordinates")
        points["relative_frame"] = points.frameId-points.start_frame
        parts.append(points)
        print(f"Read blinded pre-throw positions for validation week {week}", flush=True)
    if not parts:
        raise ValueError("No available tracking in selected sample")
    return pd.concat(parts, ignore_index=True), hashes


def reviewer_template(cases, reviewer):
    result = pd.DataFrame({"case_id": cases.case_id, "reviewer_id": reviewer, "decision": "not_reviewed",
        "primary_receiver_id": "", "shared_receiver_ids": "", "evidence_kind": "", "evidence_reference": "",
        "prior_label_exposure": "unknown", "notes": ""})
    return result[REVIEW_COLUMNS]


def make_plot(case, points, destination):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.7), layout="constrained")
    for identity, path in points.groupby("nflId", dropna=False, sort=True):
        path = path.sort_values("frameId")
        valid = np.isfinite(path[["x", "y"]]).all(axis=1)
        path = path.loc[valid]
        if path.empty:
            continue
        focal = pd.notna(identity) and int(identity) == int(case.cb_id)
        offense = path.club.iloc[0] == case.possessionTeam
        color = "#111111" if focal else "#bd7137" if offense else "#54889c" if path.club.iloc[0] != "football" else "#999999"
        axes[0].plot(path.x, path.y, color=color, lw=2.5 if focal else 1, alpha=1 if focal else .6)
        axes[0].scatter(path.x.iloc[0], path.y.iloc[0], facecolors="none", edgecolors=color, s=20)
        endpoint = path.loc[path.frameId.eq(case.end_frame)]
        if not endpoint.empty:
            x, y = endpoint.x.iloc[0], endpoint.y.iloc[0]
            axes[1].scatter(x, y, color=color, marker="D" if focal else "o", s=65 if focal else 28)
            jersey = endpoint.jerseyNumber.iloc[0]
            text = "CB" if focal else str(int(jersey)) if pd.notna(jersey) else "ball"
            axes[1].annotate(text, (x, y), xytext=(3, 3), textcoords="offset points", fontsize=7)
    for ax in axes:
        ax.set_aspect("equal", adjustable="datalim")
        ax.set(xlabel="Field x (yards)", ylabel="Field y (yards)")
        ax.grid(alpha=.15)
    axes[0].set_title("Pre-throw paths; hollow marker = snap")
    axes[1].set_title("Final pre-throw frame; labels = jersey numbers")
    fig.suptitle(f"{case.case_id} · {case.cb_name}\nBlack: focal CB · orange: offense · blue: other defense", fontsize=11)
    fig.savefig(destination, dpi=135)
    plt.close(fig)


def write_page(cases, roster):
    cards = []
    for case in cases.itertuples():
        table = roster.loc[roster.case_id.eq(case.case_id), ["nflId", "displayName", "position", "teamAbbr", "jerseyNumber"]]
        image = f'<img src="plots/{case.case_id}.png" alt="Neutral pre-throw positions">' if (PUBLIC/f"plots/{case.case_id}.png").exists() else "<p>Tracking unavailable; independent film is required.</p>"
        cards.append(f'<article id="{case.case_id}"><h2>{case.case_id}: {html.escape(case.cb_name)}</h2>'
            f'<p>Game {case.gameId}, play {case.playId}; Q{case.quarter}, {html.escape(str(case.gameClock))}. '
            f'{html.escape(case.possessionTeam)} offense / {html.escape(case.defensiveTeam)} defense.</p>{image}'
            f'<details><summary>All on-field offensive player IDs</summary>{table.to_html(index=False, escape=True)}</details></article>')
    instructions = '''<h1>Blinded responsibility review</h1>
<p>Judge the focal CB's responsibility at the final pre-throw frame using independent film. Tracking alone cannot establish the play call, switch, zone responsibility or a coverage mistake. All offensive players are listed; choices are not limited to the model's receiver pool.</p>
<p>Reviewers work independently. Do not inspect source labels, model proposals, earlier labelled diagnostic plots or another reviewer's answers. Record prior exposure honestly. Previously exposed or tracking-only judgments remain descriptive and do not enter independent-film validation.</p>
<p>Use a copy of <a href="reviewer_A.csv">reviewer_A.csv</a> or <a href="reviewer_B.csv">reviewer_B.csv</a>. Enter a unique reviewer ID and keep the opaque case IDs. Save completed files in the separate completed_reviews directory. Unfilled templates are not evidence.</p>
<ul><li>single_receiver: enter the primary NFL player ID.</li><li>shared: enter a JSON list of at least two offensive IDs; a primary ID is optional if independently identifiable.</li><li>zone_no_single_receiver or unclear: leave receiver IDs empty and explain the judgment.</li><li>evidence_kind: film, tracking_only or other. Give a specific evidence reference.</li><li>prior_label_exposure: no, yes or unknown. All completed judgments require notes.</li></ul>
<p>The sample deliberately includes difficult cases. Its raw proportions are not population error rates; sampling weights and source/model comparisons are available only in the separate analyst analysis.</p>'''
    page = '<!doctype html><html lang="en"><meta charset="utf-8"><title>Blinded responsibility review</title><style>body{font:16px system-ui;max-width:1100px;margin:36px auto;padding:0 18px;color:#20313b}article{border-top:1px solid #ccd5db;margin-top:32px;padding-top:18px}img{width:100%}table{border-collapse:collapse;font-size:13px}td,th{padding:5px 10px;border:1px solid #ccd5db}a{color:#147d92}li{margin:8px 0}</style>'
    (PUBLIC/"index.html").write_text(page+instructions+"".join(cards)+"</html>")


def build(rebuild=False):
    manifest_path = STAGE/"manifest.json"
    if manifest_path.exists() and not rebuild:
        manifest = verify_packet()
        print("Reusing the frozen blinded packet; completed reviews are preserved.")
        return manifest
    inputs = [PROJECT/"data/staging/assignment_movement_2022/movement_dev_validation_predictions.parquet",
        PROJECT/"data/processed/study_selection_2022/participation_records.parquet",
        PROJECT/"data/raw/bdb2025/players.csv", PROJECT/"data/raw/bdb2025/plays.csv",
        PROJECT/"data/raw/bdb2025/player_play.csv", PROJECT/"data/staging/tracking_2022/snap_ball_positions.parquet",
        PROJECT/"data/staging/tracking_2022/release_player_positions.parquet",
        PROJECT/"scripts/prepare_assignment_blind_review.py"]
    predictions = pd.read_parquet(inputs[0], filters=[("phase", "==", "validation")])
    participation = pd.read_parquet(inputs[1], filters=[("week", ">=", 5), ("week", "<=", 6)])
    if len(predictions) != 4288:
        raise ValueError("Frozen validation frame changed")
    key, strata = sample_cases(predictions, participation)
    plays = pd.read_csv(inputs[3], usecols=["gameId", "playId", "quarter", "gameClock", "possessionTeam", "defensiveTeam"])
    people = pd.read_csv(inputs[2], usecols=["nflId", "displayName", "position"])
    cases = boundaries(neutral_cases(key, plays, people.set_index("nflId").displayName))
    tracking, raw_hashes = extract_tracking(cases)
    players = pd.read_csv(inputs[4], usecols=["gameId", "playId", "nflId", "teamAbbr"])
    roster = cases[["case_id", "gameId", "playId", "possessionTeam"]].merge(players, on=["gameId", "playId"], validate="many_to_many")
    roster = roster.loc[roster.teamAbbr.eq(roster.possessionTeam)].merge(people, on="nflId", validate="many_to_one")
    jerseys = tracking.loc[tracking.nflId.notna(), ["gameId", "playId", "nflId", "jerseyNumber"]].drop_duplicates()
    if jerseys.duplicated(["gameId", "playId", "nflId"]).any():
        raise ValueError("Changing jersey number in selected pre-throw frames")
    roster = roster.merge(jerseys, on=["gameId", "playId", "nflId"], how="left", validate="many_to_one")
    STAGE.mkdir(parents=True, exist_ok=True)
    (STAGE/"completed_reviews").mkdir(exist_ok=True)
    (PUBLIC/"plots").mkdir(parents=True, exist_ok=True)
    key.to_parquet(STAGE/"analyst_key.parquet", index=False)
    strata.to_csv(STAGE/"sampling_strata.csv", index=False)
    cases[PUBLIC_CASE_COLUMNS].to_csv(PUBLIC/"cases.csv", index=False)
    roster[["case_id", "nflId", "displayName", "position", "teamAbbr", "jerseyNumber"]].to_csv(PUBLIC/"offensive_players.csv", index=False)
    tracking.to_parquet(PUBLIC/"prethrow_positions.parquet", index=False)
    for reviewer in ["A", "B"]:
        reviewer_template(cases, reviewer).to_csv(PUBLIC/f"reviewer_{reviewer}.csv", index=False)
    for i, case in enumerate(cases.itertuples()):
        points = tracking.loc[tracking.gameId.eq(case.gameId) & tracking.playId.eq(case.playId)]
        if not points.empty:
            make_plot(case, points, PUBLIC/f"plots/{case.case_id}.png")
        if (i+1) % 20 == 0:
            print(f"Rendered {i+1}/{len(cases)} neutral review cases", flush=True)
    write_page(cases, roster)
    manifest = {"protocol": VERSION, "seed": SEED, "cases_per_occupied_stratum": PER_STRATUM,
        "validation_weeks": [5, 6], "cases": len(cases), "unique_plays": len(cases[["gameId", "playId"]].drop_duplicates()),
        "population_domains": strata.groupby("population_domain")[["population", "sample"]].sum().to_dict("index"),
        "film_reviews_completed_at_packet_creation": 0, "assignment_final_test_scored": False, "source_labels_changed": False,
        "public_fields_checked": PUBLIC_CASE_COLUMNS,
        "source_hashes": {str(p.relative_to(PROJECT)): digest(p) for p in inputs} | raw_hashes,
        "private_output_hashes": {str(p.relative_to(PROJECT)): digest(p) for p in [STAGE/"analyst_key.parquet", STAGE/"sampling_strata.csv"]},
        "public_output_hashes": {str(p.relative_to(PROJECT)): digest(p) for p in sorted(PUBLIC.rglob("*")) if p.is_file()},
        "limitations": ["Independent judgments have not been supplied; this packet is not film verification.",
            "Source-labelled validation cases and missing-primary cases are distinct sampling domains.",
            "Known sampling weights address deliberate stratum oversampling, not reviewer nonresponse or imperfect film interpretation.",
            "Tracking exposes physical paths, not the play call; tracking-only judgments do not qualify as independent film evidence.",
            "The reserved assignment final-test weeks are not reviewed or scored.",
            "Analyst key is outside the public packet; do not distribute it to blinded reviewers."]}
    manifest_path.write_text(json.dumps(manifest, indent=2)+"\n")
    return manifest


def verify_packet():
    manifest = json.loads((STAGE/"manifest.json").read_text())
    for group in ["source_hashes", "private_output_hashes", "public_output_hashes"]:
        for relative, expected in manifest[group].items():
            if digest(PROJECT/relative) != expected:
                raise ValueError(f"Frozen review packet changed: {relative}")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", action="store_true", help="Rebuild reference packet only; completed_reviews is never overwritten")
    print(json.dumps(build(parser.parse_args().rebuild), indent=2))
