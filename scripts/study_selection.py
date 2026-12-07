"""Missing-responsibility audit and targeting sensitivity on all CB pass records.

Frozen extension: retain the existing 68/71 cohorts and add an exposure-defined
cohort with >=50 early measured assignments and >=50 later pass participations.
Report ALL eligible CB pass participations and the explicitly source-confirmed
non-initial-pass-rusher subset separately. Neither denominator is labeled a
verified census of coverage snaps. No unrecorded matchup is inferred.

Per-CB target fractions are bounded by assigning every unknown primary-target
status to zero or one. OLS slope extrema optimize over the resulting marginal
rate box; they are outer bounds when additional football/play constraints apply.
Correlations at all-zero/all-one scenarios are NOT correlation bounds. Shared
game-weight draws reuse the existing refitted early positioning measurements.
"""

from hashlib import sha256
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from study_config import DRAWS, SEED, OPPORTUNITY_MINIMUM
from study_positioning import aggregate, divide
from study_provenance import verify_fingerprint
from validate_assignment_rules import PROJECT

KEYS = ["gameId", "playId", "cb_id"]


def label_primary_status(rows):
    """Missing responsibility or intended target is unknown, never untargeted."""
    required = ["primary_receiver_id", "intended_target_id"]
    for column in required:
        known = rows[column].dropna()
        if not np.isfinite(known).all() or known.le(0).any() or known.mod(1).ne(0).any():
            raise ValueError(f"Invalid source player ID: {column}")
    known = rows[required].notna().all(axis=1)
    return rows.primary_receiver_id.eq(rows.intended_target_id).astype("boolean").where(known)


def slope_box(x, lower, upper, controls=None):
    """Exact min/max OLS slopes over marginal outcome intervals.

    With controls, the Frisch-Waugh residual of x supplies the linear weights.
    These are algebraic missing-label bounds, not uncertainty intervals or causal
    effects. They need not be jointly attainable under extra shared-play rules.
    """
    x, lower, upper = [np.asarray(v, float) for v in [x, lower, upper]]
    if x.ndim != 1 or lower.shape != x.shape or upper.shape != x.shape or len(x) < 3:
        raise ValueError("Need aligned vectors with at least three CBs")
    if not np.isfinite(np.column_stack([x, lower, upper])).all() or (lower > upper).any():
        raise ValueError("Invalid rate intervals or score")
    c = np.ones((len(x), 1)) if controls is None else np.column_stack([np.ones(len(x)), np.asarray(controls, float)])
    if c.ndim != 2 or c.shape[0] != len(x) or not np.isfinite(c).all():
        raise ValueError("Invalid controls")
    residual = x-c@np.linalg.lstsq(c, x, rcond=None)[0]
    denominator = residual@residual
    if denominator <= 1e-12:
        return {"slope_lower": np.nan, "slope_upper": np.nan}
    weights = residual/denominator
    minimum = np.where(weights >= 0, lower, upper)
    maximum = np.where(weights >= 0, upper, lower)
    return {"slope_lower": float(weights@minimum), "slope_upper": float(weights@maximum)}


