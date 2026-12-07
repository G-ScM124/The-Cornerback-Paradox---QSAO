"""Leave-CB-out release-separation reference for broader recorded assignments.

Unlike the targeted-pass pilot, depth is the ASSIGNED receiver's position relative
to the snap ball, not passLength for a throw potentially aimed at somebody else.
The input is measured, route-identified C/I assignments, including untargeted and
unknown-target-status assignments. Target status and outcome flags are not model
predictors. This remains a conditional positioning proxy, not causal CB ability.
"""

import numpy as np
import pandas as pd


PREDICTORS = ["assigned_receiver_route", "pff_manZone", "assigned_receiver_depth_band"]


def leave_cb_out_route_benchmark(route_rows, smoothing=10, row_weights=None):
    """Fit context and receiver correction excluding every focal-CB observation.

    Stage 1: additive route/scheme/own-depth-band OLS in yards.
    Stage 2: other-CB assigned-receiver-by-scheme residual_sum / (n + smoothing).
    Missing contextual support is flagged, not assigned an invented effect.
    Negative linear reference predictions are reported and not clipped.
    Optional positive row_weights align positionally and support game resampling;
    all observations in a game must receive the same weight in that procedure.
    """
    if not np.isfinite(smoothing) or smoothing <= 0:
        raise ValueError("smoothing must be positive and finite")
    required = ["gameId", "playId", "cb_id", "assigned_receiver_id",
                "assigned_receiver_route", "pff_manZone", "passResult",
                "assigned_receiver_depth_at_release", "release_separation_yards"]
    missing = set(required).difference(route_rows.columns)
    if missing:
        raise ValueError(f"Missing broader-route fields: {sorted(missing)}")
    rows = route_rows.copy().reset_index(drop=True)
    if rows.empty or rows[required].isna().any().any():
        raise ValueError("Required context must be present; retain missing-context rows separately")
    if not rows["passResult"].isin(["C", "I"]).all():
        raise ValueError("Use non-interception C/I assignments for this reference")
    if "candidate_usable" in rows and not rows["candidate_usable"].all():
        raise ValueError("Inspect candidate quality flags before fitting")
    numeric = rows[["assigned_receiver_depth_at_release", "release_separation_yards"]]
    if not np.isfinite(numeric).all().all() or rows["release_separation_yards"].lt(0).any():
        raise ValueError("Need finite own-receiver depth and nonnegative measured separation")
    if rows.duplicated(["gameId", "playId", "cb_id"]).any():
        raise ValueError("Need one original record per CB and play")
    if rows["cb_id"].nunique() < 3:
        raise ValueError("Need observations from at least three CBs")
    weights = np.ones(len(rows)) if row_weights is None else np.asarray(row_weights, dtype=float)
    if weights.shape != (len(rows),) or not np.isfinite(weights).all() or not (weights > 0).all():
        raise ValueError("Row weights must align positionally and be positive and finite")
    rows["assigned_receiver_depth_band"] = pd.cut(
        rows["assigned_receiver_depth_at_release"], [-np.inf, 0, 10, 20, np.inf],
        labels=["Behind snap position", "0–<10", "10–<20", "20+"], right=False,
    )
    design = pd.get_dummies(rows[PREDICTORS], drop_first=True, dtype=float)
    design.insert(0, "Intercept", 1.0)
    x = design.to_numpy()
    distance = rows["release_separation_yards"].to_numpy(dtype=float)
    for column in ["route_context_reference", "route_receiver_correction",
                   "route_reference_n", "route_reference_weight", "route_expected_separation"]:
        rows[column] = np.nan
    rows["route_reference_supported"] = False
    for cb_id in rows["cb_id"].unique():
        test = rows["cb_id"].eq(cb_id).to_numpy()
        train = ~test
        root_weights = np.sqrt(weights[train])
        coefficients = np.linalg.lstsq(
            x[train] * root_weights[:, None], distance[train] * root_weights, rcond=None
        )[0]
        contextual = x[test] @ coefficients
        training = rows.loc[train, ["assigned_receiver_id", "pff_manZone"]].copy()
        training["weight"] = weights[train]
        training["weighted_residual"] = weights[train] * (distance[train] - x[train] @ coefficients)
        reference = training.groupby(
            ["assigned_receiver_id", "pff_manZone"], observed=True
        ).agg(n=("weight", "sum"), residual_sum=("weighted_residual", "sum")).reset_index()
        matching = rows.loc[test, ["assigned_receiver_id", "pff_manZone"]].merge(
            reference, on=["assigned_receiver_id", "pff_manZone"], how="left",
            sort=False, validate="many_to_one",
        )
        n = matching["n"].fillna(0).to_numpy(dtype=float)
        correction = matching["residual_sum"].fillna(0).to_numpy() / (n + smoothing)
        supported = np.ones(int(test.sum()), dtype=bool)
        for predictor in PREDICTORS:
            supported &= rows.loc[test, predictor].isin(rows.loc[train, predictor].unique()).to_numpy()
        rows.loc[test, "route_context_reference"] = np.where(supported, contextual, np.nan)
        rows.loc[test, "route_receiver_correction"] = np.where(supported, correction, np.nan)
        rows.loc[test, "route_reference_n"] = n
        rows.loc[test, "route_reference_weight"] = n / (n + smoothing)
        rows.loc[test, "route_expected_separation"] = np.where(supported, contextual + correction, np.nan)
        rows.loc[test, "route_reference_supported"] = supported
    rows["route_adjusted_separation"] = rows["release_separation_yards"] - rows["route_expected_separation"]
    diagnostics = {
        "non_INT_reference_assignments": len(rows),
        "reference_CBs": int(rows["cb_id"].nunique()),
        "reference_games": int(rows["gameId"].nunique()),
        "design_columns_including_intercept": len(design.columns),
        "unsupported_context_rows": int((~rows["route_reference_supported"]).sum()),
        "rows_without_other_CB_receiver_scheme_evidence": int(rows["route_reference_n"].eq(0).sum()),
        "negative_reference_predictions": int(rows["route_expected_separation"].lt(0).sum()),
        "smoothing_weight": smoothing,
        "depth_predictor": "assigned_receiver_depth_at_release",
        "target_status_used_as_predictor": False,
        "INT_or_PD_credit_used_as_predictor": False,
    }
    return {"rows": rows, "diagnostics": diagnostics}
