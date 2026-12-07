"""Game-cluster bootstrap for the 2022 primary-target comparison.

Uses only the saved measurement table; never reads tracking CSVs. The cohort is
chosen once from the original measured sample. Every draw samples whole observed
games with replacement and refits the leave-CB-out scheme and smoothed receiver
references. Percentile intervals describe stability conditional on this cohort,
sample selection and benchmark definitions, treating games as independent blocks.
They do not establish equivalence to zero or identify a causal coverage effect.

Draws without an estimable correlation for every original cohort member remain
undefined and are explicitly counted; no missing rates are replaced with zero.
"""

import numpy as np
import pandas as pd


SEPARATION_METRICS = [
    "mean_release_separation",
    "scheme_adjusted_separation",
    "receiver_scheme_adjusted_separation",
]


def _summarize_cbs(rows, smoothing):
    distance = "release_separation_yards"
    scheme = rows.groupby("pff_manZone", observed=True, dropna=False)[distance]
    own_scheme = rows.groupby(
        ["cb_id", "pff_manZone"], observed=True, dropna=False
    )[distance]
    other_scheme_n = scheme.transform("size") - own_scheme.transform("size")
    scheme_reference = (
        scheme.transform("sum") - own_scheme.transform("sum")
    ) / other_scheme_n.where(other_scheme_n.gt(0))

    receiver = rows.groupby(
        ["target_id", "pff_manZone"], observed=True, dropna=False
    )[distance]
    own_receiver = rows.groupby(
        ["cb_id", "target_id", "pff_manZone"], observed=True, dropna=False
    )[distance]
    other_receiver_n = receiver.transform("size") - own_receiver.transform("size")
    other_receiver_sum = receiver.transform("sum") - own_receiver.transform("sum")
    receiver_reference = (
        other_receiver_sum + smoothing * scheme_reference
    ) / (other_receiver_n + smoothing)

    measured = rows.assign(
        scheme_adjusted_separation=rows[distance] - scheme_reference,
        receiver_scheme_adjusted_separation=rows[distance] - receiver_reference,
    )
    summary = measured.groupby("cb_id", observed=True).agg(
        measured_targets=(distance, "size"),
        cb_interceptions=("hadInterception", "sum"),
        mean_release_separation=(distance, "mean"),
        scheme_adjusted_separation=("scheme_adjusted_separation", "mean"),
        receiver_scheme_adjusted_separation=(
            "receiver_scheme_adjusted_separation", "mean"
        ),
    )
    summary["interceptions_per_100_targets"] = (
        100 * summary["cb_interceptions"] / summary["measured_targets"]
    )
    return summary


def _correlations(summary, cohort):
    selected = summary.reindex(cohort)
    fields = SEPARATION_METRICS + ["interceptions_per_100_targets"]
    values = selected[fields].to_numpy(dtype=float)
    if not np.isfinite(values).all() or np.ptp(values[:, -1]) == 0:
        return np.full(len(SEPARATION_METRICS), np.nan)
    return np.array([
        np.corrcoef(values[:, column], values[:, -1])[0, 1]
        if np.ptp(values[:, column]) > 0 else np.nan
        for column in range(len(SEPARATION_METRICS))
    ])


def _weighted_summary(rows, row_weights, smoothing):
    """The same estimators using positive game weights; unit weights recover the original."""
    work = rows.copy()
    work["_weight"] = np.asarray(row_weights, dtype=float)
    if not np.isfinite(work["_weight"]).all() or not work["_weight"].gt(0).all():
        raise ValueError("Every game weight must be positive and finite")
    work["_distance_sum"] = work["_weight"] * work["release_separation_yards"]
    work["_int_sum"] = work["_weight"] * work["hadInterception"]

    def totals(keys):
        return work.groupby(keys, observed=True, dropna=False)[
            ["_weight", "_distance_sum"]
        ].transform("sum")

    other_scheme = totals("pff_manZone") - totals(["cb_id", "pff_manZone"])
    scheme_reference = other_scheme["_distance_sum"] / other_scheme["_weight"]
    other_receiver = totals(["target_id", "pff_manZone"]) - totals(
        ["cb_id", "target_id", "pff_manZone"]
    )
    receiver_reference = (
        other_receiver["_distance_sum"] + smoothing * scheme_reference
    ) / (other_receiver["_weight"] + smoothing)

    work["_scheme_sum"] = work["_weight"] * (
        work["release_separation_yards"] - scheme_reference
    )
    work["_receiver_sum"] = work["_weight"] * (
        work["release_separation_yards"] - receiver_reference
    )
    sums = work.groupby("cb_id", observed=True)[
        ["_weight", "_distance_sum", "_int_sum", "_scheme_sum", "_receiver_sum"]
    ].sum(min_count=1)
    # Refit all means, INT rates and references with the SAME game weights.
    return pd.DataFrame({
        "measured_targets": sums["_weight"],
        "mean_release_separation": sums["_distance_sum"] / sums["_weight"],
        "scheme_adjusted_separation": sums["_scheme_sum"] / sums["_weight"],
        "receiver_scheme_adjusted_separation": sums["_receiver_sum"] / sums["_weight"],
        "interceptions_per_100_targets": 100 * sums["_int_sum"] / sums["_weight"],
    })


