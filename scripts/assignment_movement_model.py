"""Fit the single specified movement candidate; evaluate development/validation only."""

from hashlib import sha256
import json

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from prepare_assignment_movements import DESTINATION, PROJECT, KEYS
from validate_assignment_rules import evaluate_rows, performance_tables


def group_layout(rows):
    starts = np.flatnonzero(~rows[KEYS].eq(rows[KEYS].shift()).all(axis=1).to_numpy())
    sizes = np.diff(np.r_[starts, len(rows)])
    return starts, sizes


def preprocess(rows, training=None):
    """Development-only preprocessing; no player identities or outcome features."""
    numeric = [c for c in rows if c.startswith("feature_")]
    values = rows[numeric].to_numpy(dtype=float)
    fitting = training is None
    if fitting:
        if np.isnan(values).all(axis=0).any():
            raise ValueError("A specified numeric feature has no development support")
        training = {"numeric_columns": numeric, "medians": np.nanmedian(values, axis=0).tolist(),
                    "positions": sorted(rows["position_bucket"].unique().tolist()),
                    "schemes": sorted(rows["pff_manZone"].unique().tolist())}
    if numeric != training["numeric_columns"]:
        raise ValueError("Feature schema differs from training")
    missing = np.isnan(values)
    values = np.where(missing, np.array(training["medians"]), values)
    names = numeric + [f"missing_{c}" for c in numeric]
    base = np.column_stack([values, missing.astype(float)])
    if fitting:
        training["means"] = base.mean(axis=0).tolist()
        scale = base.std(axis=0)
        training["scales"] = np.where(scale > 1e-12, scale, 1).tolist()
    base = (base - np.array(training["means"])) / np.array(training["scales"])
    # A reference position is omitted because a shared within-case intercept cancels.
    reference = "WR" if "WR" in training["positions"] else training["positions"][0]
    positions = [p for p in training["positions"] if p != reference]
    base = np.column_stack([base] + [rows["position_bucket"].eq(p).to_numpy(float) for p in positions])
    names += [f"position_{p}" for p in positions]
    design = np.column_stack([base * rows["pff_manZone"].eq(s).to_numpy()[:, None]
                              for s in training["schemes"]])
    full_names = [f"{s}:{n}" for s in training["schemes"] for n in names]
    if fitting:
        starts, sizes = group_layout(rows)
        within_range = np.maximum.reduceat(design, starts) - np.minimum.reduceat(design, starts)
        training["kept_indices"] = np.flatnonzero((within_range > 1e-12).any(axis=0)).tolist()
        training["design_columns"] = [full_names[i] for i in training["kept_indices"]]
    supported = (rows["position_bucket"].isin(training["positions"])
                 & rows["pff_manZone"].isin(training["schemes"]))
    return np.ascontiguousarray(design[:, training["kept_indices"]]), training, supported


def softmax(scores, starts, sizes):
    maximum = np.maximum.reduceat(scores, starts)
    shifted = scores - np.repeat(maximum, sizes)
    exponent = np.exp(shifted)
    denominator = np.add.reduceat(exponent, starts)
    return exponent / np.repeat(denominator, sizes), maximum + np.log(denominator)


def objective(beta, design, labels, starts, sizes):
    scores = design @ beta
    probabilities, logdenom = softmax(scores, starts, sizes)
    loss = logdenom.sum() - scores[labels].sum() + 0.5 * beta @ beta
    residual = probabilities - labels
    gradient = design.T @ residual + beta
    return loss, gradient


def receiver_labels(rows, labels):
    joined = rows[KEYS + ["receiver_id"]].merge(labels[KEYS + ["assigned_receiver_id"]],
                                               on=KEYS, how="left", validate="many_to_one")
    truth = joined["receiver_id"].eq(joined["assigned_receiver_id"]).to_numpy()
    starts, _ = group_layout(rows)
    if not (np.add.reduceat(truth.astype(int), starts) == 1).all():
        raise ValueError("Each fitted/evaluated case must have exactly one primary label")
    return truth


def proposals_from_scores(rows, scores, probabilities, supported):
    starts, sizes = group_layout(rows)
    maxima = np.maximum.reduceat(scores, starts)
    tied = np.isclose(scores, np.repeat(maxima, sizes), rtol=0, atol=1e-12)
    tie_count = np.add.reduceat(tied.astype(int), starts)
    offsets = np.flatnonzero(tied)
    # Stable first receiver is saved for audit, but ties are never accepted.
    first = offsets[np.r_[True, np.diff(np.repeat(np.arange(len(starts)), sizes)[offsets]) != 0]]
    result = rows.iloc[first][KEYS + ["week", "phase", "pff_manZone", "receiver_id",
                                     "candidate_distance"]].rename(columns={
        "receiver_id": "proposed_receiver_id", "candidate_distance": "proposed_distance_at_input_end"}).copy()
    result["top_probability"] = probabilities[first]
    result["candidate_receivers"] = sizes
    result["tied_top"] = tie_count > 1
    result["context_supported"] = np.logical_and.reduceat(np.asarray(supported), starts)
    result["movement_accepts"] = ~result["tied_top"] & result["context_supported"]
    return result.reset_index(drop=True)


