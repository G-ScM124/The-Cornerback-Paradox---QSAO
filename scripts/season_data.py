"""Shared season construction and descriptive metrics; no downloads or file writes."""

import numpy as np
import pandas as pd
from statsmodels.stats.proportion import proportion_confint

from rebuild_from_snapshot import COMPLETE_COUNTS, INCOMPLETE_COUNTS, clean_games, aggregate_season


def join_season_sources(defense, rosters, snaps, season):
    """Return source joins for auditing before any exposure correction or filtering."""
    regular = defense.loc[defense["season"].eq(season) & defense["game_type"].eq("REG")].copy()
    assert not regular.empty, f"No regular-season defensive statistics for {season}"
    assert not regular.duplicated(["game_id", "pfr_player_id"]).any()

    roster_lookup = (
        rosters.loc[rosters["season"].eq(season) & rosters["week"].between(1, 18),
                    ["pfr_id", "team", "week", "position", "depth_chart_position"]]
        .dropna(subset=["pfr_id"]).drop_duplicates()
        .rename(columns={"position": "roster_position"})
    )
    assert not roster_lookup.duplicated(["pfr_id", "team", "week"]).any(), "Conflicting weekly roster keys"
    roles = regular.merge(
        roster_lookup, how="left", left_on=["pfr_player_id", "team", "week"],
        right_on=["pfr_id", "team", "week"], validate="many_to_one", indicator=True,
    )
    verified = roles.loc[roles["_merge"].eq("both") & roles["depth_chart_position"].eq("CB")].copy()
    snap_keys = ["game_id", "pfr_player_id", "team"]
    snaps_reg = snaps.loc[snaps["season"].eq(season) & snaps["game_type"].eq("REG")].copy()
    assert not snaps_reg.duplicated(snap_keys).any(), "Duplicate snap-count keys"
    source = verified.merge(
        snaps_reg[snap_keys + ["defense_snaps", "defense_pct"]], on=snap_keys,
        how="left", validate="one_to_one", indicator="snap_merge",
    )
    return regular, roles, source, snaps_reg


def build_season(defense, rosters, snaps, season):
    """Reproduce the weekly CB definition and joins for any available season."""
    regular, roles, source, snaps_reg = join_season_sources(defense, rosters, snaps, season)
    games = clean_games(source)
    totals = aggregate_season(games)
    coverage = coverage_summary(regular, games, snaps_reg, roles)
    return games, totals, coverage


def coverage_summary(regular, games, snaps_reg, roles=None):
    """Compare observed source coverage; snap games are an independent reference."""
    reference_games = set(snaps_reg["game_id"])
    source_games = set(regular["game_id"])
    cb_games = set(games["game_id"])
    summary = {
        "season": int(games["season"].iloc[0]),
        "week_min": int(games["week"].min()),
        "week_max": int(games["week"].max()),
        "source_regular_records": len(regular),
        "source_games": len(source_games),
        "snap_reference_games": len(reference_games),
        "cb_games": len(cb_games),
        "cb_player_games": len(games),
        "cb_players": int(games["pfr_player_id"].nunique()),
        "source_games_without_cb": sorted(source_games - cb_games),
        "snap_games_without_defensive_source": sorted(reference_games - source_games),
        "missing_yards_player_games": int(games["def_yards_allowed"].isna().sum()),
        "corrected_snap_player_games": int(games["snap_corrected"].sum()),
        "coverage_note": "Observed source coverage only; appearance in a week does not establish complete coverage.",
    }
    if roles is not None:
        summary["unmatched_roster_player_games"] = int(roles["_merge"].eq("left_only").sum())
    return summary


def add_metrics(totals):
    """Keep seasons separate; derive rates with explicit zero-denominator handling."""
    result = totals.copy()
    targets = result["targets"].replace(0, np.nan)
    snaps = result["defensive_snaps"].replace(0, np.nan)
    result["int_per_100_targets"] = 100 * result["interceptions"] / targets
    result["targets_per_100_def_snaps"] = 100 * result["targets"] / snaps
    result["completion_pct_allowed"] = 100 * result["completions_allowed"] / targets
    result["int_per_1000_def_snaps"] = 1000 * result["interceptions"] / snaps
    # Incomplete observed yardage sums must never become full-season yardage rates.
    result["yards_per_target_complete"] = (
        result["yards_allowed_observed"] / targets
    ).where(result["missing_yards_games"].eq(0))
    result["int_ci_lower"] = np.nan
    result["int_ci_upper"] = np.nan
    positive = result["targets"].gt(0)
    assert result.loc[positive, "interceptions"].le(result.loc[positive, "targets"]).all()
    if positive.any():
        lower, upper = proportion_confint(
            result.loc[positive, "interceptions"], result.loc[positive, "targets"],
            alpha=0.05, method="wilson",
        )
        result.loc[positive, "int_ci_lower"] = 100 * lower
        result.loc[positive, "int_ci_upper"] = 100 * upper
    return result
