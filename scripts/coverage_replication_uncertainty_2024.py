"""Repeat the frozen 2025 game-weight procedure on the separate 2024 cohort.

Import only the numerical functions from the 2025 modules; never their CLI
writers. All outputs from this command have explicit 2024 filenames.
"""

from hashlib import sha256
import json

import numpy as np
import pandas as pd

from coverage_depth_sensitivity_2025 import calculate as calculate_depth
from coverage_period_uncertainty_2025 import calculate as calculate_periods
from validate_assignment_rules import PROJECT


def calculate(games, pairs, repetitions=1000, seed=42):
    if not games["season"].eq(2024).all() or not pairs["season"].eq(2024).all():
        raise ValueError("Use the separate 2024 inputs; do not relabel or pool seasons")
    if not games["week"].between(1, 18).all():
        raise ValueError("Expected regular-season weeks 1 through 18")
    summary, draws, sensitivity, period_metadata = calculate_periods(
        games, pairs, repetitions=repetitions, seed=seed)
    depth, depth_draws, depth_metadata = calculate_depth(
        games, pairs, repetitions=repetitions, seed=seed)
    original = draws.loc[
        draws.comparison.eq("Early completion percentage vs later INT density")
        & draws.method.eq("Pearson")].sort_values("draw")
    np.testing.assert_allclose(original["correlation"], depth_draws["unadjusted"],
                               rtol=1e-12, atol=1e-12)
    study = pairs.loc[pairs.main_cohort].sort_values("pfr_player_id")
    x, y = "completion_pct_allowed_early", "INTs_per_100_source_targets_late"
    full = study[x].corr(study[y])
    influence = []
    for player in study.itertuples():
        others = study.loc[study.pfr_player_id.ne(player.pfr_player_id)]
        value = others[x].corr(others[y])
        influence.append({"pfr_player_id": player.pfr_player_id,
                          "CB_omitted": player.player_name_early,
                          "Pearson_without_CB": value, "change_from_full": value - full,
                          "absolute_change": abs(value - full)})
    influence = pd.DataFrame(influence).sort_values("absolute_change", ascending=False).reset_index(drop=True)
    support = study[["pfr_player_id", "player_name_early", "observed_games_early", "observed_games_late",
                     "targets_early", "targets_late", "interceptions_early", "interceptions_late"]].copy()
    metadata = {"season": 2024, "period_procedure": period_metadata,
                "depth_procedure": depth_metadata, "unadjusted_draws_match_depth_sensitivity": True,
                "main_CBs": len(study), "fixed_player_ids": study.pfr_player_id.tolist(),
                "main_early_targets": int(study.targets_early.sum()),
                "main_late_targets": int(study.targets_late.sum()),
                "main_early_INTs": int(study.interceptions_early.sum()),
                "main_late_INTs": int(study.interceptions_late.sum()),
                "main_CBs_with_early_INT": int(study.interceptions_early.gt(0).sum()),
                "main_CBs_with_late_INT": int(study.interceptions_late.gt(0).sum()),
                "source_counts_changed": False, "cohort_reselected_in_draws": False,
                "correlation_weights": "Equal CBs; shared game weights across comparisons",
                "limitations": [
                    "Conditional on observed game support, provider labels and the fixed cohort.",
                    "Game weighting does not create unseen INT events or resolve cross-game dependence.",
                    "Completion percentage is an imperfect outcome proxy, not a complete coverage grade.",
                    "Partial correlation is the planned single-control sensitivity, not a causal decomposition.",
                    "2024 and 2025 remain separate; recurring players prevent an independence assumption.",
                    "Full-season source build remains blocked; only the prespecified comparison scope is validated."]}
    return summary, draws, sensitivity, depth, depth_draws, influence, support, metadata


def main():
    folder = PROJECT / "data/processed"
    games_path = folder / "cb_game_replication_2024.parquet"
    pairs_path = folder / "cb_coverage_period_pairs_2024.parquet"
    preparation_path = folder / "cb_coverage_periods_2024_metadata.json"
    candidate_path = PROJECT / "data/staging/coverage_replication_2024/cb_game_candidates.parquet"
    preparation = json.loads(preparation_path.read_text())
    if preparation["analysis_status"] != "validated_prespecified_comparison_scope":
        raise ValueError("2024 comparison-scope preparation must pass first")
    for group in ["source_hashes", "output_hashes"]:
        for relative, expected in preparation[group].items():
            if sha256((PROJECT / relative).read_bytes()).hexdigest() != expected:
                raise ValueError(f"Changed preparation input: {relative}")
    games, pairs = pd.read_parquet(games_path), pd.read_parquet(pairs_path)
    candidates = pd.read_parquet(candidate_path)
    for early in [True, False]:
        if set(games.loc[games.week.le(9).eq(early), "game_id"]) != set(
                candidates.loc[candidates.week.le(9).eq(early), "game_id"]):
            raise ValueError("Comparison scope no longer contains the full observed candidate game universe")
    if int(pairs.main_cohort.sum()) != 60 or not preparation["all_threshold_memberships_unchanged"]:
        raise ValueError("Fixed cohort changed; review before calculating")
    results = calculate(games, pairs)
    summary, draws, sensitivity, depth, depth_draws, influence, support, metadata = results
    # Reconcile the analyst's already reported four-decimal point estimates.
    expected = [0.0711, -0.1651, 0.1284]
    np.testing.assert_allclose(summary.loc[summary.method.eq("Pearson"), "estimate"], expected, atol=0.000051, rtol=0)
    np.testing.assert_allclose(depth["estimate"], [-0.1651, -0.0322, 0.1329], atol=0.000051, rtol=0)
    tables = {"cb_coverage_period_uncertainty_2024.csv": summary,
              "cb_coverage_period_draws_2024.parquet": draws,
              "cb_coverage_period_sensitivity_2024.csv": sensitivity,
              "cb_coverage_depth_sensitivity_2024.csv": depth,
              "cb_coverage_depth_draws_2024.parquet": depth_draws,
              "cb_coverage_influence_2024.csv": influence,
              "cb_coverage_main_support_2024.csv": support}
    for name, frame in tables.items():
        if name.endswith(".parquet"):
            frame.to_parquet(folder / name, index=False)
        else:
            frame.to_csv(folder / name, index=False)
    metadata["observed_game_universe_matches_full_candidates"] = True
    metadata["analyst_reported_point_estimates_reproduced"] = True
    metadata["source_hashes"] = {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
                                 for p in [games_path, pairs_path, preparation_path, candidate_path,
                                           PROJECT / "scripts/coverage_replication_uncertainty_2024.py",
                                           PROJECT / "scripts/coverage_period_uncertainty_2025.py",
                                           PROJECT / "scripts/coverage_depth_sensitivity_2025.py",
                                           PROJECT / "docs/coverage_replication_2024_specification.md"]}
    metadata["output_hashes"] = {str((folder / name).relative_to(PROJECT)):
                                 sha256((folder / name).read_bytes()).hexdigest() for name in tables}
    (folder / "cb_coverage_replication_uncertainty_2024_metadata.json").write_text(
        json.dumps(metadata, indent=2) + "\n")
    print(summary.to_string(index=False))
    print(depth.to_string(index=False))
    print("Saved 1,000 paired game-weight draws, fixed sensitivities, influence and sparse-event support.")
    print(json.dumps({key: metadata[key] for key in ["main_CBs", "main_early_targets", "main_late_targets",
          "main_early_INTs", "main_late_INTs", "main_CBs_with_early_INT", "main_CBs_with_late_INT"]}, indent=2))


if __name__ == "__main__":
    main()
