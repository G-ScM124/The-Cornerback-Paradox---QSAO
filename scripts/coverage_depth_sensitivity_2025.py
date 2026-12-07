"""One exploratory early-depth partial-correlation check, with matched game draws."""

from hashlib import sha256
import json

import numpy as np
import pandas as pd

from coverage_period_uncertainty_2025 import correlation, game_blocks, rates
from validate_assignment_rules import PROJECT


def partial_pearson(x, y, z):
    """Equal-observation OLS projection on an intercept plus one linear control."""
    x, y, z = [np.asarray(a, dtype=float) for a in [x, y, z]]
    xc, yc, zc = [a - a.mean(axis=-1, keepdims=True) for a in [x, y, z]]
    zz = (zc ** 2).sum(axis=-1)
    bx = np.divide((xc * zc).sum(axis=-1), zz, out=np.full(zz.shape, np.nan), where=zz > 0)
    by = np.divide((yc * zc).sum(axis=-1), zz, out=np.full(zz.shape, np.nan), where=zz > 0)
    return correlation(xc - bx[..., None] * zc, yc - by[..., None] * zc)


def early_depth_blocks(games, game_ids, ids):
    observed = games.loc[games["week"].le(9) & games["pfr_player_id"].isin(ids)].copy()
    positive = observed["def_targets"].gt(0)
    if not np.isfinite(observed.loc[positive, "def_adot"]).all():
        raise ValueError("Unknown positive-target early depth; do not change the fixed cohort silently")
    observed["depth_sum"] = (observed["def_targets"] * observed["def_adot"]).where(positive, 0)
    sums = observed.groupby(["game_id", "pfr_player_id"])["depth_sum"].sum()
    index = pd.MultiIndex.from_product([game_ids, ids], names=sums.index.names)
    return sums.reindex(index, fill_value=0).to_numpy(float).reshape(len(game_ids), len(ids))


def calculate(games, pairs, repetitions=1000, seed=42):
    if games.duplicated(["game_id", "pfr_player_id"]).any() or pairs["pfr_player_id"].duplicated().any():
        raise ValueError("Duplicate source or paired identities")
    study = pairs.loc[pairs["main_cohort"]].sort_values("pfr_player_id")
    ids = study["pfr_player_id"].tolist()
    if len(ids) < 4 or study["target_weighted_adot_early"].isna().any():
        raise ValueError("Need the unchanged cohort with complete early depth")
    rng = np.random.default_rng(seed)
    point_rates, draw_rates, period_games = [], [], []
    point_depth = draw_depth = None
    for is_early, suffix in [(True, "early"), (False, "late")]:
        game_ids, blocks = game_blocks(games, ids, is_early)
        period_games.append(len(game_ids))
        np.testing.assert_allclose(blocks.sum(axis=0), study[[f"targets_{suffix}",
            f"completions_allowed_{suffix}", f"interceptions_{suffix}"]].to_numpy(float))
        weights = rng.dirichlet(np.ones(len(game_ids)), size=repetitions) * len(game_ids)
        weighted_counts = (weights @ blocks.reshape(len(game_ids), -1)).reshape(repetitions, len(ids), 3)
        point_rates.append(rates(blocks.sum(axis=0)))
        draw_rates.append(rates(weighted_counts))
        if is_early:
            depth_sums = early_depth_blocks(games, game_ids, ids)
            point_depth = depth_sums.sum(axis=0) / blocks[:, :, 0].sum(axis=0)
            draw_depth = (weights @ depth_sums) / weighted_counts[:, :, 0]
            np.testing.assert_allclose(point_depth, study["target_weighted_adot_early"], rtol=1e-12, atol=1e-12)
    x, y = point_rates[0][:, 0], point_rates[1][:, 1]
    dx, dy = draw_rates[0][:, :, 0], draw_rates[1][:, :, 1]
    raw, partial = float(correlation(x, y)), float(partial_pearson(x, y, point_depth))
    raw_draws, partial_draws = correlation(dx, dy), partial_pearson(dx, dy, draw_depth)
    points = [raw, partial, partial - raw]
    samples = [raw_draws, partial_draws, partial_draws - raw_draws]
    labels = ["Unadjusted Pearson", "Partial Pearson controlling early depth", "Partial minus unadjusted"]
    summary = []
    for label, point, values in zip(labels, points, samples):
        valid = np.isfinite(values)
        bounds = np.quantile(values[valid], [.025, .975]) if valid.any() else [np.nan, np.nan]
        summary.append({"statistic": label, "CBs": len(ids), "estimate": point,
                        "credible_lower_95": bounds[0], "credible_upper_95": bounds[1],
                        "valid_draws": int(valid.sum()), "undefined_draws": int((~valid).sum())})
    draws = pd.DataFrame({"draw": np.arange(repetitions), "unadjusted": raw_draws,
                          "partial": partial_draws, "partial_minus_unadjusted": partial_draws - raw_draws})
    metadata = {"main_CBs": len(ids), "period_game_counts": period_games, "repetitions": repetitions, "seed": seed,
                "control": "Early target-weighted source aDOT, linear with intercept",
                "early_depth_recomputed_per_draw": True, "projections_refitted_per_draw": True,
                "cohort_reselected": False, "CB_weights": "Equal, including both projection fits",
                "future_prediction_model": False, "2022_assignment_final_test_evaluated": False,
                "limitations": ["Exploratory single-control sensitivity, not the main unadjusted comparison.",
                                "Conditional on source labels, observed games and selected CBs.",
                                "Rounded average depth is not a complete matchup or target-distribution adjustment.",
                                "No causal allocation to coverage skill, QB fault or luck."]}
    return pd.DataFrame(summary), draws, metadata


def main():
    destination = PROJECT / "data/processed"
    source = destination / "cb_game_2025.parquet"
    pairs = destination / "cb_coverage_period_pairs_2025.parquet"
    previous = destination / "cb_coverage_period_draws_2025.parquet"
    settings_path = destination / "cb_coverage_period_uncertainty_2025_metadata.json"
    settings = json.loads(settings_path.read_text())
    summary, draws, metadata = calculate(pd.read_parquet(source), pd.read_parquet(pairs),
                                         repetitions=settings["repetitions"], seed=settings["seed"])
    saved_draws = pd.read_parquet(previous)
    old = saved_draws.loc[saved_draws.comparison.eq("Early completion percentage vs later INT density")
                          & saved_draws.method.eq("Pearson")].sort_values("draw")
    np.testing.assert_allclose(old["correlation"], draws["unadjusted"], rtol=1e-12, atol=1e-12)
    metadata["unadjusted_draws_match_previous"] = True
    metadata["source_hashes"] = {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
                                 for p in [source, pairs, previous, settings_path,
                                           PROJECT / "scripts/coverage_period_uncertainty_2025.py",
                                           PROJECT / "scripts/coverage_depth_sensitivity_2025.py",
                                           PROJECT / "docs/coverage_depth_sensitivity_2025.md"]}
    summary.to_csv(destination / "cb_coverage_depth_sensitivity_2025.csv", index=False)
    draws.to_parquet(destination / "cb_coverage_depth_draws_2025.parquet", index=False)
    (destination / "cb_coverage_depth_sensitivity_2025_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(summary.to_string(index=False))
    print("Matched all existing unadjusted game-weight draws; original cohort and outputs unchanged.")


if __name__ == "__main__":
    main()
