"""Validate fixed geometric baselines against recorded 2022 receiver assignments.

Development: weeks 1–4. Validation: weeks 5–6. Final-test weeks 7–9 are
reserved: proposals are saved without ground-truth or correctness fields, and
their agreement is not evaluated here. No 2023 assignments or INT rates are made.
"""

from hashlib import sha256
from pathlib import Path
import json

import numpy as np
import pandas as pd


PROJECT = Path(__file__).resolve().parents[1]
KEYS = ["gameId", "playId", "cb_id"]
GAME_PLAY = ["gameId", "playId"]
RULES = {
    "Nearest receiver": "nearest_accepts",
    "Nearest with distance/margin screen": "screened_accepts",
}


def phase_for_week(week):
    return pd.cut(week, [0, 4, 6, 9], labels=["development", "validation", "reserved_final"])


def receiver_pool(raw, release):
    columns = GAME_PLAY + ["nflId", "teamAbbr", "wasRunningRoute", "wasTargettedReceiver",
                           "pff_primaryDefensiveCoverageMatchupNflId", "wasInitialPassRusher"]
    participants = pd.read_csv(raw / "player_play.csv", usecols=columns)
    people = pd.read_csv(raw / "players.csv", usecols=["nflId", "position"])
    plays = pd.read_csv(raw / "plays.csv", usecols=GAME_PLAY + [
        "passResult", "playNullifiedByPenalty", "qbSpike", "possessionTeam", "defensiveTeam", "pff_manZone"])
    games = pd.read_csv(raw / "games.csv", usecols=["gameId", "week"])
    plays = plays.merge(games, on="gameId", how="left", validate="many_to_one")
    plays = plays.loc[plays["passResult"].isin(["C", "I", "IN"])
                      & plays["playNullifiedByPenalty"].eq("N") & plays["qbSpike"].eq(False)]
    all_players = participants.merge(people, on="nflId", how="left", validate="many_to_one").merge(
        plays, on=GAME_PLAY, how="inner", validate="many_to_one")
    universe = all_players.loc[all_players["position"].eq("CB")
                               & all_players["teamAbbr"].eq(all_players["defensiveTeam"])].copy()
    universe = universe.rename(columns={"nflId": "cb_id"})
    universe["phase"] = phase_for_week(universe["week"])
    frames = release[GAME_PLAY + ["frameId"]].drop_duplicates()
    frames["release_frames"] = frames.groupby(GAME_PLAY)["frameId"].transform("size")
    single = frames.loc[frames["release_frames"].eq(1), GAME_PLAY + ["frameId"]]
    points = release.merge(single, on=GAME_PLAY + ["frameId"], how="inner", validate="many_to_one")
    route_players = all_players.loc[
        all_players["teamAbbr"].eq(all_players["possessionTeam"])
        & (all_players["wasRunningRoute"].eq(1) | all_players["wasTargettedReceiver"].eq(1)),
        GAME_PLAY + ["nflId", "possessionTeam"],
    ]
    pool = route_players.merge(points, on=GAME_PLAY + ["nflId"], how="inner", validate="one_to_one")
    pool = pool.loc[pool["club"].eq(pool["possessionTeam"])
                    & np.isfinite(pool[["x", "y"]]).all(axis=1)]
    pool = pool.rename(columns={"frameId": "release_frame", "nflId": "receiver_id",
                                "x": "receiver_x", "y": "receiver_y"})
    return pool[GAME_PLAY + ["release_frame", "receiver_id", "receiver_x", "receiver_y"]], universe, games