def verify_credit(rows, context, bridge):
    """Verify all CB INT credit, including records without matched targets."""
    ctx = context.loc[context.bdb_game_id.notna()].copy()
    ctx["gameId"] = pd.to_numeric(ctx.bdb_game_id, errors="raise").astype("int64")
    ctx = ctx.rename(columns={"play_id": "playId"})
    flags = ctx[["complete_pass", "incomplete_pass", "interception"]].eq(1)
    ctx["pbp_outcome"] = flags.idxmax(axis=1).map({"complete_pass": "C", "incomplete_pass": "I", "interception": "IN"}).where(flags.sum(axis=1).eq(1))
    result = rows.merge(ctx[["gameId", "playId", "pbp_outcome", "receiver_player_id", "interception_player_id"]],
                        on=["gameId", "playId"], how="left", validate="many_to_one")
    if bridge.nfl_id.duplicated().any():
        raise ValueError("Duplicate numeric player-ID bridge")
    lookup = bridge.set_index("nfl_id").gsis_id
    result["cb_gsis_id"] = result.cb_id.map(lookup)
    result["intended_target_gsis_id"] = result.intended_target_id.map(lookup)
    result["pbp_outcome_agrees"] = result.passResult.eq(result.pbp_outcome).astype("boolean").where(result.pbp_outcome.notna())
    is_int = result.pbp_outcome.eq("IN")
    known = (result.pbp_outcome.isin(["C", "I"])) | (is_int & result.cb_gsis_id.notna() & result.interception_player_id.notna())
    pbp_credit = is_int & result.cb_gsis_id.eq(result.interception_player_id)
    result["pbp_CB_credit_agrees"] = result.hadInterception.eq(pbp_credit.astype(int)).astype("boolean").where(known)
    known_target = result.intended_target_gsis_id.notna() & result.receiver_player_id.notna()
    result["pbp_target_identity_agrees"] = result.intended_target_gsis_id.eq(result.receiver_player_id).astype("boolean").where(known_target)
    for column in ["pbp_outcome_agrees", "pbp_CB_credit_agrees", "pbp_target_identity_agrees"]:
        if result[column].eq(False).any():
            raise ValueError(f"Confirmed source/PBP disagreement: {column}")
    return result


