"""Retrospective passer-context reference for CB-credited interceptions.

The input pool is recorded primary-or-secondary CB target assignments, with
non-nullified C/I/IN outcomes. A row is a CB-target record, not necessarily a
unique offensive pass attempt. The outcome is that CB's interception credit,
not every defensive interception or official QB interceptions per attempt.

For each row, exclude EVERY record from its CB and EVERY record from its game.
Among the remaining records, estimate a smoothed rate for its passer:
    p = (other_passer_INTs + strength * other_global_rate)
        / (other_passer_targets + strength).
Both components use the same CB/game exclusions. This avoids using the focal
CB's outcomes or any same-game outcome to set that row's reference. Training
can include later games within the observed window: this is retrospective,
not a prospective forecast. The reference does not isolate QB fault; matchup
mix and other defenders' performance can still influence it.
"""

import numpy as np


def _outside_cb_game(work, value, by):
    """Inclusion-exclusion: total - CB - game + CB/game intersection."""
    total = (
        work.groupby(by, observed=True, dropna=False)[value].transform("sum")
        if by else work[value].sum()
    )
    cb = work.groupby(by + ["cb_id"], observed=True, dropna=False)[value].transform("sum")
    game = work.groupby(by + ["gameId"], observed=True, dropna=False)[value].transform("sum")
    both = work.groupby(
        by + ["cb_id", "gameId"], observed=True, dropna=False
    )[value].transform("sum")
    outside = total - cb - game + both
    if outside.lt(-1e-8).any():
        raise ValueError("Exclusion totals cannot be negative")
    return outside.clip(lower=0)


def add_passer_reference(risk_pool, prior_strength=50, row_weights=None):
    """Return source rows with leave-CB-and-game-out reference probabilities.

    prior_strength is an exploratory pooling weight measured in target records,
    not an estimated optimal prior. Predeclare sensitivity checks and do not tune
    it to produce a desired INT/coverage correlation. Optional positive record
    weights support joint game-weight resampling; all records from the same game
    must receive the same weight when applying that procedure.

    Unsupported pooled references remain missing. Summing probabilities gives an
    expected CB-credited INT count under this reference, not causal INT creation.
    """
    if not np.isfinite(prior_strength) or prior_strength <= 0:
        raise ValueError("prior_strength must be positive and finite")
    required = ["gameId", "playId", "cb_id", "passer_gsis_id", "hadInterception"]
    if risk_pool.empty or risk_pool[required].isna().any().any():
        raise ValueError("Reference records require complete keys, passer ID and INT credit")
    if risk_pool.duplicated(["gameId", "playId", "cb_id"]).any():
        raise ValueError("Need one original target record per CB and play")
    if not risk_pool["hadInterception"].isin([0, 1]).all():
        raise ValueError("hadInterception must be binary CB credit")
    if not risk_pool["passResult"].isin(["C", "I", "IN"]).all():
        raise ValueError("Use only C/I/IN target records")
    if not risk_pool["playNullifiedByPenalty"].eq("N").all():
        raise ValueError("Exclude nullified or unknown-status outcomes from this pool")
    weights = (
        np.ones(len(risk_pool)) if row_weights is None
        else np.asarray(row_weights, dtype=float)
    )
    if weights.shape != (len(risk_pool),):
        raise ValueError("Weights must align positionally with source records")
    if not np.isfinite(weights).all() or not (weights > 0).all():
        raise ValueError("Weights must be positive and finite")
    work = risk_pool[required].copy()
    work["_weight"] = weights
    work["_int_weight"] = weights * work["hadInterception"]
    result = risk_pool.copy()
    result["other_passer_records"] = _outside_cb_game(work, "_weight", ["passer_gsis_id"])
    result["other_passer_cb_interceptions"] = _outside_cb_game(
        work, "_int_weight", ["passer_gsis_id"]
    )
    result["other_reference_records"] = _outside_cb_game(work, "_weight", [])
    result["other_reference_cb_interceptions"] = _outside_cb_game(work, "_int_weight", [])
    result["reference_global_rate"] = (
        result["other_reference_cb_interceptions"]
        / result["other_reference_records"].where(result["other_reference_records"].gt(0))
    )
    result["passer_reference_probability"] = (
        result["other_passer_cb_interceptions"]
        + prior_strength * result["reference_global_rate"]
    ) / (result["other_passer_records"] + prior_strength)
    result["passer_reference_weight"] = (
        result["other_passer_records"] / (result["other_passer_records"] + prior_strength)
    )
    result["passer_reference_available"] = result["passer_reference_probability"].notna()
    available = result.loc[result["passer_reference_available"], "passer_reference_probability"]
    if not available.between(0, 1).all():
        raise ValueError("Reference probabilities must lie between zero and one")
    return result
