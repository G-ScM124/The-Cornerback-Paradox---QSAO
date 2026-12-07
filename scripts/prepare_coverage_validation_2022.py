"""Prepare early coverage / later non-INT outcome validation; fit no correlations."""

from hashlib import sha256
import json

import numpy as np
import pandas as pd

from coverage_routes import leave_cb_out_route_benchmark
from validate_assignment_rules import PROJECT


KEYS = ["gameId", "playId", "cb_id"]


def prepare(routes, attribution, original_ids):
    if routes.duplicated(KEYS).any() or attribution.duplicated(KEYS).any():
        raise ValueError("Duplicate CB-play identities")
    if not routes.season.eq(2022).all() or not routes.week.between(1, 9).all():
        raise ValueError("Use the existing 2022 weeks 1–9 reference")
    if not routes.passResult.isin(["C", "I"]).all() or not routes.candidate_usable.all():
        raise ValueError("Reference must be usable non-INT C/I assignments")
    if not routes.playNullifiedByPenalty.eq("N").all():
        raise ValueError("Reference contains nullified or unknown-status plays")
    ids = pd.Index(original_ids, name="cb_id")
    if not ids.is_unique:
        raise ValueError("Duplicate original cohort IDs")
    targeted = routes.assignment_targeted.eq(True).fillna(False)
    target_counts = pd.concat({
        "early_measured_primary_targets": routes.loc[targeted & routes.week.le(4)].groupby("cb_id").size(),
        "late_measured_primary_targets": routes.loc[targeted & routes.week.ge(5)].groupby("cb_id").size()
    }, axis=1).reindex(ids).fillna(0).astype(int)
    cohort = target_counts.index[target_counts.ge(10).all(axis=1)]
    if len(cohort) < 3:
        raise ValueError("Need at least three CBs in the unchanged period cohort")
    early = routes.loc[routes.week.le(4)].copy()
    result = leave_cb_out_route_benchmark(early, smoothing=10)
    scored = result["rows"]
    if not scored.route_reference_supported.all():
        raise ValueError("Unsupported early reference context; review before comparing")
    early_scores = scored.groupby("cb_id").agg(
        cb_name=("cb_name", "first"), early_route_assignments=("playId", "size"),
        early_adjusted_separation=("route_adjusted_separation", "mean"))
    later = attribution.loc[attribution.week.between(5, 9)
        & attribution.cb_id.isin(cohort)
        & attribution.primary_matchup_targeted.eq(True).fillna(False)
        & attribution.passResult.isin(["C", "I"])].copy()
    if not later.playNullifiedByPenalty.eq("N").all():
        raise ValueError("Later outcomes contain nullified or unknown-status plays")
    if not later.passDefensed.isin([0, 1]).all():
        raise ValueError("Unknown or nonbinary CB pass-defense credit")
    if later.hadInterception.ne(0).any():
        raise ValueError("Actual CB INT credit appears on a non-INT outcome")
    if (later.passResult.eq("C") & later.passDefensed.eq(1)).any():
        raise ValueError("Completed pass carries PD credit; review source inconsistency")
    later["completion"] = later.passResult.eq("C").astype(int)
    outcomes = later.groupby("cb_id").agg(
        late_non_int_primary_targets=("playId", "size"), late_passes_defended=("passDefensed", "sum"),
        late_completions_allowed=("completion", "sum"), late_outcome_games=("gameId", "nunique"))
    table = target_counts.loc[cohort].join(early_scores, validate="one_to_one").join(outcomes, validate="one_to_one")
    if table.isna().any(axis=None) or table.late_non_int_primary_targets.le(0).any():
        raise ValueError("Missing fixed-cohort score or later denominator; do not drop CBs silently")
    if table.late_non_int_primary_targets.lt(table.late_measured_primary_targets).any():
        raise ValueError("Later full target pool does not contain all measured primary targets")
    table["late_PD_per_100"] = 100 * table.late_passes_defended / table.late_non_int_primary_targets
    table["late_completion_pct"] = 100 * table.late_completions_allowed / table.late_non_int_primary_targets
    if not np.isfinite(table.select_dtypes(include="number").to_numpy()).all():
        raise ValueError("Nonfinite validation inputs")
    diagnostics = {"season": 2022, "fixed_CBs": len(cohort), "original_CBs": len(ids),
        "early_reference_assignments": len(early), "early_reference_CBs": int(early.cb_id.nunique()),
        "early_reference_games": int(early.gameId.nunique()),
        "late_reference_games": int(routes.loc[routes.week.ge(5), "gameId"].nunique()),
        "early_cohort_assignments": int(table.early_route_assignments.sum()),
        "late_outcome_records": len(later), "late_outcome_games": int(later.gameId.nunique()),
        "late_PD_events": int(later.passDefensed.sum()),
        "late_completion_events": int(later.completion.sum()),
        "CBs_with_no_later_PD": int(table.late_passes_defended.eq(0).sum()),
        "early_reference_diagnostics": result["diagnostics"],
        "new_validation_correlations_computed": False, "late_outcomes_used_to_fit_early_reference": False,
        "cohort_reselected_by_outcomes": False, "assignment_model_final_test_evaluated": False}
    return table.reset_index(), scored, later, diagnostics


def main():
    destination = PROJECT / "data/processed"
    inputs = [destination / "cb_primary_route_context_2022.parquet",
              destination / "cb_attribution_audit_2022.parquet",
              destination / "cb_coverage_cohort_2022.parquet"]
    routes, attribution, original = [pd.read_parquet(p) for p in inputs]
    table, scored, outcomes, metadata = prepare(routes, attribution, original.cb_id)
    if metadata["fixed_CBs"] != 68 or metadata["early_reference_assignments"] != 8690:
        raise ValueError("Existing period cohort or reference changed; review before proceeding")
    staging = PROJECT / "data/staging/coverage_validation_2022"
    staging.mkdir(parents=True, exist_ok=True)
    outputs = {
        destination / "cb_coverage_validation_2022.parquet": table,
        staging / "early_reference_rows.parquet": scored,
        staging / "late_primary_non_int_outcomes.parquet": outcomes}
    for path, frame in outputs.items():
        frame.to_parquet(path, index=False)
    metadata["fixed_cb_ids"] = table.cb_id.astype(int).tolist()
    metadata["source_hashes"] = {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
        for p in [*inputs, PROJECT / "scripts/prepare_coverage_validation_2022.py",
                  PROJECT / "scripts/coverage_routes.py", PROJECT / "docs/coverage_validation_2022_specification.md"]}
    metadata["output_hashes"] = {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest() for p in outputs}
    (destination / "cb_coverage_validation_2022_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(json.dumps({k: v for k, v in metadata.items() if k not in ["source_hashes", "output_hashes", "fixed_cb_ids"]}, indent=2))
    print("Prepared fixed-cohort inputs. New outcome correlations left for the analyst.")


if __name__ == "__main__":
    main()
