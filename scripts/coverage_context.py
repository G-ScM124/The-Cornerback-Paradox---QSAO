"""Conditional release-separation reference, fitted separately without each CB.

Stage 1: ordinary least squares of separation in yards on categorical route,
Man/Zone/Other and pass-depth band (additive effects, no interactions).
Stage 2: pool OTHER CBs' residuals by intended receiver and scheme. Shrink that
residual mean toward zero using sum(residual)/(n + smoothing), then add it to
the stage-1 prediction. Neither stage uses INTs, completion labels or PD flags.

The reference is conditional on the selected, charted primary-target sample and
the offense's realized target context. It is not a causal estimate of CB ability
or a pre-throw interception-risk model. Time to throw is deliberately omitted:
coverage can itself affect how long the QB holds the ball. Additive effects,
pooled receiver corrections and release geometry remain modeling assumptions.

Rows with a categorical level unseen among the other CBs are flagged and given
no score; no reference-category effect is silently substituted for them. Negative
linear reference predictions, if any, are reported rather than clipped away.
"""

import numpy as np
import pandas as pd


PREDICTORS = ["receiver_route", "pff_manZone", "depth_band"]


def leave_cb_out_benchmark(context_rows, smoothing=10):
    """Return scored rows and diagnostics, preserving the supplied observations.

    For each focal CB, ALL their records are withheld from BOTH fitting stages.
    Receiver corrections fall back to zero when there is no other-CB receiver/
    scheme evidence; the contextual prediction remains available if supported.
    A near-zero group-average residual is a specification check, not validation
    of defensive skill. Do not reuse bootstrap intervals for older benchmarks.
    """
    if smoothing <= 0:
        raise ValueError("smoothing must be positive")
    required = [
        "gameId", "playId", "cb_id", "target_id", "receiver_route",
        "pff_manZone", "passLength", "release_separation_yards",
    ]
    missing = set(required).difference(context_rows.columns)
    if missing:
        raise ValueError(f"Missing fields: {sorted(missing)}")
    rows = context_rows.copy().reset_index(drop=True)
    if rows.empty or rows[required].isna().any().any():
        raise ValueError("Reference inputs must be present; retain missing-input rows separately")
    if not np.isfinite(rows[["passLength", "release_separation_yards"]]).all().all():
        raise ValueError("Depth and separation must be finite")
    if rows.duplicated(["gameId", "playId", "cb_id"]).any():
        raise ValueError("Need one original record per CB and play")
    if rows["cb_id"].nunique() < 3:
        raise ValueError("Need observations from at least three CBs")

    rows["depth_band"] = pd.cut(
        rows["passLength"], [-np.inf, 0, 10, 20, np.inf],
        labels=["Behind LOS", "0–<10", "10–<20", "20+"], right=False,
    )
    design = pd.get_dummies(rows[PREDICTORS], drop_first=True, dtype=float)
    design.insert(0, "Intercept", 1.0)
    x = design.to_numpy()
    distance = rows["release_separation_yards"].to_numpy(dtype=float)
    output = [
        "context_reference_separation", "receiver_reference_adjustment",
        "receiver_reference_n", "receiver_reference_weight",
        "context_receiver_reference_separation",
    ]
    for column in output:
        rows[column] = np.nan
    rows["context_reference_supported"] = False

    for cb_id in rows["cb_id"].unique():
        test = rows["cb_id"].eq(cb_id).to_numpy()
        train = ~test
        coefficients = np.linalg.lstsq(x[train], distance[train], rcond=None)[0]
        context_prediction = x[test] @ coefficients
        training = rows.loc[train, ["target_id", "pff_manZone"]].copy()
        training["residual"] = distance[train] - x[train] @ coefficients
        references = training.groupby(
            ["target_id", "pff_manZone"], observed=True
        ).agg(n=("residual", "size"), residual_sum=("residual", "sum")).reset_index()
        test_reference = rows.loc[test, ["target_id", "pff_manZone"]].merge(
            references, on=["target_id", "pff_manZone"], how="left",
            validate="many_to_one", sort=False,
        )
        n = test_reference["n"].fillna(0).to_numpy(dtype=float)
        correction = test_reference["residual_sum"].fillna(0).to_numpy() / (n + smoothing)
        supported = np.ones(int(test.sum()), dtype=bool)
        for predictor in PREDICTORS:
            supported &= rows.loc[test, predictor].isin(
                rows.loc[train, predictor].unique()
            ).to_numpy()
        rows.loc[test, "context_reference_supported"] = supported
        rows.loc[test, "context_reference_separation"] = np.where(
            supported, context_prediction, np.nan
        )
        rows.loc[test, "receiver_reference_adjustment"] = np.where(
            supported, correction, np.nan
        )
        rows.loc[test, "receiver_reference_n"] = n
        rows.loc[test, "receiver_reference_weight"] = n / (n + smoothing)
        rows.loc[test, "context_receiver_reference_separation"] = np.where(
            supported, context_prediction + correction, np.nan
        )

    rows["context_receiver_adjusted_separation"] = (
        rows["release_separation_yards"]
        - rows["context_receiver_reference_separation"]
    )
    diagnostics = {
        "matchup_records": len(rows),
        "CBs_used_to_build_reference": rows["cb_id"].nunique(),
        "design_columns_including_intercept": len(design.columns),
        "unsupported_context_rows": int((~rows["context_reference_supported"]).sum()),
        "rows_without_other_CB_receiver_scheme_evidence": int(rows["receiver_reference_n"].eq(0).sum()),
        "negative_reference_predictions": int(rows["context_receiver_reference_separation"].lt(0).sum()),
        "smoothing_weight": smoothing,
    }
    return {"rows": rows, "diagnostics": diagnostics}
