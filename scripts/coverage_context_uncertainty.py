"""Paired Bayesian game bootstrap for the route/depth-aware reference.

Every draw uses positive Dirichlet game weights, refits the leave-CB-out additive
route/scheme/depth regression and pooled receiver correction, and averages CB
scores on NON-INT primary-target observations. The original target-count cohort
is fixed. The SAME CB score is correlated with non-INT primary-target PD rate,
primary-assignment INT rate, and primary-or-secondary-assignment INT rate.

Differences of correlations are computed within each draw, preserving their
dependence. Bands are Bayesian-bootstrap credible bands conditional on the
observed game support, fixed cohort and chosen benchmark. They do not model
unobserved turnovers for zero-INT CBs, assignment errors, or latent CB quality;
they do not identify a causal effect. No bootstrap output from older references
is reused. Ordinary least-squares fits are accelerated using weighted sufficient
statistics; the receiver correction also excludes the focal CB in each draw.
"""

import numpy as np
import pandas as pd

from coverage_context import PREDICTORS


STATISTICS = [
    "PD correlation (non-INT primary targets)",
    "INT correlation (primary targets)",
    "INT correlation (primary or secondary targets)",
    "PD correlation minus primary INT correlation",
    "PD correlation minus broader INT correlation",
]


def _groups(frame, columns):
    codes, _ = pd.factorize(pd.MultiIndex.from_frame(frame[columns]), sort=False)
    order = np.argsort(codes, kind="stable")
    starts = np.r_[0, np.flatnonzero(np.diff(codes[order])) + 1]
    return codes, order, starts


def _reduce(values, groups):
    _, order, starts = groups
    return np.add.reduceat(values[order], starts, axis=0)


class _ContextEngine:
    def __init__(self, rows, smoothing):
        self.smoothing = smoothing
        self.rows = rows.sort_values("cb_id", kind="stable").reset_index(drop=True)
        r = self.rows
        r["depth_band"] = pd.cut(
            r["passLength"], [-np.inf, 0, 10, 20, np.inf],
            labels=["Behind LOS", "0–<10", "10–<20", "20+"], right=False,
        )
        design = pd.get_dummies(r[PREDICTORS], drop_first=True, dtype=float)
        design.insert(0, "Intercept", 1.0)
        self.x = design.to_numpy()
        self.y = r["release_separation_yards"].to_numpy(dtype=float)
        self.cb_codes, cb_ids = pd.factorize(r["cb_id"], sort=False)
        self.cb_ids = pd.Index(cb_ids)
        self.cb_starts = np.r_[0, np.flatnonzero(np.diff(self.cb_codes)) + 1]
        self.game_codes, game_ids = pd.factorize(r["gameId"], sort=False)
        self.game_ids = pd.Index(game_ids)
        self.receiver_groups = _groups(r, ["target_id", "pff_manZone"])
        self.own_groups = _groups(r, ["cb_id", "target_id", "pff_manZone"])
        self.non_int = r["passResult"].isin(["C", "I"]).to_numpy()
        self.pd_flag = r["passDefensed"].to_numpy(dtype=float)
        self.outer = self.x[:, :, None] * self.x[:, None, :]
        self.xy = self.x * self.y[:, None]

        # Positive weights preserve observed support. Reject unsupported designs
        # rather than silently change the observations contributing to each score.
        for predictor in PREDICTORS:
            total = r.groupby(predictor, observed=True)["cb_id"].transform("size")
            own = r.groupby(["cb_id", predictor], observed=True)["cb_id"].transform("size")
            if (total - own).le(0).any():
                raise ValueError("Some held-out contexts have no other-CB support; review them first")

    def row_statistics(self, game_weights):
        weights = game_weights[self.game_codes]
        per_cb_a = np.add.reduceat(
            weights[:, None, None] * self.outer, self.cb_starts, axis=0
        )
        per_cb_b = np.add.reduceat(
            weights[:, None] * self.xy, self.cb_starts, axis=0
        )
        a = per_cb_a.sum(axis=0)[None, :, :] - per_cb_a
        b = per_cb_b.sum(axis=0)[None, :] - per_cb_b
        try:
            coefficients = np.linalg.solve(a, b[:, :, None])[:, :, 0]
        except np.linalg.LinAlgError:
            coefficients = (
                np.linalg.pinv(a, rcond=1e-12, hermitian=True) @ b[:, :, None]
            )[:, :, 0]
        row_coefficients = coefficients[self.cb_codes]
        context_reference = (self.x * row_coefficients).sum(axis=1)

        # Aggregate weighted counts, distances and feature sums for each receiver
        # group. Subtract the focal CB BEFORE evaluating training residual sums.
        columns = np.column_stack([weights, weights * self.y, weights[:, None] * self.x])
        receiver = _reduce(columns, self.receiver_groups)[self.receiver_groups[0]]
        own = _reduce(columns, self.own_groups)[self.own_groups[0]]
        other = receiver - own
        other_n = np.maximum(other[:, 0], 0)
        residual_sum = other[:, 1] - (other[:, 2:] * row_coefficients).sum(axis=1)
        no_reference = other_n < 1e-10
        other_n[no_reference] = 0
        residual_sum[no_reference] = 0
        reference = context_reference + residual_sum / (other_n + self.smoothing)
        scores = self.y - reference
        return weights, reference, scores

    def summarize(self, game_weights):
        weights, reference, scores = self.row_statistics(game_weights)
        weights_ci = weights * self.non_int
        denominator = np.add.reduceat(weights_ci, self.cb_starts)
        score_numerator = np.add.reduceat(weights_ci * scores, self.cb_starts)
        pd_numerator = np.add.reduceat(weights_ci * self.pd_flag, self.cb_starts)
        score = np.divide(
            score_numerator, denominator,
            out=np.full_like(denominator, np.nan), where=denominator > 0,
        )
        pd_rate = np.divide(
            100 * pd_numerator, denominator,
            out=np.full_like(denominator, np.nan), where=denominator > 0,
        )
        return score, pd_rate, int((reference < 0).sum())


