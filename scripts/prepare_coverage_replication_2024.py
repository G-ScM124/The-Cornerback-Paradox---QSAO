"""Validate only the frozen 2024 comparison cohorts; retain full-source issues.

The unrestricted season build remains failed if source exposure conflicts exist.
No 2024 correlation is calculated here.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd

from prepare_coverage_periods_2025 import prepare_periods
from rebuild_from_snapshot import clean_games
from season_data import join_season_sources
from validate_assignment_rules import PROJECT


def prepare(defense, rosters, snaps):
    regular, roles, candidates, snap_regular = join_season_sources(defense, rosters, snaps, 2024)
    _, candidate_pairs, candidate_support, _, _ = prepare_periods(candidates, season=2024)
    candidates = candidates.copy()
    candidates["unresolved_exposure"] = (
        candidates["defense_snaps"].isna() | candidates["defense_snaps"].lt(0)
        | candidates["def_targets"].gt(candidates["defense_snaps"]))
    ids = set(candidate_pairs.loc[candidate_pairs["eligible_10_targets_each"], "pfr_player_id"])
    if not ids:
        raise ValueError("No CBs meet the fixed comparison scope")
    problems = candidates.loc[candidates["unresolved_exposure"]].copy()
    if ids & set(problems["pfr_player_id"]):
        raise ValueError("An unresolved exposure affects a prespecified comparison cohort; stop for review")
    selected = candidates.loc[candidates["pfr_player_id"].isin(ids)].copy()
    games = clean_games(selected)
    periods, pairs, support, audit, source_review = prepare_periods(games, season=2024)
    verified = []
    for threshold in [10, 20, 30]:
        key = f"eligible_{threshold}_targets_each"
        before = set(candidate_pairs.loc[candidate_pairs[key], "pfr_player_id"])
        after = set(pairs.loc[pairs[key], "pfr_player_id"])
        if before != after:
            raise ValueError("Scope validation changed fixed cohort membership")
        verified.append({"minimum_targets_each_period": threshold, "candidate_CBs": len(before),
                         "validated_CBs": len(after), "identical_membership": True})
    # Verify every included count and rate against the original candidate aggregation.
    fields = ["season", "pfr_player_id", "period", "observed_games", "targets", "completions_allowed",
              "interceptions", "completion_pct_allowed", "INTs_per_100_source_targets", "target_weighted_adot"]
    original_periods = prepare_periods(candidates, season=2024)[0]
    expected = original_periods.loc[original_periods.pfr_player_id.isin(ids), fields].reset_index(drop=True)
    pd.testing.assert_frame_equal(periods[fields].reset_index(drop=True), expected)
    for original, aggregate in [("def_targets", "targets"), ("def_completions_allowed", "completions_allowed"),
                                 ("def_ints", "interceptions")]:
        np.testing.assert_allclose(games[original].sum(), periods[aggregate].sum())
    problem_columns = ["game_id", "pfr_player_id", "pfr_player_name", "team", "week", "def_targets",
                       "def_completions_allowed", "def_ints", "defense_snaps", "defense_pct"]
    problems = problems[problem_columns].merge(candidate_pairs[["pfr_player_id", "observed_games_early",
        "observed_games_late", "targets_early", "targets_late", "eligible_10_targets_each", "main_cohort"]],
        on="pfr_player_id", validate="many_to_one")
    counts = {"candidate_player_games": len(candidates), "candidate_CBs": int(candidates.pfr_player_id.nunique()),
              "candidate_games": int(candidates.game_id.nunique()), "defensive_source_games": int(regular.game_id.nunique()),
              "snap_source_games": int(snap_regular.game_id.nunique()),
              "source_games_without_candidate_CBs": sorted(set(regular.game_id) - set(candidates.game_id)),
              "unmatched_roster_source_records": int(roles["_merge"].eq("left_only").sum()),
              "unresolved_exposure_records": len(problems),
              "unresolved_players_in_comparison_scope": 0,
              "validated_scope_player_games": len(games), "validated_scope_CBs": len(ids),
              "main_CBs": int(pairs.main_cohort.sum()),
              "main_CBs_missing_early_depth": int(pairs.loc[pairs.main_cohort, "target_weighted_adot_early"].isna().sum()),
              "comparison_count_partition_warnings": int(source_review.completions_plus_INTs_exceed_targets.sum()),
              "comparison_yardage_warnings": int(source_review.positive_yards_with_zero_completions.sum()),
              "comparison_missing_yards_player_games": int(games.def_yards_allowed.isna().sum())}
    return candidates, candidate_pairs, candidate_support, problems, games, periods, pairs, support, audit, source_review, pd.DataFrame(verified), counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path, help="Exact archived 2024 source directory")
    args = parser.parse_args()
    archive = args.archive.resolve()
    manifest_path = archive / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    if manifest["season"] != 2024:
        raise ValueError("Expected archived 2024 sources")
    sources = {}
    for kind in ["defense", "weekly_rosters", "snap_counts"]:
        entry = manifest["datasets"][kind]
        path = archive / entry["file"]
        if sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"Archived source checksum mismatch: {kind}")
        sources[kind] = path
    output = prepare(*[pd.read_parquet(sources[k]) for k in ["defense", "weekly_rosters", "snap_counts"]])
    candidates, candidate_pairs, candidate_support, problems, games, periods, pairs, support, audit, review, membership, counts = output
    staging = PROJECT / "data/staging/coverage_replication_2024"
    staging.mkdir(parents=True, exist_ok=True)
    candidates.to_parquet(staging / "cb_game_candidates.parquet", index=False)
    candidate_pairs.to_parquet(staging / "candidate_period_pairs.parquet", index=False)
    candidate_support.to_csv(staging / "candidate_support.csv", index=False)
    problems.to_csv(staging / "unresolved_exposures.csv", index=False)
    membership.to_csv(staging / "cohort_membership_verification.csv", index=False)
    destination = PROJECT / "data/processed"
    games.to_parquet(destination / "cb_game_replication_2024.parquet", index=False)
    periods.to_parquet(destination / "cb_coverage_periods_2024.parquet", index=False)
    pairs.to_parquet(destination / "cb_coverage_period_pairs_2024.parquet", index=False)
    support.to_csv(destination / "cb_coverage_period_support_2024.csv", index=False)
    audit.to_csv(destination / "cb_coverage_period_audit_2024.csv")
    review.to_csv(destination / "cb_source_count_review_2024.csv", index=False)
    metadata = {"season": 2024, "analysis_status": "validated_prespecified_comparison_scope",
                "unrestricted_season_build_status": manifest["status"],
                "source_manifest": str(manifest_path.relative_to(PROJECT)),
                "early_weeks": [1, 9], "late_weeks": [10, 18], "main_targets_each_period": 20,
                "main_observed_games_each_period": 5, "all_threshold_memberships_unchanged": True,
                "correlations_computed": False, "source_counts_changed": False,
                "snap_values_imputed": False, **counts,
                "output_hashes": {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
                                  for p in [destination / name for name in [
                                      "cb_game_replication_2024.parquet", "cb_coverage_periods_2024.parquet",
                                      "cb_coverage_period_pairs_2024.parquet", "cb_coverage_period_support_2024.csv",
                                      "cb_coverage_period_audit_2024.csv", "cb_source_count_review_2024.csv"]]
                                  + [staging / "cohort_membership_verification.csv", staging / "unresolved_exposures.csv"]},
                "source_hashes": {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
                                  for p in [*sources.values(), manifest_path,
                                            PROJECT / "scripts/prepare_coverage_replication_2024.py",
                                            PROJECT / "scripts/prepare_coverage_periods_2025.py",
                                            PROJECT / "scripts/season_data.py",
                                            PROJECT / "scripts/rebuild_from_snapshot.py",
                                            PROJECT / "docs/coverage_replication_2024_specification.md"]},
                "limitations": ["Scoped comparison data, not a published unrestricted CB-season table.",
                                "Source has incomplete player coverage; appearance in all games is not a census.",
                                "Completion proxy and INT density retain the 2025 source-definition limitations.",
                                "Three out-of-scope exposure conflicts remain unresolved and retained in staging."]}
    (destination / "cb_coverage_periods_2024_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(audit.to_string())
    print(support.to_string(index=False))
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
