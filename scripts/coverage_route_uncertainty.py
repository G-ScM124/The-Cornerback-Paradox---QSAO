"""Paired game-weight uncertainty for the broader 2022 route benchmark.

Each positive Dirichlet game draw refits the full-window reference and both
separate-period references. Targeted-only and broader scores share a reference
within each window and use fixed CB cohorts. All statistics here are Pearson
correlations, not latent-reliability or causal-effect estimates.
"""

import numpy as np
import pandas as pd

from coverage_context_uncertainty import _ContextEngine


STATISTICS = [
    "INT correlation: targeted-only score",
    "INT correlation: broader-assignment score",
    "Broader minus targeted INT correlation",
    "Period correlation: targeted-only score",
    "Period correlation: broader-assignment score",
    "Broader minus targeted period correlation",
]


class _RouteEngine:
    """Reuse weighted projection arithmetic with explicit own-receiver mappings.

    Aliases exist only in an internal copy and never replace source fields on disk.
    The old engine's generic depth slot receives assigned_receiver_depth_at_release,
    NEVER the actual throw's passLength. Direct weighted route fits verify this adapter.
    """
    def __init__(self, rows, smoothing):
        adapted = rows.copy()
        adapted["target_id"] = adapted["assigned_receiver_id"]
        adapted["receiver_route"] = adapted["assigned_receiver_route"]
        adapted["passLength"] = adapted["assigned_receiver_depth_at_release"]
        # The reused engine stores this unused outcome vector. It is not a predictor
        # and is not required to calculate either route score or these INT statistics.
        adapted["passDefensed"] = 0
        self.engine = _ContextEngine(adapted, smoothing)
        self.rows = self.engine.rows
        self.cb_ids = self.engine.cb_ids
        self.game_ids = self.engine.game_ids
        self.targeted = self.rows["assignment_targeted"].eq(True).fillna(False).to_numpy(dtype=bool)

    def scores(self, game_weights):
        weights, reference, residual = self.engine.row_statistics(game_weights)
        results = []
        for mask in [self.targeted, np.ones(len(self.rows), dtype=bool)]:
            selected_weights = weights * mask
            denominator = np.add.reduceat(selected_weights, self.engine.cb_starts)
            numerator = np.add.reduceat(selected_weights * residual, self.engine.cb_starts)
            results.append(np.divide(numerator, denominator,
                                     out=np.full_like(denominator, np.nan), where=denominator > 0))
        return results, int((reference < 0).sum())


def _corr(left, right):
    if not np.isfinite(left).all() or not np.isfinite(right).all():
        return np.nan
    if np.ptp(left) == 0 or np.ptp(right) == 0:
        return np.nan
    return np.corrcoef(left, right)[0, 1]