def prepare_participation():
    raw = PROJECT/"data/raw/bdb2025"
    stage = PROJECT/"data/staging/study_completion_2022"
    prepared = json.loads((stage/"metadata.json").read_text())
    for group in ["source_hashes", "output_hashes"]:
        for relative, expected in prepared[group].items():
            if sha256((PROJECT/relative).read_bytes()).hexdigest() != expected:
                raise ValueError(f"Changed study source: {relative}")
    columns = ["gameId", "playId", "nflId", "teamAbbr", "wasTargettedReceiver", "hadInterception",
               "pff_primaryDefensiveCoverageMatchupNflId", "pff_secondaryDefensiveCoverageMatchupNflId",
               "pff_defensiveCoverageAssignment", "wasInitialPassRusher"]
    participants = pd.read_csv(raw/"player_play.csv", usecols=columns)
    people = pd.read_csv(raw/"players.csv", usecols=["nflId", "position", "displayName"])
    games = pd.read_csv(raw/"games.csv", usecols=["gameId", "week"])
    plays = pd.read_csv(raw/"plays.csv", usecols=["gameId", "playId", "defensiveTeam", "possessionTeam",
        "passResult", "playNullifiedByPenalty", "qbSpike", "pff_manZone", "timeToThrow"])
    if participants.duplicated(["gameId", "playId", "nflId"]).any():
        raise ValueError("Duplicate raw player-play")
    targets = participants.loc[participants.wasTargettedReceiver.eq(1), ["gameId", "playId", "nflId", "teamAbbr"]].rename(
        columns={"nflId": "intended_target_id", "teamAbbr": "intended_target_team"})
    if targets.duplicated(["gameId", "playId"]).any():
        raise ValueError("Multiple source-target flags on a play")
    eligible = plays.loc[plays.passResult.isin(["C", "I", "IN"])
                          & plays.playNullifiedByPenalty.eq("N") & plays.qbSpike.eq(False)]
    rows = participants.merge(people.loc[people.position.eq("CB")], on="nflId", validate="many_to_one")
    rows = rows.merge(eligible, on=["gameId", "playId"], validate="many_to_one")
    rows = rows.loc[rows.teamAbbr.eq(rows.defensiveTeam)].rename(columns={"nflId": "cb_id", "displayName": "cb_name",
        "pff_primaryDefensiveCoverageMatchupNflId": "primary_receiver_id",
        "pff_secondaryDefensiveCoverageMatchupNflId": "secondary_receiver_id"})
    rows = rows.merge(games, on="gameId", validate="many_to_one").merge(targets, on=["gameId", "playId"], how="left", validate="many_to_one")
    if (rows.intended_target_id.notna() & rows.intended_target_team.ne(rows.possessionTeam)).any():
        raise ValueError("Target flag belongs to non-offensive player")
    rows["primary_target_status"] = label_primary_status(rows)
    rows["primary_recorded"] = rows.primary_receiver_id.notna()
    rows["intended_target_known"] = rows.intended_target_id.notna()
    rows["target_status_known"] = rows.primary_target_status.notna()
    rows["confirmed_primary_target"] = rows.primary_target_status.eq(True).fillna(False)
    rows["confirmed_primary_untargeted"] = rows.primary_target_status.eq(False).fillna(False)
    rows["unknown_primary_target"] = rows.primary_target_status.isna()
    rows["unknown_reason"] = np.select([
        rows.primary_receiver_id.isna() & rows.intended_target_id.isna(),
        rows.primary_receiver_id.isna(), rows.intended_target_id.isna()],
        ["missing responsibility and intended target", "missing primary responsibility", "missing intended target"], default="known")
    assignments = pd.read_parquet(stage/"assignments.parquet")
    measurement = assignments[KEYS+["assignment_targeted", "candidate_usable", "receiver_depth_available", "target_choice_eligible"]]
    rows = rows.merge(measurement, on=KEYS, how="left", validate="one_to_one", indicator="assignment_join")
    rows["measured_positioning_eligible"] = rows.candidate_usable.eq(True).fillna(False) & rows.receiver_depth_available.eq(True).fillna(False) & rows.passResult.isin(["C", "I"])
    matched = rows.assignment_join.eq("both")
    if not rows.loc[matched, "primary_target_status"].equals(rows.loc[matched, "assignment_targeted"].astype("boolean")):
        # Series names differ; compare values and missingness explicitly.
        a, b = rows.loc[matched, "primary_target_status"], rows.loc[matched, "assignment_targeted"]
        if not (a.isna().to_numpy() == b.isna().to_numpy()).all() or not a.dropna().astype(bool).eq(b.dropna().astype(bool)).all():
            raise ValueError("Primary target labels disagree with existing preparation")
    baseline = pd.read_parquet(stage/"participation.parquet")
    pd.testing.assert_frame_equal(rows[KEYS+["hadInterception"]].sort_values(KEYS).reset_index(drop=True),
        baseline[KEYS+["hadInterception"]].sort_values(KEYS).reset_index(drop=True), check_dtype=False)
    if len(rows) != 23715 or rows.primary_recorded.sum() != len(assignments):
        raise ValueError("Source participation or primary-assignment scope changed")
    context_path = next(PROJECT/p for p in prepared["source_hashes"] if p.endswith("/play_context_2022.parquet"))
    bridge_path = next(PROJECT/p for p in prepared["source_hashes"] if p.endswith("/player_id_crosswalk.parquet"))
    rows = verify_credit(rows, pd.read_parquet(context_path), pd.read_parquet(bridge_path))
    return rows


def scope_masks(rows):
    return {"all_eligible_CB_pass_participations": np.ones(len(rows), bool),
            "source_confirmed_non_initial_pass_rushers": rows.wasInitialPassRusher.eq(0).to_numpy()}


def summarize_counts(rows, ids, games, weights):
    return pd.DataFrame(aggregate(rows, ids, games, np.column_stack([
        np.ones(len(rows)), rows.confirmed_primary_target, rows.confirmed_primary_untargeted,
        rows.unknown_primary_target, rows.primary_recorded, rows.measured_positioning_eligible,
        rows.pff_manZone.eq("Man"), rows.pff_manZone.isna()]), weights), index=ids,
        columns=["participations", "known_targets", "known_untargeted", "unknown_target_status",
                 "primary_recorded", "measured_positioning", "man_records", "unknown_scheme_records"])