def build_proposals(labels, pool):
    feature_columns = KEYS + ["release_frame", "week", "pff_manZone", "cb_x", "cb_y"]
    features = labels[feature_columns].copy()
    pairs = features.merge(pool, on=GAME_PLAY + ["release_frame"], how="inner", validate="many_to_many")
    if pairs.duplicated(KEYS + ["receiver_id"]).any():
        raise ValueError("Candidate receiver identities must be unique for each CB and play")
    pairs["candidate_distance"] = np.hypot(pairs["cb_x"] - pairs["receiver_x"],
                                           pairs["cb_y"] - pairs["receiver_y"])
    pairs = pairs.sort_values(KEYS + ["candidate_distance", "receiver_id"], kind="stable")
    pairs["candidate_rank"] = pairs.groupby(KEYS).cumcount()
    first = pairs.loc[pairs["candidate_rank"].eq(0), KEYS + ["receiver_id", "candidate_distance"]].rename(
        columns={"receiver_id": "proposed_receiver_id", "candidate_distance": "nearest_distance"})
    second = pairs.loc[pairs["candidate_rank"].eq(1), KEYS + ["candidate_distance"]].rename(
        columns={"candidate_distance": "second_distance"})
    counts = pairs.groupby(KEYS).size().rename("candidate_receivers").reset_index()
    proposals = features.merge(first, on=KEYS, how="left", validate="one_to_one").merge(
        second, on=KEYS, how="left", validate="one_to_one").merge(
        counts, on=KEYS, how="left", validate="one_to_one")
    proposals["distance_margin"] = proposals["second_distance"] - proposals["nearest_distance"]
    proposals["tied_nearest"] = np.isclose(proposals["nearest_distance"], proposals["second_distance"],
                                            atol=1e-9, rtol=0)
    proposals["nearest_accepts"] = proposals["nearest_distance"].notna() & ~proposals["tied_nearest"]
    proposals["screened_accepts"] = (proposals["nearest_accepts"] & proposals["nearest_distance"].le(5)
                                       & proposals["distance_margin"].ge(2)
                                       & proposals["candidate_receivers"].ge(2))
    proposals["phase"] = phase_for_week(proposals["week"])
    # Check measurement consistency without calculating any final-test agreement.
    truth_presence = pairs.merge(labels[KEYS + ["assigned_receiver_id", "release_separation_yards"]],
                                  on=KEYS, validate="many_to_one")
    truth_presence = truth_presence.loc[truth_presence["receiver_id"].eq(truth_presence["assigned_receiver_id"])]
    if len(truth_presence) != len(labels):
        raise ValueError("Some labeled receivers are absent from the observable route candidate pool")
    np.testing.assert_allclose(truth_presence["candidate_distance"],
                               truth_presence["release_separation_yards"], rtol=1e-12, atol=1e-12)
    if proposals["nearest_distance"].isna().any():
        raise ValueError("No candidate pool for some usable labeled records")
    return proposals, pairs


def evaluate_rows(proposals, labels, distance_column="nearest_distance",
                  true_distance_column="release_separation_yards", require_nearest_distance=True):
    evaluated = proposals.loc[proposals["phase"].isin(["development", "validation"])].merge(
        labels[KEYS + ["assigned_receiver_id", true_distance_column, "intended_target_id",
                       "assignment_targeted", "pff_secondaryDefensiveCoverageMatchupNflId"]],
        on=KEYS, how="left", validate="one_to_one")
    evaluated["primary_agrees"] = evaluated["proposed_receiver_id"].eq(evaluated["assigned_receiver_id"])
    secondary = evaluated["pff_secondaryDefensiveCoverageMatchupNflId"]
    evaluated["primary_or_secondary_agrees"] = (
        evaluated["primary_agrees"] | (secondary.notna() & evaluated["proposed_receiver_id"].eq(secondary)))
    evaluated["target_known"] = evaluated["assignment_targeted"].notna()
    evaluated["recorded_targeted"] = (
        evaluated["assignment_targeted"].eq(True).fillna(False)
        | (secondary.notna() & secondary.eq(evaluated["intended_target_id"])))
    evaluated["proposed_targeted"] = evaluated["proposed_receiver_id"].eq(evaluated["intended_target_id"])
    evaluated["separation_error"] = evaluated[distance_column] - evaluated[true_distance_column]
    if require_nearest_distance and evaluated["separation_error"].gt(1e-9).any():
        raise ValueError("Nearest distance cannot exceed the available recorded-primary distance")
    evaluated["recorded_separation_band"] = pd.cut(
        evaluated[true_distance_column], [-np.inf, 2, 5, 10, np.inf],
        labels=["0–<2", "2–<5", "5–<10", "10+"], right=False)
    return evaluated