def bootstrap_route_comparison(
    model_routes, attribution_rows, original_cohort_ids,
    repetitions=1000, smoothing=10, minimum_period_targets=10, seed=42, progress_every=100,
):
    """Refit the revised reference and paired consistency/INT comparisons each draw.

    original_cohort_ids fixes the pilot INT-comparison cohort, not a new ranking.
    The period cohort is selected from its members using measurement counts before
    any score comparison: at least minimum_period_targets targeted measurements in
    each period. Outcome rates use primary-or-secondary attributed target records.
    Phase weights are normalized to each period's game count so the receiver pooling
    strength retains a comparable scale. All comparisons use the same underlying
    game draw; results conditional on observed support are not population guarantees.
    """
    if repetitions < 2 or minimum_period_targets < 1 or smoothing <= 0:
        raise ValueError("Need repetitions >= 2, positive minimum counts and smoothing")
    needed = ["gameId", "playId", "week", "cb_id", "assigned_receiver_id",
              "assigned_receiver_route", "pff_manZone", "passResult",
              "assigned_receiver_depth_at_release", "release_separation_yards"]
    if model_routes.empty or model_routes[needed].isna().any().any():
        raise ValueError("Reference inputs must have complete route context")
    if "assignment_targeted" not in model_routes:
        raise ValueError("Need nullable targeted-assignment labels for the paired score comparison")
    if not model_routes["assignment_targeted"].dropna().isin([True, False]).all():
        raise ValueError("Targeted labels must be Boolean or missing, not inferred strings")
    if "candidate_usable" in model_routes and not model_routes["candidate_usable"].all():
        raise ValueError("Reference rows must pass the source measurement checks")
    rows = model_routes.copy()
    if not rows["passResult"].isin(["C", "I"]).all():
        raise ValueError("Reference must contain only non-INT C/I assignments")
    if not rows["week"].between(1, 9).all():
        raise ValueError("This paired design is fixed to 2022 weeks 1–9")
    if "season" in rows and not rows["season"].eq(2022).all():
        raise ValueError("Do not silently mix seasons in the 2022 design")
    if rows.duplicated(["gameId", "playId", "cb_id"]).any():
        raise ValueError("Duplicate reference CB-play records")
    if not np.isfinite(rows[["assigned_receiver_depth_at_release", "release_separation_yards"]]).all().all():
        raise ValueError("Reference geometry must be finite")
    if rows["release_separation_yards"].lt(0).any():
        raise ValueError("Measured physical distances must be nonnegative")
    full = _RouteEngine(rows, smoothing)
    early = _RouteEngine(rows.loc[rows["week"].le(4)], smoothing)
    late = _RouteEngine(rows.loc[rows["week"].ge(5)], smoothing)
    cohort = pd.Index(original_cohort_ids)
    if not cohort.is_unique or len(cohort) < 3:
        raise ValueError("Need a fixed cohort with at least three unique CBs")
    full_take = full.cb_ids.get_indexer(cohort)
    if (full_take < 0).any():
        raise ValueError("A comparison CB has no broader reference measurements")
    counts = pd.concat({
        label: part.loc[part["assignment_targeted"].eq(True)]
                   .groupby("cb_id").size()
        for label, part in [("early", early.rows), ("late", late.rows)]
    }, axis=1).reindex(cohort).fillna(0)
    period_cohort = counts.index[counts.ge(minimum_period_targets).all(axis=1)]
    if len(period_cohort) < 3:
        raise ValueError("Too few CBs meet the predefined period measurement requirement")
    early_take, late_take = early.cb_ids.get_indexer(period_cohort), late.cb_ids.get_indexer(period_cohort)
    early_game_take = full.game_ids.get_indexer(early.game_ids)
    late_game_take = full.game_ids.get_indexer(late.game_ids)
    if (early_game_take < 0).any() or (late_game_take < 0).any():
        raise ValueError("Period games must belong to the full reference universe")
    if set(early.game_ids).intersection(late.game_ids):
        raise ValueError("A game cannot belong to both periods")

    attribution = attribution_rows.loc[attribution_rows["cb_id"].isin(cohort)].copy()
    if attribution.duplicated(["gameId", "playId", "cb_id"]).any():
        raise ValueError("Duplicate attribution CB-play records")
    if not attribution["passResult"].isin(["C", "I", "IN"]).all():
        raise ValueError("Attribution includes ineligible outcomes")
    if not attribution["playNullifiedByPenalty"].eq("N").all():
        raise ValueError("Attribution includes nullified or unknown-status plays")
    if not attribution["hadInterception"].isin([0, 1]).all():
        raise ValueError("Need binary actual CB interception credit")
    primary = attribution["primary_matchup_targeted"].eq(True).fillna(False)
    secondary_id = "pff_secondaryDefensiveCoverageMatchupNflId"
    secondary = (attribution[secondary_id].notna() & attribution["target_id"].notna()
                 & attribution[secondary_id].eq(attribution["target_id"]))
    outcome = attribution.loc[primary | secondary]
    outcome_cb = cohort.get_indexer(outcome["cb_id"])
    outcome_game = full.game_ids.get_indexer(outcome["gameId"])
    if (outcome_game < 0).any():
        raise ValueError("An outcome game has no reference measurements")
    event = outcome["hadInterception"].to_numpy(dtype=float)
    n_games = len(full.game_ids)

    def summarize(game_weights):
        score_full, negative_full = full.scores(game_weights)
        early_weights = game_weights[early_game_take].copy()
        early_weights *= len(early.game_ids) / early_weights.sum()
        late_weights = game_weights[late_game_take].copy()
        late_weights *= len(late.game_ids) / late_weights.sum()
        score_early, negative_early = early.scores(early_weights)
        score_late, negative_late = late.scores(late_weights)
        outcome_weights = game_weights[outcome_game]
        denominator = np.bincount(outcome_cb, weights=outcome_weights, minlength=len(cohort))
        numerator = np.bincount(outcome_cb, weights=outcome_weights * event, minlength=len(cohort))
        rates = np.divide(100 * numerator, denominator,
                          out=np.full_like(denominator, np.nan), where=denominator > 0)
        int_targeted = _corr(score_full[0][full_take], rates)
        int_broader = _corr(score_full[1][full_take], rates)
        period_targeted = _corr(score_early[0][early_take], score_late[0][late_take])
        period_broader = _corr(score_early[1][early_take], score_late[1][late_take])
        statistics = np.array([int_targeted, int_broader, int_broader - int_targeted,
                               period_targeted, period_broader, period_broader - period_targeted])
        return statistics, np.array([negative_full, negative_early, negative_late])

    point, original_negative = summarize(np.ones(n_games))
    if not np.isfinite(point).all():
        raise ValueError("Point statistics are undefined; review cohort/support before resampling")
    rng = np.random.default_rng(seed)
    draws = np.empty((repetitions, len(STATISTICS)))
    negative_draws = np.zeros(3, dtype=int)
    maximum_negative = np.zeros(3, dtype=int)
    for i in range(repetitions):
        weights = rng.dirichlet(np.ones(n_games)) * n_games
        draws[i], negative = summarize(weights)
        negative_draws += negative > 0
        maximum_negative = np.maximum(maximum_negative, negative)
        if progress_every and (i + 1) % progress_every == 0:
            print(f"Route comparison bootstrap: {i + 1:,}/{repetitions:,}", flush=True)
    valid = np.isfinite(draws).all(axis=1)
    if not valid.any():
        raise ValueError("No valid bootstrap draws")
    lower, upper = np.quantile(draws[valid], [0.025, 0.975], axis=0)
    intervals = pd.DataFrame({"estimate": point, "credible_lower_95": lower,
                              "credible_upper_95": upper, "valid_draws": int(valid.sum())},
                             index=pd.Index(STATISTICS, name="statistic"))
    diagnostics = {
        "method": "Paired Bayesian game bootstrap with positive Dirichlet weights",
        "reference_assignments": len(rows), "reference_CBs": len(full.cb_ids),
        "observed_games": n_games, "fixed_INT_cohort": len(cohort),
        "fixed_period_cohort": len(period_cohort),
        "minimum_targeted_measurements_each_period": minimum_period_targets,
        "early_reference_assignments": len(early.rows), "late_reference_assignments": len(late.rows),
        "early_games": len(early.game_ids), "late_games": len(late.game_ids),
        "smoothing_weight": smoothing, "requested_draws": repetitions,
        "undefined_draws": int((~valid).sum()), "seed": seed,
        "period_weights_normalized_to_period_game_count": True,
        "INT_definition": "Actual CB credit on primary-or-secondary recorded target assignments",
        "outcome_records": len(outcome), "outcome_CB_interceptions": int(event.sum()),
        "negative_reference_counts_full_early_late": original_negative.tolist(),
        "draws_with_negative_references_full_early_late": negative_draws.tolist(),
        "maximum_negative_references_full_early_late": maximum_negative.tolist(),
        "limitations": ["Conditional on observed game support, fixed cohorts and model choices.",
                        "No unobserved INT outcomes are generated for zero-INT CBs.",
                        "Period consistency is not latent reliability or causal coverage ability.",
                        "Negative linear reference predictions are retained and reported."],
    }
    return {"intervals": intervals, "diagnostics": diagnostics,
            "draws": pd.DataFrame(draws, columns=STATISTICS)}