def bayesian_game_bootstrap(
    measurement_table, repetitions=1000, min_targets=20, smoothing=10,
    seed=42, progress_every=100,
):
    """Positive Dirichlet game weights; return Bayesian-bootstrap credible bands.

    Each observed game gets one shared weight: G * Dirichlet(1,...,1), where
    G is the number of observed games. This keeps every original CB represented.
    The weights average one, preserving the nominal scale of the smoothing
    parameter. The correlation gives each eligible CB equal weight, as before;
    game weights alter the per-CB summaries and benchmarks, not CB importance.

    These are equal-tail 95% Bayesian-bootstrap credible bands conditional on
    observed game support and the fixed original cohort, NOT ordinary bootstrap
    confidence intervals. They describe game-composition sensitivity, cannot
    generate unseen INT events for zero-INT CBs, and do not model latent CB skill
    or measurement error. See Rubin (1981), doi:10.1214/aos/1176345338.
    """
    if repetitions < 2 or min_targets < 1 or smoothing <= 0:
        raise ValueError("Need repetitions >= 2, min_targets >= 1 and smoothing > 0")
    fields = [
        "gameId", "playId", "cb_id", "target_id", "pff_manZone",
        "hadInterception", "release_separation_yards",
    ]
    rows = measurement_table.loc[
        measurement_table["coordinates_ok"]
        & measurement_table["playNullifiedByPenalty"].eq("N"), fields
    ].copy()
    if rows.empty or rows[fields].isna().any().any():
        raise ValueError("Measured records require complete identities, scheme and distance")
    if not np.isfinite(rows["release_separation_yards"]).all():
        raise ValueError("Measured distances must be finite")
    if rows.duplicated(["gameId", "playId", "cb_id"]).any():
        raise ValueError("Original table must have one record per CB and play")
    if not rows["hadInterception"].isin([0, 1]).all():
        raise ValueError("hadInterception must be binary")
    original = _summarize_cbs(rows, smoothing)
    cohort = original.index[original["measured_targets"].ge(min_targets)]
    game_codes, game_ids = pd.factorize(rows["gameId"], sort=False)
    if len(cohort) < 3 or len(game_ids) < 2:
        raise ValueError("Need at least three eligible CBs and two observed games")
    point = _correlations(original, cohort)
    if not np.isfinite(point).all():
        raise ValueError("Original correlations are not estimable")

    rng = np.random.default_rng(seed)
    draws = np.full((repetitions, len(SEPARATION_METRICS)), np.nan)
    for draw in range(repetitions):
        game_weights = len(game_ids) * rng.dirichlet(np.ones(len(game_ids)))
        summaries = _weighted_summary(rows, game_weights[game_codes], smoothing)
        draws[draw] = _correlations(summaries, cohort)
        if progress_every and (draw + 1) % progress_every == 0:
            print(f"Bayesian game bootstrap: {draw + 1:,}/{repetitions:,}", flush=True)

    valid = np.isfinite(draws).all(axis=1)
    if valid.any():
        lower, upper = np.quantile(draws[valid], [0.025, 0.975], axis=0)
    else:
        lower = upper = np.full(len(SEPARATION_METRICS), np.nan)
    intervals = pd.DataFrame({
        "correlation": point,
        "credible_lower_95": lower,
        "credible_upper_95": upper,
        "valid_draws": int(valid.sum()),
    }, index=pd.Index(SEPARATION_METRICS, name="separation_metric"))
    diagnostics = {
        "method": "Bayesian bootstrap with positive Dirichlet game weights",
        "measured_matchups": len(rows),
        "observed_games": len(game_ids),
        "fixed_CB_cohort": len(cohort),
        "minimum_original_targets": min_targets,
        "smoothing_weight": smoothing,
        "requested_draws": repetitions,
        "undefined_draws": int((~valid).sum()),
        "seed": seed,
    }
    return {"intervals": intervals, "diagnostics": diagnostics}