def counts_for_rule(rows, accepted_column):
    accepted = rows[accepted_column]
    known = rows["target_known"]
    positive = rows["recorded_targeted"]
    proposed = rows["proposed_targeted"]
    return pd.DataFrame({
        "gameId": rows["gameId"], "labeled_rows": 1, "accepted": accepted.astype(int),
        "primary_correct": (accepted & rows["primary_agrees"]).astype(int),
        "primary_or_secondary_correct": (accepted & rows["primary_or_secondary_agrees"]).astype(int),
        "target_positives": (known & positive).astype(int),
        "accepted_target_positives": (accepted & known & positive).astype(int),
        "proposed_target_positives": (accepted & known & proposed).astype(int),
        "true_target_positives": (accepted & known & positive & proposed).astype(int),
        "separation_error_sum": np.where(accepted, rows["separation_error"], 0),
    }).groupby("gameId").sum()


def ratio_values(totals):
    """Array columns match counts_for_rule's numeric columns."""
    def divide(n, d):
        return np.divide(totals[..., n], totals[..., d],
                         out=np.full(totals.shape[:-1], np.nan), where=totals[..., d] > 0)
    return {
        "acceptance_rate": divide(1, 0), "primary_accuracy": divide(2, 1),
        "primary_or_secondary_accuracy": divide(3, 1),
        "target_precision": divide(7, 6), "target_recall_all": divide(7, 4),
        "target_recall_if_accepted": divide(7, 5), "mean_separation_error": divide(8, 1),
    }


def performance_tables(evaluated, games, repetitions=1000, seed=42, rules=None):
    rules = RULES if rules is None else rules
    rng = np.random.default_rng(seed)
    metrics = []
    error_bands = []
    for phase, week_mask in [("development", games["week"].le(4)),
                              ("validation", games["week"].between(5, 6))]:
        game_ids = pd.Index(games.loc[week_mask, "gameId"])
        weights = rng.multinomial(len(game_ids), np.ones(len(game_ids)) / len(game_ids), size=repetitions)
        phase_rows = evaluated.loc[evaluated["phase"].eq(phase)]
        for scheme in ["All", "Man", "Zone", "Other"]:
            group = phase_rows if scheme == "All" else phase_rows.loc[phase_rows["pff_manZone"].eq(scheme)]
            for rule, column in rules.items():
                by_game = counts_for_rule(group, column).reindex(game_ids, fill_value=0)
                counts = by_game.to_numpy(dtype=float)
                totals = counts.sum(axis=0)
                point = ratio_values(totals)
                sampled = ratio_values(weights @ counts)
                result = {"phase": phase, "scheme": scheme, "rule": rule,
                          "games_in_partition": len(game_ids), "labeled_rows": int(totals[0]),
                          "accepted": int(totals[1]), "recorded_target_positives": int(totals[4]),
                          "predicted_target_positives": int(totals[6]), "true_target_positives": int(totals[7])}
                for metric, value in point.items():
                    result[metric] = float(value)
                    valid = np.isfinite(sampled[metric])
                    result[f"{metric}_valid_draws"] = int(valid.sum())
                    bounds = np.quantile(sampled[metric][valid], [0.025, 0.975]) if valid.any() else [np.nan, np.nan]
                    result[f"{metric}_lower_95"], result[f"{metric}_upper_95"] = bounds
                metrics.append(result)
                for band, b in group.groupby("recorded_separation_band", observed=True):
                    accepted = b.loc[b[column]]
                    error_bands.append({
                        "phase": phase, "scheme": scheme, "rule": rule, "recorded_separation_band": str(band),
                        "labeled_rows": len(b), "accepted": len(accepted),
                        "acceptance_rate": len(accepted) / len(b),
                        "primary_accuracy": accepted["primary_agrees"].mean(),
                        "mean_separation_error": accepted["separation_error"].mean(),
                    })
    return pd.DataFrame(metrics), pd.DataFrame(error_bands)