def with_rates(counts):
    result = counts.copy()
    values = result[["participations", "known_targets", "known_untargeted", "unknown_target_status"]].to_numpy(float)
    if not np.isfinite(values).all() or (values < 0).any():
        raise ValueError("Need finite nonnegative participation counts")
    if not np.allclose(values[:, 0], values[:, 1:].sum(axis=1), atol=1e-9, rtol=1e-12):
        raise ValueError("Known target, known untargeted and unknown counts must partition participation")
    s, k, u = [result[c].to_numpy() for c in ["participations", "known_targets", "unknown_target_status"]]
    result["target_pct_lower"] = 100*divide(k, s)
    result["target_pct_upper"] = 100*divide(k+u, s)
    result["target_pct_known_only"] = 100*divide(k, s-u)
    result["primary_recorded_pct"] = 100*divide(result.primary_recorded.to_numpy(), s)
    result["unknown_target_pct"] = 100*divide(u, s)
    result["man_share"] = divide(result.man_records.to_numpy(), s)
    result["unknown_scheme_share"] = divide(result.unknown_scheme_records.to_numpy(), s)
    return result


def audit_tables(rows):
    records = []
    for scope, mask in scope_masks(rows).items():
        part = rows.loc[mask].copy()
        part["period"] = np.where(part.week.le(4), "early", "late")
        for by in ["period", "week", "pff_manZone", "passResult", "pff_defensiveCoverageAssignment", "unknown_reason"]:
            summary = part.groupby(by, dropna=False).agg(participations=("cb_id", "size"),
                primary_recorded=("primary_recorded", "sum"), target_status_known=("target_status_known", "sum"),
                confirmed_primary_targets=("confirmed_primary_target", "sum"),
                unknown_primary_target=("unknown_primary_target", "sum"),
                eligible_positioning=("measured_positioning_eligible", "sum"), actual_CB_INTs=("hadInterception", "sum"))
            for value, counts in summary.iterrows():
                records.append({"scope": scope, "stratifier": by, "level": str(value), **counts.to_dict()})
    return pd.DataFrame(records)


def write_notebook(output):
    cells = []
    def add(source, kind="code"):
        c = {"cell_type": kind, "id": f"selection-{len(cells):03d}", "metadata": {}, "source": source.splitlines(keepends=True)}
        if kind == "code":
            c.update(execution_count=None, outputs=[])
        cells.append(c)
    add("# Assignment completeness and missing-target sensitivity\n", "markdown")
    add('''from pathlib import Path
import json
import pandas as pd
from IPython.display import display, Image
PROJECT = Path.cwd() if (Path.cwd()/"pyproject.toml").exists() else Path.cwd().parent
OUT = PROJECT/"data/processed/study_selection_2022"
metadata = json.loads((OUT/"metadata.json").read_text())
display(pd.Series(metadata["scope_counts"]).to_frame("records"))
''')
    for file in ["participation_audit.csv", "targeting_by_cb.csv", "targeting_slope_bounds.csv", "cohort_support.csv"]:
        add(f'print("{file}")\ndisplay(pd.read_csv(OUT/"{file}"))\n')
    add('display(Image(filename=str(PROJECT/"reports/figures/study_selection_2022/assignment_completeness.png")))\n')
    add('display(Image(filename=str(PROJECT/"reports/figures/study_selection_2022/targeting_slope_bounds.png")))\n')
    notebook = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.12"}}, "nbformat": 4, "nbformat_minor": 5}
    path = PROJECT/"notebooks/11_assignment_selection_sensitivity.ipynb"
    path.write_text(json.dumps(notebook, indent=1)+"\n")