def nearest_proposals(rows):
    ordered = rows.sort_values(KEYS + ["candidate_distance", "receiver_id"], kind="stable")
    grouped = ordered.groupby(KEYS, sort=False)
    ordered = ordered.assign(rank=grouped.cumcount())
    first = ordered.loc[ordered["rank"].eq(0), KEYS + ["week", "phase", "pff_manZone", "receiver_id",
                                                      "candidate_distance"]].rename(columns={
        "receiver_id": "proposed_receiver_id", "candidate_distance": "proposed_distance_at_input_end"})
    second = ordered.loc[ordered["rank"].eq(1), KEYS + ["candidate_distance"]].rename(
        columns={"candidate_distance": "second_distance"})
    result = first.merge(second, on=KEYS, how="left", validate="one_to_one")
    result["nearest_accepts"] = ~np.isclose(result["proposed_distance_at_input_end"], result["second_distance"],
                                            atol=1e-9, rtol=0)
    result["screened_accepts"] = (result["nearest_accepts"]
                                  & result["proposed_distance_at_input_end"].le(5)
                                  & (result["second_distance"] - result["proposed_distance_at_input_end"]).ge(2))
    return result


def probability_diagnostics(rows, labels, probabilities, supported):
    truth = receiver_labels(rows, labels)
    starts, sizes = group_layout(rows)
    eligible = np.logical_and.reduceat(np.asarray(supported), starts)
    phases = rows.iloc[starts]["phase"].to_numpy()
    # All probabilities in this task concern primary identity, not target/INT risk.
    nll = np.add.reduceat(np.where(truth, -np.log(np.maximum(probabilities, np.finfo(float).tiny)), 0), starts)
    brier = np.add.reduceat((probabilities - truth) ** 2, starts)
    maxima = np.maximum.reduceat(probabilities, starts)
    correct = np.add.reduceat((truth & np.isclose(probabilities, np.repeat(maxima, sizes),
                                                 rtol=0, atol=1e-12)).astype(int), starts) > 0
    calibration = []
    summary = []
    bands = pd.cut(maxima, [0, .5, .7, .85, .95, 1], include_lowest=True)
    for phase in ["development", "validation"]:
        mask = (phases == phase) & eligible
        summary.append({"phase": phase, "supported_cases": int(mask.sum()),
                        "conditional_log_loss": float(nll[mask].mean()),
                        "multiclass_Brier": float(brier[mask].mean())})
        for band in bands.categories:
            keep = mask & (bands == band)
            calibration.append({"phase": phase, "probability_band": str(band), "cases": int(keep.sum()),
                                "mean_top_probability": float(maxima[keep].mean()) if keep.any() else np.nan,
                                "primary_accuracy": float(correct[keep].mean()) if keep.any() else np.nan})
    return pd.DataFrame(summary), pd.DataFrame(calibration)


def distance_error_diagnostics(evaluated, rules):
    diagnostics = []
    for phase in ["development", "validation"]:
        phase_rows = evaluated.loc[evaluated["phase"].eq(phase)]
        for rule, accepted_column in rules.items():
            for band, group in [("All", phase_rows)] + list(
                    phase_rows.groupby("recorded_separation_band", observed=True)):
                error = group.loc[group[accepted_column], "separation_error"]
                diagnostics.append({"phase": phase, "rule": rule, "recorded_separation_band": str(band),
                                    "accepted": len(error), "mean_signed_error": error.mean(),
                                    "mean_absolute_error": error.abs().mean(),
                                    "root_mean_squared_error": np.sqrt((error ** 2).mean())})
    return pd.DataFrame(diagnostics)