def main():
    raw = PROJECT / "data/raw/bdb2025"
    destination = PROJECT / "data/staging/assignment_validation_2022"
    destination.mkdir(parents=True, exist_ok=True)
    original = pd.read_parquet(PROJECT / "data/processed/cb_primary_route_release_2022.parquet")
    labels = original.loc[original["candidate_usable"]].copy()
    release = pd.read_parquet(PROJECT / "data/staging/tracking_2022/release_player_positions.parquet")
    pool, universe, games = receiver_pool(raw, release)
    proposals, pairs = build_proposals(labels, pool)
    evaluated = evaluate_rows(proposals, labels)
    metrics, errors = performance_tables(evaluated, games)
    evaluated.to_parquet(destination / "dev_validation_predictions.parquet", index=False)
    proposals.loc[proposals["phase"].eq("reserved_final")].to_parquet(
        destination / "reserved_final_proposals.parquet", index=False)
    pairs.to_parquet(destination / "candidate_receiver_pairs.parquet", index=False)
    metrics.to_csv(destination / "rule_metrics.csv", index=False)
    errors.to_csv(destination / "error_by_recorded_separation.csv", index=False)
    available = labels[KEYS].assign(usable_primary_label=True)
    universe = universe.merge(available, on=KEYS, how="left", validate="one_to_one")
    universe["usable_primary_label"] = universe["usable_primary_label"].eq(True)
    universe["primary_ID_present"] = universe["pff_primaryDefensiveCoverageMatchupNflId"].notna()
    availability = universe.groupby(["phase", "pff_manZone"], observed=True).agg(
        defensive_CB_pass_records=("cb_id", "size"),
        primary_ID_present=("primary_ID_present", "sum"),
        usable_primary_labels=("usable_primary_label", "sum"))
    availability.to_csv(destination / "source_label_coverage.csv")
    metadata = {
        "audit_date": "2026-12-06", "reference_year": 2022,
        "development_weeks": [1, 4], "validation_weeks": [5, 6], "reserved_final_weeks": [7, 9],
        "development_games": int(games.loc[games["week"].le(4), "gameId"].nunique()),
        "validation_games": int(games.loc[games["week"].between(5, 6), "gameId"].nunique()),
        "reserved_final_games": int(games.loc[games["week"].between(7, 9), "gameId"].nunique()),
        "eligible_defensive_CB_pass_records": len(universe), "usable_primary_labels": len(labels),
        "evaluated_development_rows": int(evaluated["phase"].eq("development").sum()),
        "evaluated_validation_rows": int(evaluated["phase"].eq("validation").sum()),
        "reserved_final_proposals": int(proposals["phase"].eq("reserved_final").sum()),
        "final_test_performance_evaluated": False,
        "tied_nearest_proposals_dev_validation": int(evaluated["tied_nearest"].sum()),
        "bootstrap_repetitions": 1000, "seed": 42,
        "distance_screen_max_yards": 5, "distance_margin_min_yards": 2,
        "target_ground_truth": "Recorded primary-or-secondary targeting, only where intended target is known",
        "timing": "Verified 2022 pass_forward frame; 2023 boundary equivalence is not established",
        "source_hashes": {
            str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
            for p in [PROJECT / "data/processed/cb_primary_route_release_2022.parquet",
                      PROJECT / "data/staging/tracking_2022/release_player_positions.parquet",
                      raw / "player_play.csv", raw / "players.csv", raw / "plays.csv", raw / "games.csv"]
        },
        "limitations": [
            "Accuracy is conditional on usable recorded primary assignments, not all defensive participation.",
            "Nearest distance can understate recorded-primary distance on errors.",
            "The screened rule selects tight, geometrically separated situations and can omit loose coverage.",
            "Primary and secondary charting is not exclusive or film-validated responsibility.",
            "Final games have appeared in earlier coverage research, but assignment agreement is reserved here.",
            "No 2023 CB assignments, attributed targets or INT correlations are produced.",
        ],
    }
    (destination / "summary.json").write_text(json.dumps(metadata, indent=2) + "\n")
    display = ["phase", "scheme", "rule", "labeled_rows", "accepted", "primary_accuracy",
               "primary_or_secondary_accuracy", "target_precision", "target_recall_all", "mean_separation_error"]
    print(metrics[display].to_string(index=False))
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