def run(repetitions=DRAWS, seed=SEED):
    if repetitions < 2:
        raise ValueError("Need at least two draws")
    prior = PROJECT/"data/processed/study_completion_2022"
    position_metadata = json.loads((prior/"positioning_metadata.json").read_text())
    verify_fingerprint(position_metadata)
    if position_metadata["seed"] != seed or position_metadata["draws"] < repetitions:
        raise ValueError("Need enough matching refitted positioning draws")
    rows = prepare_participation()
    ids = pd.Index(sorted(rows.cb_id.unique()), name="cb_id")
    games = pd.Index(sorted(rows.gameId.unique()))
    early_games = pd.Index(sorted(rows.loc[rows.week.le(4), "gameId"].unique()))
    late_games = pd.Index(sorted(rows.loc[rows.week.ge(5), "gameId"].unique()))
    if set(early_games) & set(late_games):
        raise ValueError("Overlapping periods")
    score_point = pd.read_parquet(prior/"positioning_by_cb.parquet").set_index("cb_id")
    score_draws = np.load(prior/"positioning_measurement_draws.npz")
    score_ids = pd.Index(score_draws["cb_ids"], name="cb_id")
    if not score_ids.equals(score_point.index):
        raise ValueError("Score identity order mismatch")
    score_column = list(score_draws["measurements"]).index("early_mean")
    full_weights = np.ones(len(games))
    point_counts = {scope: with_rates(summarize_counts(rows.loc[mask & rows.week.ge(5)], ids, games, full_weights))
                    for scope, mask in scope_masks(rows).items()}
    cohort_names = ["original_period_68", "opportunity_50"]
    cohorts = {key: pd.Index(position_metadata["cohorts"][key]) for key in cohort_names}
    physical = point_counts["all_eligible_CB_pass_participations"].participations
    eligible = score_point.early_assignments.reindex(ids, fill_value=0).ge(OPPORTUNITY_MINIMUM) & physical.ge(OPPORTUNITY_MINIMUM)
    cohorts["participation_50"] = ids[eligible]
    fixed = {}
    for scope, counts in point_counts.items():
        for name, cohort in cohorts.items():
            valid = counts.reindex(cohort).participations.gt(0) & score_point.reindex(cohort).early_mean.notna()
            fixed[(scope, name)] = cohort[valid]

    def statistics(counts_by_scope, score):
        records = []
        for (scope, name), cohort in fixed.items():
            table = counts_by_scope[scope].reindex(cohort)
            x = score.reindex(cohort).to_numpy(float)
            for adjustment in ["unadjusted", "scheme_mix_diagnostic"]:
                controls = None if adjustment == "unadjusted" else table[["man_share", "unknown_scheme_share"]].to_numpy()
                bounds = slope_box(x, table.target_pct_lower, table.target_pct_upper, controls)
                known = np.isfinite(table.target_pct_known_only)
                known_slope = np.nan
                if known.sum() >= 3:
                    known_c = None if controls is None else controls[known]
                    value = table.target_pct_known_only.to_numpy()[known]
                    known_slope = slope_box(x[known], value, value, known_c)["slope_lower"]
                for statistic, value in bounds.items():
                    records.append({"scope": scope, "cohort": name, "adjustment": adjustment,
                        "statistic": statistic, "CBs": len(cohort), "estimate": value})
                records.append({"scope": scope, "cohort": name, "adjustment": adjustment,
                                "statistic": "known_only_slope", "CBs": int(known.sum()), "estimate": known_slope})
        return records

    point = statistics(point_counts, score_point.early_mean)
    sampled = []
    rng = np.random.default_rng(seed)
    # Preaggregate game/CB counts once: each draw only changes game weights.
    blocks = {}
    columns = None
    for scope, mask in scope_masks(rows).items():
        late = rows.loc[mask & rows.week.ge(5)]
        by_game = []
        for game in games:
            table = summarize_counts(late.loc[late.gameId.eq(game)], ids, games, full_weights)
            columns = list(table.columns)
            by_game.append(table.to_numpy())
        blocks[scope] = np.asarray(by_game)
    for i in range(repetitions):
        weights = np.ones(len(games))
        for group in [early_games, late_games]:
            weights[games.get_indexer(group)] = rng.dirichlet(np.ones(len(group)))*len(group)
        current = {scope: with_rates(pd.DataFrame(np.einsum("g,gck->ck", weights, block), index=ids, columns=columns))
                   for scope, block in blocks.items()}
        score = pd.Series(score_draws["draws"][i, :, score_column], index=score_ids)
        sampled.extend(record | {"draw": i} for record in statistics(current, score))
    output = PROJECT/"data/processed/study_selection_2022"
    output.mkdir(parents=True, exist_ok=True)
    rows.to_parquet(output/"participation_records.parquet", index=False)
    audit = audit_tables(rows)
    audit.to_csv(output/"participation_audit.csv", index=False)
    by_cb = pd.concat([table.reset_index().assign(scope=scope) for scope, table in point_counts.items()], ignore_index=True)
    by_cb.to_csv(output/"targeting_by_cb.csv", index=False)
    draws = pd.DataFrame(sampled)
    keys = ["scope", "cohort", "adjustment", "statistic"]
    bands = draws.groupby(keys).estimate.agg(valid_draws="count").reset_index()
    grouped = draws.groupby(keys).estimate
    bands["credible_lower_95"], bands["credible_upper_95"] = grouped.quantile(.025).to_numpy(), grouped.quantile(.975).to_numpy()
    summary = pd.DataFrame(point).merge(bands, on=keys, validate="one_to_one")
    summary["undefined_draws"] = repetitions-summary.valid_draws
    endpoint_groups = pd.DataFrame(point).loc[lambda d: d.statistic.isin(["slope_lower", "slope_upper"])].pivot(
        index=["scope", "cohort", "adjustment"], columns="statistic", values="estimate")
    endpoint_groups["point_identification_status"] = np.select(
        [endpoint_groups.slope_lower.gt(0), endpoint_groups.slope_upper.lt(0)],
        ["positive throughout marginal-rate box", "negative throughout marginal-rate box"],
        default="zero or both signs permitted by marginal-rate box")
    summary = summary.merge(endpoint_groups[["point_identification_status"]].reset_index(),
                            on=["scope", "cohort", "adjustment"], validate="many_to_one")
    summary.to_csv(output/"targeting_slope_bounds.csv", index=False)
    draws.to_parquet(output/"targeting_slope_bound_draws.parquet", index=False)
    support = pd.DataFrame([{"scope": scope, "cohort": name, "original_CBs": len(cohorts[name]), "analyzed_CBs": len(cohort),
                            "cb_id": int(cb)} for (scope, name), cohort in fixed.items() for cb in cohort])
    support.to_csv(output/"cohort_support.csv", index=False)
    plot(audit, summary)
    code = PROJECT/"scripts/study_selection.py"
    paths = [code, PROJECT/"scripts/study_config.py", PROJECT/"scripts/study_positioning.py",
             PROJECT/"data/staging/study_completion_2022/metadata.json", prior/"positioning_metadata.json",
             prior/"positioning_by_cb.parquet", prior/"positioning_measurement_draws.npz"]
    prepared = json.loads((PROJECT/"data/staging/study_completion_2022/metadata.json").read_text())
    metadata = {"season": 2022, "weeks": [1, 9], "draws": repetitions, "seed": seed,
        "scope_counts": {"CB_pass_participations": len(rows), "primary_recorded": int(rows.primary_recorded.sum()),
            "primary_target_status_known": int(rows.target_status_known.sum()),
            "unknown_primary_target": int(rows.unknown_primary_target.sum()), "actual_CB_INTs": int(rows.hadInterception.sum())},
        "cohort_memberships": {k: [int(cb) for cb in v] for k, v in cohorts.items()},
        "unknown_PBP_verification": {c: int(rows[c].isna().sum()) for c in [
            "pbp_outcome_agrees", "pbp_CB_credit_agrees", "pbp_target_identity_agrees"]},
        "verified_CB_INT_credits": int(rows.loc[rows.pbp_CB_credit_agrees.eq(True), "hadInterception"].sum()),
        "source_hashes": prepared["source_hashes"] | prepared["output_hashes"] | {
            str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest() for p in paths},
        "output_hashes": {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
                          for p in sorted(output.iterdir()) if p.name != "metadata.json"},
        "assignment_final_test_scored": False, "responsibility_labels_changed": False,
        "limitations": ["Pass participation and non-initial-pass-rusher participation are not verified coverage-snap denominators.",
            "Slope extrema are exact over marginal rate boxes, conservative when additional shared-play/football constraints apply.",
            "Identification endpoints and their conditional game-weight bands are different quantities; not a causal-effect interval.",
            "Known-only slope selects records with available labels; it is a diagnostic, not correction for missingness.",
            "Scheme mix is a diagnostic control, not proof that scheme or target selection is causally removed.",
            "All-zero/all-one unknown-label correlations would not bound all possible correlations; no such claim is made.",
            "No new receiver-CB matches are inferred. Film and independent tracking replication remain unresolved."]}
    (output/"metadata.json").write_text(json.dumps(metadata, indent=2)+"\n")
    write_notebook(output)
    return summary


