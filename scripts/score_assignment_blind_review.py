"""Import independent judgments and score the frozen blinded audit.

Run after placing completed CSV copies in the private completed_reviews folder.
No film judgments are manufactured. Tracking-only or previously exposed reviews
are retained as descriptive records and excluded from independent-film scoring.
Two independent matching judgments form consensus; disagreements require an
explicit, separate film adjudication. Source labels are never rewritten.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from prepare_assignment_blind_review import (STAGE, PUBLIC, REVIEW_COLUMNS, DECISIONS, verify_packet, digest)


def player_id(value):
    value = str(value).strip()
    if not value:
        return None
    try:
        number = float(value)
    except ValueError as error:
        raise ValueError(f"Invalid NFL player ID: {value}") from error
    if not np.isfinite(number) or number <= 0 or number != int(number):
        raise ValueError(f"Invalid NFL player ID: {value}")
    return int(number)


def validate_reviews(frame, cases, roster):
    if set(frame.columns) != set(REVIEW_COLUMNS):
        raise ValueError(f"Review CSV columns must be exactly {REVIEW_COLUMNS}")
    f = frame[REVIEW_COLUMNS].fillna("").astype(str).map(str.strip)
    if not f.case_id.isin(cases.case_id).all() or f.reviewer_id.eq("").any():
        raise ValueError("Unknown case or missing reviewer identity")
    if f.duplicated(["case_id", "reviewer_id"]).any():
        raise ValueError("Duplicate reviewer/case judgments")
    allowed_players = roster.groupby("case_id").nflId.apply(lambda s: set(s.astype(int))).to_dict()
    parsed = []
    for r in f.itertuples(index=False):
        if r.decision not in DECISIONS:
            raise ValueError(f"Unknown decision: {r.decision}")
        primary = player_id(r.primary_receiver_id)
        try:
            shared = json.loads(r.shared_receiver_ids) if r.shared_receiver_ids else []
        except json.JSONDecodeError as error:
            raise ValueError("shared_receiver_ids must be a JSON array") from error
        if not isinstance(shared, list):
            raise ValueError("shared_receiver_ids must be a JSON array")
        shared = [player_id(v) for v in shared]
        if any(v is None for v in shared) or len(set(shared)) != len(shared):
            raise ValueError("Shared IDs must be unique positive player IDs")
        if r.decision == "single_receiver" and (primary is None or shared):
            raise ValueError("Single-receiver decisions need one primary ID and no shared list")
        if r.decision == "shared" and (len(shared) < 2 or (primary is not None and primary not in shared)):
            raise ValueError("Shared decisions need at least two IDs; any primary must be in that set")
        if r.decision in ["not_reviewed", "zone_no_single_receiver", "unclear"] and (primary is not None or shared):
            raise ValueError("Unreviewed, zone-only and unclear decisions cannot assert a receiver ID")
        receiver_ids = set(shared) if shared else {primary} if primary is not None else set()
        if not receiver_ids <= allowed_players.get(r.case_id, set()):
            raise ValueError("Judgment names a player outside the offensive on-field roster")
        if r.prior_label_exposure not in ["no", "yes", "unknown"]:
            raise ValueError("prior_label_exposure must be no, yes or unknown")
        if r.decision != "not_reviewed" and (
            r.evidence_kind not in ["film", "tracking_only", "other"] or not r.evidence_reference or not r.notes):
            raise ValueError("Completed judgments require evidence kind, reference and notes")
        eligible = r.decision != "not_reviewed" and r.evidence_kind == "film" and r.prior_label_exposure == "no"
        parsed.append(r._asdict() | {"primary_id": primary, "receiver_ids": sorted(receiver_ids),
            "independent_film_eligible": eligible,
            "judgment_signature": json.dumps([r.decision, primary, sorted(receiver_ids)], separators=(",", ":"))})
    return pd.DataFrame(parsed)


def consensus_reviews(reviews, cases, adjudications=None):
    rows = []
    adjudications = pd.DataFrame() if adjudications is None else adjudications
    if not adjudications.empty and adjudications.case_id.duplicated().any():
        raise ValueError("At most one explicit adjudication per case")
    for case in cases.case_id:
        subset = reviews.loc[reviews.case_id.eq(case) & reviews.independent_film_eligible] if not reviews.empty else pd.DataFrame()
        result = {"case_id": case, "status": "awaiting_independent_film_reviews", "independent_reviewers": len(subset),
                  "decision": None, "primary_id": None, "receiver_ids": []}
        if len(subset) == 1:
            result["status"] = "awaiting_second_independent_review"
        elif len(subset) >= 2:
            if subset.judgment_signature.nunique() == 1:
                chosen = subset.iloc[0]
                result.update(status="consensus", decision=chosen.decision,
                              primary_id=chosen.primary_id, receiver_ids=chosen.receiver_ids)
            else:
                result["status"] = "needs_adjudication"
        if not adjudications.empty and case in set(adjudications.case_id):
            chosen = adjudications.loc[adjudications.case_id.eq(case)].iloc[0]
            if len(subset) < 2 or not chosen.independent_film_eligible:
                raise ValueError("Adjudication requires two independent film reviews and an eligible film adjudicator")
            if chosen.reviewer_id in set(subset.reviewer_id):
                raise ValueError("Adjudicator must differ from the initial independent reviewers")
            result.update(status="adjudicated", decision=chosen.decision,
                          primary_id=chosen.primary_id, receiver_ids=chosen.receiver_ids)
        if result["decision"] == "unclear":
            result["status"] += "_unresolved"
        rows.append(result)
    return pd.DataFrame(rows)


def comparison_table(consensus, key, cases, points):
    combined = consensus.merge(key, on="case_id", validate="one_to_one").merge(
        cases[["case_id", "end_frame"]], on="case_id", validate="one_to_one")
    records = []
    for r in combined.itertuples():
        primary = int(r.primary_id) if pd.notna(r.primary_id) else None
        values = {"case_id": r.case_id, "population_domain": r.population_domain, "stratum": r.stratum,
            "design_weight": r.design_weight, "status": r.status, "decision": r.decision,
            "independent_reviewers": r.independent_reviewers, "primary_id": primary,
            "receiver_ids": json.dumps(r.receiver_ids), "gameId": r.gameId,
            "source_primary_agrees": np.nan, "model_primary_agrees": np.nan,
            "source_set_compatible": np.nan, "model_set_compatible": np.nan,
            "independent_primary_distance": np.nan, "source_distance_error": np.nan, "model_distance_error": np.nan}
        for name, identity in [("source", r.assigned_receiver_id), ("model", r.proposed_receiver_id)]:
            if pd.notna(identity) and primary is not None:
                values[f"{name}_primary_agrees"] = float(int(identity) == primary)
            if pd.notna(identity) and r.receiver_ids:
                values[f"{name}_set_compatible"] = float(int(identity) in r.receiver_ids)
        if primary is not None and pd.notna(r.end_frame):
            end = points.loc[points.gameId.eq(r.gameId) & points.playId.eq(r.playId) & points.frameId.eq(r.end_frame)]
            focal, receiver = end.loc[end.nflId.eq(r.cb_id)], end.loc[end.nflId.eq(primary)]
            if len(focal) == 1 and len(receiver) == 1:
                distance = float(np.hypot(focal.x.iloc[0]-receiver.x.iloc[0], focal.y.iloc[0]-receiver.y.iloc[0]))
                if np.isfinite(distance):
                    values["independent_primary_distance"] = distance
                    for name, column in [("source", "recorded_distance_at_input_end"), ("model", "proposed_distance_at_input_end")]:
                        saved = getattr(r, column, np.nan)
                        if pd.notna(saved):
                            values[f"{name}_distance_error"] = float(saved-distance)
        records.append(values)
    return pd.DataFrame(records)


def conditional_metrics(table, weights):
    records = []
    for domain, part in table.groupby("population_domain", sort=True):
        w = np.asarray(weights)[part.index]
        for measure in ["source_primary_agrees", "model_primary_agrees", "source_set_compatible", "model_set_compatible",
                        "source_distance_error", "model_distance_error"]:
            values = part[measure].to_numpy(float)
            valid = np.isfinite(values)
            estimate = float(np.average(values[valid], weights=w[valid])) if valid.any() else np.nan
            records.append({"population_domain": domain, "metric": measure, "gradable_cases": int(valid.sum()),
                            "gradable_design_weight": float(w[valid].sum()), "estimate": estimate})
            if measure.endswith("distance_error"):
                absolute = float(np.average(np.abs(values[valid]), weights=w[valid])) if valid.any() else np.nan
                records.append({"population_domain": domain, "metric": measure+"_absolute", "gradable_cases": int(valid.sum()),
                                "gradable_design_weight": float(w[valid].sum()), "estimate": absolute})
        a, b = part.source_primary_agrees.to_numpy(float), part.model_primary_agrees.to_numpy(float)
        valid = np.isfinite(a) & np.isfinite(b)
        records.append({"population_domain": domain, "metric": "model_minus_source_primary_agreement",
            "gradable_cases": int(valid.sum()), "gradable_design_weight": float(w[valid].sum()),
            "estimate": float(np.average(b[valid]-a[valid], weights=w[valid])) if valid.any() else np.nan})
    return pd.DataFrame(records)


def workflow_status(reviews, consensus):
    if not reviews.independent_film_eligible.any():
        return "awaiting_independent_film_reviews"
    if consensus.status.eq("needs_adjudication").any():
        return "adjudication_required"
    if consensus.status.str.startswith("awaiting_").any():
        return "independent_reviews_in_progress"
    if consensus.status.str.endswith("_unresolved").any():
        return "film_review_round_complete_with_unresolved_cases"
    return "film_review_round_complete"


def run(adjudication_path=None, repetitions=1000, seed=42):
    manifest = verify_packet()
    cases = pd.read_csv(PUBLIC/"cases.csv")
    roster = pd.read_csv(PUBLIC/"offensive_players.csv")
    key = pd.read_parquet(STAGE/"analyst_key.parquet")
    points = pd.read_parquet(PUBLIC/"prethrow_positions.parquet")
    paths = sorted((STAGE/"completed_reviews").glob("*.csv"))
    frames = [pd.read_csv(path, dtype=str, keep_default_na=False) for path in paths]
    if frames:
        reviews = validate_reviews(pd.concat(frames, ignore_index=True), cases, roster)
    else:
        reviews = pd.DataFrame(columns=REVIEW_COLUMNS+["primary_id", "receiver_ids", "independent_film_eligible", "judgment_signature"])
    adjudications = validate_reviews(pd.read_csv(adjudication_path, dtype=str, keep_default_na=False), cases, roster) if adjudication_path else None
    consensus = consensus_reviews(reviews, cases, adjudications)
    compared = comparison_table(consensus, key, cases, points)
    weights = compared.design_weight.to_numpy(float)
    result = conditional_metrics(compared, weights)
    output = STAGE/"analysis"
    output.mkdir(exist_ok=True)
    reviews.assign(receiver_ids=reviews.receiver_ids.map(json.dumps)).to_csv(output/"imported_reviews.csv", index=False)
    consensus.assign(receiver_ids=consensus.receiver_ids.map(json.dumps)).to_csv(output/"review_consensus.csv", index=False)
    compared.to_csv(output/"independent_comparisons.csv", index=False)
    compared.groupby(["population_domain", "status", "decision"], dropna=False).agg(
        cases=("case_id", "size"), design_weight=("design_weight", "sum")).reset_index().to_csv(
            output/"responsibility_resolution_counts.csv", index=False)
    if not reviews.empty and reviews.independent_film_eligible.any():
        games = pd.Index(sorted(compared.gameId.unique()))
        take = games.get_indexer(compared.gameId)
        rng = np.random.default_rng(seed)
        draws = []
        for i in range(repetitions):
            gw = rng.dirichlet(np.ones(len(games)))*len(games)
            sampled = conditional_metrics(compared, weights*gw[take])
            sampled["draw"] = i
            draws.append(sampled[["population_domain", "metric", "estimate", "draw"]])
        sampled = pd.concat(draws, ignore_index=True)
        grouped = sampled.groupby(["population_domain", "metric"]).estimate
        bands = grouped.agg(valid_draws="count").reset_index()
        bands["conditional_lower_95"], bands["conditional_upper_95"] = grouped.quantile(.025).to_numpy(), grouped.quantile(.975).to_numpy()
        result = result.merge(bands, on=["population_domain", "metric"], validate="one_to_one")
        sampled.to_parquet(output/"conditional_game_weight_draws.parquet", index=False)
    result.to_csv(output/"conditional_review_metrics.csv", index=False)
    pending = consensus.loc[consensus.status.eq("needs_adjudication"), "case_id"]
    pd.DataFrame({"case_id": pending}).to_csv(output/"cases_needing_adjudication.csv", index=False)
    counts = consensus.groupby("status").size().astype(int).to_dict()
    status = {"status": workflow_status(reviews, consensus),
        "selected_cases": len(cases), "completed_review_rows": int(reviews.decision.ne("not_reviewed").sum()),
        "eligible_independent_film_rows": int(reviews.independent_film_eligible.sum()),
        "consensus_status_counts": counts, "independent_CB_replication_ready": False,
        "source_labels_changed": False, "assignment_final_test_scored": False,
        "packet_manifest_sha256": digest(STAGE/"manifest.json"),
        "scoring_code_sha256": digest(Path(__file__)),
        "review_input_hashes": {str(p): digest(p) for p in paths+([Path(adjudication_path)] if adjudication_path else [])},
        "limitations": ["Agreement and distance metrics condition on independently resolved, gradable judgments.",
            "Design weights correct deliberate oversampling; missing reviews and unresolvable responsibility can still bias conditional metrics.",
            "Game-weight bands condition on fixed reviewed sample and judgments; they do not account for all survey-sampling or reviewer uncertainty.",
            "Tracking-only and label-exposed judgments do not qualify as independent film validation.",
            "Shared or zone-only responsibility is not converted to a fabricated primary receiver.",
            "Even completed reviews do not establish 2023 timing/candidate-set equivalence or automatically approve a transfer."]}
    (output/"review_status.json").write_text(json.dumps(status, indent=2)+"\n")
    return status


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adjudication", type=Path)
    print(json.dumps(run(parser.parse_args().adjudication), indent=2))
