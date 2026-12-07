"""Fixed-cohort game-weight uncertainty for the separate 2025 outcome-proxy check."""

from hashlib import sha256
import json

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from validate_assignment_rules import PROJECT


COMPARISONS = ["Completion percentage: early vs late",
               "Early completion percentage vs later INT density",
               "INT density: early vs late"]


def correlation(x, y, method="Pearson"):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    if method == "Spearman":
        x, y = rankdata(x, axis=-1), rankdata(y, axis=-1)
    elif method != "Pearson":
        raise ValueError("Unknown correlation method")
    x, y = x - x.mean(axis=-1, keepdims=True), y - y.mean(axis=-1, keepdims=True)
    denominator = np.sqrt((x ** 2).sum(axis=-1) * (y ** 2).sum(axis=-1))
    return np.divide((x * y).sum(axis=-1), denominator,
                     out=np.full(denominator.shape, np.nan), where=denominator > 0)


def rates(counts):
    # Last axis: source targets, completions allowed, recorded INTs.
    targets = counts[..., 0]
    return np.stack([np.divide(100 * counts[..., j], targets,
                                out=np.full(targets.shape, np.nan), where=targets > 0)
                     for j in [1, 2]], axis=-1)


def metric_vectors(early, late):
    return [(early[..., 0], late[..., 0]), (early[..., 0], late[..., 1]), (early[..., 1], late[..., 1])]


def game_blocks(games, ids, early):
    selected_period = games.loc[games["week"].le(9).eq(early)]
    game_ids = pd.Index(sorted(selected_period["game_id"].unique()))
    observed = selected_period.groupby(["game_id", "pfr_player_id"])[
        ["def_targets", "def_completions_allowed", "def_ints"]].sum()
    index = pd.MultiIndex.from_product([game_ids, ids], names=observed.index.names)
    blocks = observed.reindex(index, fill_value=0).to_numpy(float).reshape(len(game_ids), len(ids), 3)
    return game_ids, blocks


def calculate(games, pairs, repetitions=1000, seed=42):
    if games.duplicated(["game_id", "pfr_player_id"]).any() or pairs["pfr_player_id"].duplicated().any():
        raise ValueError("Duplicate source or paired player identities")
    study = pairs.loc[pairs["main_cohort"]].sort_values("pfr_player_id").copy()
    ids = study["pfr_player_id"].tolist()
    if len(ids) < 3:
        raise ValueError("Need at least three fixed-cohort CBs")
    rng = np.random.default_rng(seed)
    point_rates, draw_rates, period_games = [], [], []
    for is_early, suffix in [(True, "early"), (False, "late")]:
        game_ids, blocks = game_blocks(games, ids, is_early)
        period_games.append(len(game_ids))
        np.testing.assert_allclose(blocks.sum(axis=0), study[[f"targets_{suffix}",
            f"completions_allowed_{suffix}", f"interceptions_{suffix}"]].to_numpy(float))
        weights = rng.dirichlet(np.ones(len(game_ids)), size=repetitions) * len(game_ids)
        if not (weights > 0).all():
            raise ValueError("Expected positive observed-game weights")
        weighted = (weights @ blocks.reshape(len(game_ids), -1)).reshape(repetitions, len(ids), 3)
        point_rates.append(rates(blocks.sum(axis=0)))
        draw_rates.append(rates(weighted))
    point_vectors = metric_vectors(*point_rates)
    draw_vectors = metric_vectors(*draw_rates)
    summary, draws = [], []
    for name, (x, y), (dx, dy) in zip(COMPARISONS, point_vectors, draw_vectors):
        for method in ["Pearson", "Spearman"]:
            point = float(correlation(x, y, method))
            sampled = correlation(dx, dy, method)
            valid = np.isfinite(sampled)
            bounds = np.quantile(sampled[valid], [.025, .975]) if valid.any() else [np.nan, np.nan]
            summary.append({"comparison": name, "method": method, "CBs": len(ids), "estimate": point,
                            "credible_lower_95": bounds[0], "credible_upper_95": bounds[1],
                            "valid_draws": int(valid.sum()), "undefined_draws": int((~valid).sum())})
            draws.append(pd.DataFrame({"draw": np.arange(repetitions), "comparison": name,
                                       "method": method, "correlation": sampled}))
    sensitivity = []
    for minimum in [10, 20, 30]:
        group = pairs.loc[pairs[f"eligible_{minimum}_targets_each"]]
        early = group[["completion_pct_allowed_early", "INTs_per_100_source_targets_early"]].to_numpy(float)
        late = group[["completion_pct_allowed_late", "INTs_per_100_source_targets_late"]].to_numpy(float)
        for name, (x, y) in zip(COMPARISONS, metric_vectors(early, late)):
            for method in ["Pearson", "Spearman"]:
                point = float(correlation(x, y, method)) if len(group) >= 3 else np.nan
                sensitivity.append({"minimum_targets_each_period": minimum, "CBs": len(group),
                                    "comparison": name, "method": method, "estimate": point})
    metadata = {"method": "Independent-period positive Dirichlet(1) game weights, shared across CBs and statistics",
                "main_CBs": len(ids), "minimum_original_targets_each_period": 20,
                "minimum_original_games_each_period": 5, "period_game_counts": period_games,
                "repetitions": repetitions, "seed": seed,
                "early_recorded_INTs_main_cohort": int(study["interceptions_early"].sum()),
                "late_recorded_INTs_main_cohort": int(study["interceptions_late"].sum()),
                "cohort_reselected_in_draws": False, "correlation_weights": "Equal CBs, not target-weighted",
                "source_rows_changed": False, "2022_assignment_final_test_evaluated": False}
    return pd.DataFrame(summary), pd.concat(draws, ignore_index=True), pd.DataFrame(sensitivity), metadata


def main():
    source = PROJECT / "data/processed/cb_game_2025.parquet"
    pairs_path = PROJECT / "data/processed/cb_coverage_period_pairs_2025.parquet"
    summary, draws, sensitivity, metadata = calculate(pd.read_parquet(source), pd.read_parquet(pairs_path))
    destination = PROJECT / "data/processed"
    summary.to_csv(destination / "cb_coverage_period_uncertainty_2025.csv", index=False)
    draws.to_parquet(destination / "cb_coverage_period_draws_2025.parquet", index=False)
    sensitivity.to_csv(destination / "cb_coverage_period_sensitivity_2025.csv", index=False)
    metadata["source_hashes"] = {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
                                 for p in [source, pairs_path, PROJECT / "scripts/coverage_period_uncertainty_2025.py",
                                           PROJECT / "docs/coverage_outcomes_2025_uncertainty.md"]}
    metadata["limitations"] = ["Conditional on observed game support, source labels and selected cohort.",
                               "Proxy/outcome periods are distinct, but causality and matchup adjustment are not established.",
                               "Positive weights cannot create unseen events or repair sparse INT support.",
                               "Missing source appearances and cross-game dependence are not resolved."]
    (destination / "cb_coverage_period_uncertainty_2025_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(summary.to_string(index=False))
    print(sensitivity.to_string(index=False))
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