def plot(audit, summary):
    directory = PROJECT/"reports/figures/study_selection_2022"
    directory.mkdir(parents=True, exist_ok=True)
    group = audit.loc[audit.scope.eq("all_eligible_CB_pass_participations") & audit.stratifier.eq("pff_manZone")]
    fig, ax = plt.subplots(figsize=(7, 4), layout="constrained")
    ax.bar(group.level, 100*group.primary_recorded/group.participations, color="#147d92")
    ax.set(xlabel="Source scheme", ylabel="Recorded primary responsibility (%)", ylim=(0, 105),
           title="Assignment availability among all eligible CB pass participations")
    for suffix in ["png", "svg"]:
        fig.savefig(directory/f"assignment_completeness.{suffix}", dpi=180)
    plt.close(fig)


    group = summary.loc[summary.adjustment.eq("unadjusted") & summary.statistic.isin(["slope_lower", "slope_upper"])]
    fig, ax = plt.subplots(figsize=(9, 4.5), layout="constrained")
    labels = []
    for i, ((scope, cohort), bounds) in enumerate(group.groupby(["scope", "cohort"])):
        b = bounds.set_index("statistic")
        ax.plot([b.loc["slope_lower", "estimate"], b.loc["slope_upper", "estimate"]], [i, i], lw=4, color="#147d92")
        labels.append(f"{cohort}: {'all pass records' if scope.startswith('all_') else 'non-initial rushers'}")
    ax.set_yticks(range(len(labels)), labels, fontsize=9)
    ax.axvline(0, color="#89939a", ls="--", lw=1)
    ax.set(xlabel="Target-percentage slope per yard of early adjusted separation",
           title="Missing-label slope bounds; lines show point identification intervals")
    for suffix in ["png", "svg"]:
        fig.savefig(directory/f"targeting_slope_bounds.{suffix}", dpi=180)
    plt.close(fig)


def verify_saved():
    """Reject stale inputs or outputs before including this stage in a handoff."""
    path = PROJECT/"data/processed/study_selection_2022/metadata.json"
    metadata = json.loads(path.read_text())
    for group in ["source_hashes", "output_hashes"]:
        for relative, expected in metadata[group].items():
            if sha256((PROJECT/relative).read_bytes()).hexdigest() != expected:
                raise ValueError(f"Changed selection-audit dependency: {relative}")
    return metadata


if __name__ == "__main__":
    print(run().to_string(index=False))