def bootstrap_correlations(
    measurement_table, repetitions=1000, min_targets=20, smoothing=10,
    seed=42, progress_every=100,
):
    """Return point estimates, approximate 95% percentile intervals and diagnostics.

    Eligibility is fixed at >= min_targets in the ORIGINAL measured sample, not
    reapplied inside each draw. A CB with no sampled targets has an undefined rate,
    making that draw non-estimable for the fixed cohort. Report undefined draws
    alongside intervals; valid-draw intervals condition on estimability. If this
    happens often, inspect the cohort's game support before using the intervals.
    Smoothing is a preselected reference weight, not tuned on INT correlations.
    """
    if repetitions < 2 or min_targets < 1 or smoothing <= 0:
        raise ValueError("Need repetitions >= 2, min_targets >= 1 and smoothing > 0")
    columns = [
        "gameId", "playId", "cb_id", "target_id", "pff_manZone",
        "hadInterception", "release_separation_yards",
    ]
    rows = measurement_table.loc[
        measurement_table["coordinates_ok"]
        & measurement_table["playNullifiedByPenalty"].eq("N"),
        columns,
    ].copy()
    if rows.empty or rows[columns].isna().any().any():
        raise ValueError("Measured records require nonmissing identities, scheme and distance")
    if not np.isfinite(rows["release_separation_yards"]).all():
        raise ValueError("Measured separation must be finite")
    if rows.duplicated(["gameId", "playId", "cb_id"]).any():
        raise ValueError("Original table must have one record per CB and play")
    if not rows["hadInterception"].isin([0, 1]).all():
        raise ValueError("hadInterception must contain binary CB interception credit")

    original = _summarize_cbs(rows, smoothing)
    cohort = original.index[original["measured_targets"].ge(min_targets)]
    game_ids = rows["gameId"].unique()
    if len(cohort) < 3 or len(game_ids) < 2:
        raise ValueError("Need at least three eligible CBs and two observed games")
    point = _correlations(original, cohort)
    if not np.isfinite(point).all():
        raise ValueError("Original correlations are not estimable")

    rng = np.random.default_rng(seed)
    draws = np.full((repetitions, len(SEPARATION_METRICS)), np.nan)
    for draw in range(repetitions):
        sampled_games = pd.DataFrame({
            "gameId": rng.choice(game_ids, size=len(game_ids), replace=True)
        })
        # Repeated game IDs intentionally copy every row of a sampled game.
        sampled_rows = sampled_games.merge(rows, on="gameId", how="inner", sort=False)
        draws[draw] = _correlations(_summarize_cbs(sampled_rows, smoothing), cohort)
        if progress_every and (draw + 1) % progress_every == 0:
            print(f"Bootstrap: {draw + 1:,}/{repetitions:,} game resamples", flush=True)

    valid = np.isfinite(draws).all(axis=1)
    if valid.any():
        lower, upper = np.quantile(draws[valid], [0.025, 0.975], axis=0)
    else:
        lower = upper = np.full(len(SEPARATION_METRICS), np.nan)
    intervals = pd.DataFrame({
        "correlation": point,
        "lower_95": lower,
        "upper_95": upper,
        "valid_draws": int(valid.sum()),
    }, index=pd.Index(SEPARATION_METRICS, name="separation_metric"))
    diagnostics = {
        "measured_matchups": len(rows),
        "observed_games": len(game_ids),
        "fixed_CB_cohort": len(cohort),
        "minimum_original_targets": min_targets,
        "smoothing_weight": smoothing,
        "requested_draws": repetitions,
        "undefined_draws": int((~valid).sum()),
        "seed": seed,
    }
    return {"intervals": intervals, "diagnostics": diagnostics}
