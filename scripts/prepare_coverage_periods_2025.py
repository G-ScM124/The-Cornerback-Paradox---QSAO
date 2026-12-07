"""Prepare fixed 2025 period counts and eligibility, without fitting correlations."""

from hashlib import sha256
import json

import numpy as np
import pandas as pd

from validate_assignment_rules import PROJECT


def prepare_periods(games, season=2025):
    """Shared numerical preparation; default preserves the frozen 2025 design."""
    keys = ["season", "pfr_player_id", "game_id"]
    if games.duplicated(keys).any() or games[keys].isna().any(axis=None):
        raise ValueError("Duplicate or missing player-game identities")
    if not games["season"].eq(season).all() or not games["week"].between(1, 18).all():
        raise ValueError(f"Expected the separate {season} weeks 1–18 input")
    count_columns = ["def_targets", "def_completions_allowed", "def_ints"]
    counts = games[count_columns]
    if counts.isna().any(axis=None) or not np.isfinite(counts.to_numpy()).all():
        raise ValueError("Unknown or nonfinite source counts")
    if counts.lt(0).any(axis=None) or not counts.mod(1).eq(0).all(axis=None):
        raise ValueError("Invalid source counts")
    if games["def_completions_allowed"].gt(games["def_targets"]).any():
        raise ValueError("Completions exceed source targets")
    work = games.copy()
    work["period"] = np.where(work["week"].le(9), "early", "late")
    if work.groupby("game_id")["period"].nunique().gt(1).any():
        raise ValueError("A game appears in both periods")
    work["_depth_known"] = work["def_adot"].notna() & np.isfinite(work["def_adot"])
    work["_depth_weight"] = work["def_targets"].where(work["_depth_known"], 0)
    work["_depth_numerator"] = (work["def_targets"] * work["def_adot"]).where(work["_depth_known"], 0)
    work["_missing_depth_targets"] = work["def_targets"].where(~work["_depth_known"], 0)
    periods = work.groupby(["season", "pfr_player_id", "period"], as_index=False).agg(
        player_name=("pfr_player_name", "first"),
        teams=("team", lambda x: ", ".join(sorted(x.dropna().unique()))),
        observed_games=("game_id", "nunique"), targets=("def_targets", "sum"),
        completions_allowed=("def_completions_allowed", "sum"), interceptions=("def_ints", "sum"),
        depth_weight=("_depth_weight", "sum"), depth_numerator=("_depth_numerator", "sum"),
        targets_missing_depth=("_missing_depth_targets", "sum"))
    denominator = periods["targets"].where(periods["targets"].gt(0))
    periods["completion_pct_allowed"] = 100 * periods["completions_allowed"] / denominator
    periods["INTs_per_100_source_targets"] = 100 * periods["interceptions"] / denominator
    periods["target_weighted_adot"] = (periods["depth_numerator"] / periods["depth_weight"].where(
        periods["depth_weight"].gt(0))).where(periods["targets_missing_depth"].eq(0))
    early = periods.loc[periods["period"].eq("early")].drop(columns="period")
    late = periods.loc[periods["period"].eq("late")].drop(columns="period")
    paired = early.merge(late, on=["season", "pfr_player_id"], how="outer", validate="one_to_one",
                         suffixes=("_early", "_late"), indicator="period_join")
    eligibility = []
    for minimum in [10, 20, 30]:
        eligible = (paired["targets_early"].ge(minimum) & paired["targets_late"].ge(minimum)
                    & paired["observed_games_early"].ge(5) & paired["observed_games_late"].ge(5))
        paired[f"eligible_{minimum}_targets_each"] = eligible
        eligibility.append({"minimum_targets_each_period": minimum, "minimum_games_each_period": 5,
                            "CBs_retained": int(eligible.sum()),
                            "early_targets_retained": int(paired.loc[eligible, "targets_early"].sum()),
                            "late_targets_retained": int(paired.loc[eligible, "targets_late"].sum()),
                            "main_threshold": minimum == 20})
    paired["main_cohort"] = paired["eligible_20_targets_each"]
    audit = work.groupby("period").agg(player_games=("game_id", "size"), games=("game_id", "nunique"),
                                        players=("pfr_player_id", "nunique"), targets=("def_targets", "sum"),
                                        completions_allowed=("def_completions_allowed", "sum"),
                                        interceptions=("def_ints", "sum"))
    identity_flag = games["def_completions_allowed"].add(games["def_ints"]).gt(games["def_targets"])
    yard_flag = games["def_completions_allowed"].eq(0) & games["def_yards_allowed"].gt(0)
    review = games.loc[identity_flag | yard_flag, ["game_id", "pfr_player_id", "pfr_player_name",
                                                  "def_targets", "def_completions_allowed", "def_ints", "def_yards_allowed"]].copy()
    review["completions_plus_INTs_exceed_targets"] = identity_flag.loc[review.index]
    review["positive_yards_with_zero_completions"] = yard_flag.loc[review.index]
    return periods, paired, pd.DataFrame(eligibility), audit, review


def main():
    source = PROJECT / "data/processed/cb_game_2025.parquet"
    games = pd.read_parquet(source)
    periods, paired, eligibility, audit, review = prepare_periods(games)
    destination = PROJECT / "data/processed"
    periods.to_parquet(destination / "cb_coverage_periods_2025.parquet", index=False)
    paired.to_parquet(destination / "cb_coverage_period_pairs_2025.parquet", index=False)
    eligibility.to_csv(destination / "cb_coverage_period_support_2025.csv", index=False)
    audit.to_csv(destination / "cb_coverage_period_audit_2025.csv")
    review.to_csv(destination / "cb_source_count_review_2025.csv", index=False)
    for source_col, period_col in [("def_targets", "targets"), ("def_completions_allowed", "completions_allowed"),
                                    ("def_ints", "interceptions")]:
        np.testing.assert_allclose(games[source_col].sum(), periods[period_col].sum())
    metadata = {"prepared_date": "2026-12-06", "season": 2025, "early_weeks": [1, 9], "late_weeks": [10, 18],
                "source_player_games": len(games), "source_players": int(games["pfr_player_id"].nunique()),
                "source_games": int(games["game_id"].nunique()), "main_targets_each_period": 20,
                "main_observed_games_each_period": 5, "main_CBs": int(paired["main_cohort"].sum()),
                "count_partition_warnings": int(review["completions_plus_INTs_exceed_targets"].sum()),
                "yardage_warnings": int(review["positive_yards_with_zero_completions"].sum()),
                "missing_yardage_player_games": int(games["def_yards_allowed"].isna().sum()),
                "source_rows_dropped": 0, "source_counts_changed": False, "correlations_computed": False,
                "coverage_proxy": "Source completion percentage allowed in early games",
                "INT_measure": "Recorded later INTs per 100 source targets, not a verified assigned-target probability",
                "source_hashes": {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
                                  for p in [source, PROJECT / "scripts/prepare_coverage_periods_2025.py",
                                            PROJECT / "docs/coverage_outcomes_2025_specification.md"]}}
    (destination / "cb_coverage_periods_2025_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(audit.to_string())
    print(eligibility.to_string(index=False))
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