def _correlation(left, right):
    if not np.isfinite(left).all() or not np.isfinite(right).all():
        return np.nan
    if np.ptp(left) == 0 or np.ptp(right) == 0:
        return np.nan
    return np.corrcoef(left, right)[0, 1]


def bootstrap_context_comparison(
    context_with_pd, attribution_rows, repetitions=1000, min_targets=20,
    smoothing=10, seed=42, progress_every=100,
):
    """Refit the revised reference and paired outcome associations each draw.

    context_with_pd: measured primary-target rows for the full reference pool,
    with route, depth, receiver, scheme and binary passDefensed source flags.
    attribution_rows: recorded CB player-play rows, with primary target flag,
    target ID, secondary matchup ID, INT credit and penalty-nullification flag.
    INT denominators use all recorded eligible matches, even without geometry.
    Return estimates, credible bands, event counts and resampling diagnostics.
    """
    if repetitions < 2 or min_targets < 1 or smoothing <= 0:
        raise ValueError("Need repetitions >= 2, min_targets >= 1 and smoothing > 0")
    geometry_fields = [
        "gameId", "playId", "cb_id", "target_id", "receiver_route", "pff_manZone",
        "passLength", "release_separation_yards", "passResult", "passDefensed",
    ]
    rows = context_with_pd[geometry_fields].copy()
    if rows.empty or rows.isna().any().any():
        raise ValueError("Measured reference rows require complete geometry and context")
    if not np.isfinite(rows[["release_separation_yards", "passLength"]]).all().all():
        raise ValueError("Geometry and depth must be finite")
    if rows.duplicated(["gameId", "playId", "cb_id"]).any():
        raise ValueError("Duplicate CB/play geometry records")
    if not rows["passResult"].isin(["C", "I", "IN"]).all():
        raise ValueError("Reference pool must use the measured C/I/IN sample")
    if not rows["passDefensed"].isin([0, 1]).all():
        raise ValueError("Pass-defense credit must be binary and nonmissing")
    counts = rows.groupby("cb_id").size()
    cohort = counts.index[counts.ge(min_targets)]
    if len(cohort) < 3:
        raise ValueError("Need at least three original eligible CBs")
    engine = _ContextEngine(rows, smoothing)
    positions = engine.cb_ids.get_indexer(cohort)

    source = attribution_rows.loc[
        attribution_rows["cb_id"].isin(cohort)
        & attribution_rows["passResult"].isin(["C", "I", "IN"])
        & attribution_rows["playNullifiedByPenalty"].eq("N")
    ].copy()
    if source.duplicated(["gameId", "playId", "cb_id"]).any():
        raise ValueError("Duplicate original attribution records")
    if not source["hadInterception"].isin([0, 1]).all():
        raise ValueError("Interception credit must be binary and nonmissing")
    primary = source["primary_matchup_targeted"].fillna(False).astype(bool)
    secondary_id = "pff_secondaryDefensiveCoverageMatchupNflId"
    secondary = (
        source[secondary_id].notna() & source["target_id"].notna()
        & source[secondary_id].eq(source["target_id"])
    )
    definitions = []
    count_rows = []
    ci_cohort = engine.rows.loc[
        engine.rows["cb_id"].isin(cohort) & engine.rows["passResult"].isin(["C", "I"])
    ]
    count_rows.append({
        "outcome": "PD on non-INT primary targets",
        "records": len(ci_cohort), "events": int(ci_cohort["passDefensed"].sum()),
    })
    for name, mask in [("Primary INT", primary), ("Primary or secondary INT", primary | secondary)]:
        records = source.loc[mask]
        cb_codes = engine.cb_ids.get_indexer(records["cb_id"])
        game_codes = engine.game_ids.get_indexer(records["gameId"])
        if (cb_codes < 0).any() or (game_codes < 0).any():
            raise ValueError("Attribution records fall outside the reference pool's CB/game support")
        observed_counts = records.groupby("cb_id").size().reindex(cohort)
        if observed_counts.isna().any():
            raise ValueError("Every cohort CB needs a compatible rate denominator")
        definitions.append((cb_codes, game_codes, records["hadInterception"].to_numpy(dtype=float)))
        count_rows.append({
            "outcome": name, "records": len(records),
            "events": int(records["hadInterception"].sum()),
        })

    def evaluate(game_weights):
        score, pd_rate, negative = engine.summarize(game_weights)
        values = [_correlation(score[positions], pd_rate[positions])]
        for cb_codes, game_codes, ints in definitions:
            weights = game_weights[game_codes]
            denominator = np.bincount(cb_codes, weights=weights, minlength=len(engine.cb_ids))
            numerator = np.bincount(cb_codes, weights=weights * ints, minlength=len(engine.cb_ids))
            rate = np.divide(
                100 * numerator, denominator,
                out=np.full_like(denominator, np.nan), where=denominator > 0,
            )
            values.append(_correlation(score[positions], rate[positions]))
        values.extend([values[0] - values[1], values[0] - values[2]])
        return np.array(values), negative

    n_games = len(engine.game_ids)
    if n_games < 2:
        raise ValueError("Need at least two observed games")
    point, original_negative = evaluate(np.ones(n_games))
    if not np.isfinite(point).all():
        raise ValueError("Original revised-benchmark associations are not estimable")
    rng = np.random.default_rng(seed)
    draws = np.full((repetitions, len(STATISTICS)), np.nan)
    negative_draws = 0
    max_negative = 0
    for draw in range(repetitions):
        game_weights = n_games * rng.dirichlet(np.ones(n_games))
        draws[draw], negative = evaluate(game_weights)
        negative_draws += int(negative > 0)
        max_negative = max(max_negative, negative)
        if progress_every and (draw + 1) % progress_every == 0:
            print(f"Context bootstrap: {draw + 1:,}/{repetitions:,}", flush=True)
    valid = np.isfinite(draws).all(axis=1)
    if valid.any():
        lower, upper = np.quantile(draws[valid], [0.025, 0.975], axis=0)
    else:
        lower = upper = np.full(len(STATISTICS), np.nan)
    intervals = pd.DataFrame({
        "estimate": point, "credible_lower_95": lower,
        "credible_upper_95": upper, "valid_draws": int(valid.sum()),
    }, index=pd.Index(STATISTICS, name="statistic"))
    diagnostics = {
        "method": "Paired Bayesian bootstrap with positive Dirichlet game weights",
        "reference_matchups": len(rows), "reference_CBs": len(engine.cb_ids),
        "observed_games": n_games, "fixed_CB_cohort": len(cohort),
        "minimum_original_targets": min_targets, "smoothing_weight": smoothing,
        "score_uses_non_INT_primary_targets": True,
        "requested_draws": repetitions, "undefined_draws": int((~valid).sum()),
        "original_negative_reference_predictions": original_negative,
        "draws_with_negative_linear_references": negative_draws,
        "maximum_negative_references_in_one_draw": max_negative, "seed": seed,
    }
    return {
        "intervals": intervals, "diagnostics": diagnostics,
        "event_counts": pd.DataFrame(count_rows).set_index("outcome"),
    }