def main():
    rows_path = DESTINATION / "candidate_features.parquet"
    labels_path = DESTINATION / "dev_validation_labels.parquet"
    rows = pd.read_parquet(rows_path)
    # Filter before any label join, preprocessing or predictions; final test untouched.
    rows = rows.loc[rows["phase"].isin(["development", "validation"])].reset_index(drop=True)
    labels = pd.read_parquet(labels_path)
    development = rows.loc[rows["phase"].eq("development")].reset_index(drop=True)
    design, preprocessing, supported_dev = preprocess(development)
    if not supported_dev.all():
        raise ValueError("Development categories must be supported")
    truth = receiver_labels(development, labels)
    starts, sizes = group_layout(development)
    initial = np.zeros(design.shape[1])
    fit = minimize(objective, initial, args=(design, truth, starts, sizes), jac=True, method="L-BFGS-B",
                   options={"maxiter": 600, "ftol": 1e-11, "gtol": 1e-6})
    optimizer = {"success": bool(fit.success), "message": str(fit.message), "iterations": int(fit.nit),
                 "objective": float(fit.fun), "max_absolute_gradient": float(np.max(np.abs(fit.jac)))}
    print(json.dumps(optimizer, indent=2), flush=True)
    if not fit.success:
        raise RuntimeError("Specified candidate failed convergence; stop without validation scoring")
    all_design, _, supported = preprocess(rows, preprocessing)
    all_starts, all_sizes = group_layout(rows)
    scores = all_design @ fit.x
    probabilities, _ = softmax(scores, all_starts, all_sizes)
    np.testing.assert_allclose(np.add.reduceat(probabilities, all_starts), 1, atol=1e-12)
    proposals = proposals_from_scores(rows, scores, probabilities, supported)
    games = pd.read_csv(PROJECT / "data/raw/bdb2025/games.csv", usecols=["gameId", "week"])
    arguments = {"distance_column": "proposed_distance_at_input_end",
                 "true_distance_column": "recorded_distance_at_input_end"}
    evaluated = evaluate_rows(proposals, labels, require_nearest_distance=False, **arguments)
    model_metrics, model_errors = performance_tables(evaluated, games, rules={"Movement choice": "movement_accepts"})
    nearest = evaluate_rows(nearest_proposals(rows), labels, **arguments)
    baseline_metrics, baseline_errors = performance_tables(nearest, games)
    metrics = pd.concat([baseline_metrics, model_metrics], ignore_index=True)
    errors = pd.concat([baseline_errors, model_errors], ignore_index=True)
    probability_scores, calibration = probability_diagnostics(rows, labels, probabilities, supported)
    metrics.to_csv(DESTINATION / "movement_rule_metrics.csv", index=False)
    errors.to_csv(DESTINATION / "movement_error_by_distance.csv", index=False)
    probability_scores.to_csv(DESTINATION / "movement_probability_scores.csv", index=False)
    calibration.to_csv(DESTINATION / "movement_calibration.csv", index=False)
    pd.concat([distance_error_diagnostics(nearest, {
        "Nearest receiver": "nearest_accepts", "Nearest with distance/margin screen": "screened_accepts"}),
        distance_error_diagnostics(evaluated, {"Movement choice": "movement_accepts"})],
        ignore_index=True).to_csv(DESTINATION / "movement_distance_errors.csv", index=False)
    evaluated.to_parquet(DESTINATION / "movement_dev_validation_predictions.parquet", index=False)
    nearest.to_parquet(DESTINATION / "prethrow_nearest_dev_validation_predictions.parquet", index=False)
    pd.DataFrame({"feature": preprocessing["design_columns"], "coefficient": fit.x}).to_csv(
        DESTINATION / "movement_coefficients.csv", index=False)
    metadata = {"model": "Conditional logistic receiver choice", "L2_strength": 1,
                "training_weeks": [1, 4], "validation_weeks": [5, 6], "reserved_weeks": [7, 9],
                "final_test_scored": False, "development_cases": len(starts),
                "validation_cases": int(proposals["phase"].eq("validation").sum()),
                "design_columns": design.shape[1], "optimizer": optimizer,
                "preprocessing": preprocessing, "coefficients": fit.x.tolist(),
                "bootstrap_repetitions": 1000, "bootstrap_seed": 42,
                "source_hashes": {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
                                  for p in [rows_path, labels_path,
                                            PROJECT / "docs/assignment_movement_specification.md",
                                            PROJECT / "scripts/assignment_movement_model.py",
                                            PROJECT / "scripts/prepare_assignment_movements.py"]},
                "limitations": ["Conditional on usable recorded primary labels and fixed fitted model.",
                                "Four-snapshot timing equivalence with 2023 is not established.",
                                "Source primary choice is not exclusive or film-verified responsibility."]}
    (DESTINATION / "movement_model.json").write_text(json.dumps(metadata, indent=2) + "\n")
    columns = ["rule", "labeled_rows", "accepted", "primary_accuracy", "target_precision",
               "target_recall_all", "mean_separation_error"]
    print(metrics.loc[metrics["phase"].eq("validation") & metrics["scheme"].eq("All"), columns].to_string(index=False))
    print(errors.loc[errors["phase"].eq("validation") & errors["scheme"].eq("All")].to_string(index=False))


if __name__ == "__main__":
    main()
