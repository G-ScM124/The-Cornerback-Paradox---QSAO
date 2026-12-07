"""Original-plan contextual INT, completion, yardage and target-choice models.

Fixed ridge specifications, no tuning by losses or coverage associations.
Cross-fitted and early-to-later models are separate tasks. Model comparisons
always use matched observations. Full refit game-weight draws propagate fitted
coefficient uncertainty and share the saved positioning draws. Preprocessing,
folds, eligible rows and cohorts are held fixed. No model residual is causal.
"""

from dataclasses import dataclass
import json

import numpy as np
import pandas as pd

from study_config import (SEED, MODEL_DRAWS, NUMERIC_CONTEXT, CATEGORICAL_CONTEXT,
                          REALIZED_CONTEXT, TARGET_NUMERIC, TARGET_CATEGORICAL, FOLDS)
from study_models import CrossFit, ForwardFit, binary_metrics
from study_positioning import association, aggregate, divide
from study_provenance import fingerprint, verify_fingerprint
from validate_assignment_rules import PROJECT


@dataclass
class Job:
    task: str
    model: str
    outcome: str
    family: str
    fit: CrossFit
    evaluation: np.ndarray
    game_codes: np.ndarray


def make_jobs(targets, assignments, games):
    primary_ci = targets.loc[targets.primary_target & targets.passResult.isin(["C", "I"])].copy()
    measured = targets.loc[targets.release_separation_yards.notna()].copy()
    choice = assignments.loc[assignments.target_choice_eligible].copy()
    jobs = []
    definitions = [
        ("INT_all_targets", targets, "hadInterception", "binary", ["pooled", "context", "context_realized"]),
        ("INT_matched_geometry", measured, "hadInterception", "binary", ["pooled", "context", "context_separation"]),
        ("completion_non_INT_primary", primary_ci, "completion", "binary", ["pooled", "context"]),
        ("yardage_non_INT_primary", primary_ci.loc[primary_ci.yards_gained.notna()], "yards_gained", "gaussian", ["pooled", "context"]),
        ("primary_target_choice", choice, "primary_target_outcome", "binary", ["pooled", "context"]),
    ]
    for task, rows, outcome, family, variants in definitions:
        # Every point comparison is evaluated on exactly the same rows per task.
        # A geometry diagnostic is not compared with a larger all-target loss.
        for forward in [False, True]:
            if forward and task == "INT_matched_geometry":
                continue
            for variant in variants:
                if forward and variant == "context_realized":
                    continue
                is_choice = task == "primary_target_choice"
                numeric = TARGET_NUMERIC if is_choice else NUMERIC_CONTEXT
                categorical = TARGET_CATEGORICAL if is_choice else CATEGORICAL_CONTEXT
                if variant == "pooled":
                    numeric, categorical = (), ()
                elif variant == "context_separation":
                    numeric = tuple(numeric) + ("release_separation_yards",)
                elif variant == "context_realized":
                    numeric = tuple(numeric) + tuple(REALIZED_CONTEXT)
                cls = ForwardFit if forward else CrossFit
                fit = cls(rows, outcome, numeric, categorical, family)
                evaluation = fit.rows.week.ge(5).to_numpy() if forward else np.ones(len(fit.rows), bool)
                codes = games.get_indexer(fit.rows.gameId)
                if (codes < 0).any():
                    raise ValueError("Model row outside declared games")
                jobs.append(Job(("forward_" if forward else "crossfit_")+task,
                                variant, outcome, family, fit, evaluation, codes))
    return jobs


def summarize_predictions(job, predictions, weights, ids):
    mask = job.evaluation
    r = job.fit.rows.loc[mask]
    p = predictions[mask]
    w = weights[job.game_codes][mask]
    y = r[job.outcome].to_numpy(float)
    if job.family == "binary":
        metrics = binary_metrics(y, p, w)
    else:
        metrics = {"mean_squared_error": float(np.average((y-p)**2, weights=w)),
                   "mean_absolute_error": float(np.average(np.abs(y-p), weights=w)),
                   "observed": float(np.dot(w, y)), "expected": float(np.dot(w, p)), "weight": float(w.sum())}
    cb_codes = ids.get_indexer(r.cb_id)
    keep = cb_codes >= 0
    counts = np.column_stack([np.bincount(cb_codes[keep], weights=w[keep]*v[keep], minlength=len(ids))
                              for v in [np.ones(len(r)), y, p]])
    denominator, observed, expected = counts.T
    # Positive completion suppression means fewer completions than reference;
    # other residuals are observed minus expected (yards are yards/target).
    sign = -1 if job.outcome == "completion" else 1
    scale = 1 if job.family == "gaussian" else 100
    cb = pd.DataFrame({"denominator": denominator, "observed": observed, "expected": expected,
        "observed_rate": scale*divide(observed, denominator),
        "reference_rate": scale*divide(expected, denominator),
        "residual_rate": sign*scale*divide(observed-expected, denominator)}, index=ids)
    return metrics, cb


def contextual_associations(job, cb, scores, cohorts):
    records = []
    forward = job.task.startswith("forward_")
    predictor = "early_mean" if forward else "full_mean"
    active = ["original_period_68", "opportunity_50"] if forward else ["original_94"]
    for name in active:
        ids = pd.Index(cohorts[name])
        joined = cb.reindex(ids).join(scores[[predictor]])
        valid = joined[[predictor, "observed_rate", "residual_rate"]].notna().all(axis=1)
        selected = joined.loc[valid]
        for method in ["Pearson", "Spearman"]:
            raw = association(selected[predictor], selected.observed_rate, method)
            adjusted = association(selected[predictor], selected.residual_rate, method)
            # Completion residual is reference minus observed: invert raw so
            # both correlations have the same orientation for a paired change.
            aligned_raw = -raw if job.outcome == "completion" else raw
            for statistic, value in [("raw_correlation", raw), ("residual_correlation", adjusted),
                                      ("residual_minus_oriented_raw", adjusted-aligned_raw)]:
                records.append({"task": job.task, "model": job.model, "cohort": name,
                    "predictor": predictor, "method": method, "statistic": statistic,
                    "cohort_CBs": len(ids), "CBs": len(selected),
                    "excluded_without_denominator": int((~valid).sum()), "estimate": value})
    return records


def calibration_table(job, predictions, ids):
    if job.family != "binary":
        return []
    r = job.fit.rows.loc[job.evaluation]
    p = predictions[job.evaluation]
    y = r[job.outcome].to_numpy(float)
    # Fixed bins; show empty bins too. No event-based bin optimization.
    edges = np.array([0, .005, .01, .02, .05, .1, .25, .5, .75, 1.0000001])
    codes = np.digitize(p, edges)-1
    result = []
    for k in range(len(edges)-1):
        take = codes == k
        result.append({"task": job.task, "model": job.model, "lower_probability": edges[k],
            "upper_probability": min(edges[k+1], 1), "records": int(take.sum()),
            "observed_events": int(y[take].sum()), "predicted_events": float(p[take].sum()),
            "mean_prediction": float(p[take].mean()) if take.any() else np.nan,
            "observed_frequency": float(y[take].mean()) if take.any() else np.nan})
    return result


def add_bands(point, draws, keys):
    if point.duplicated(keys).any() or draws.duplicated(keys+["draw"]).any():
        raise ValueError("Duplicate summary/draw statistic keys")
    grouped = draws.groupby(keys, dropna=False)["estimate"]
    bands = grouped.agg(valid_draws="count").reset_index()
    bands["credible_lower_95"] = grouped.quantile(.025).to_numpy()
    bands["credible_upper_95"] = grouped.quantile(.975).to_numpy()
    return point.merge(bands, on=keys, validate="one_to_one")


def run(repetitions=MODEL_DRAWS, seed=SEED, progress_every=10):
    fingerprints = fingerprint("contextual")
    source = PROJECT / "data/staging/study_completion_2022"
    output = PROJECT / "data/processed/study_completion_2022"
    output.mkdir(parents=True, exist_ok=True)
    targets, assignments = [pd.read_parquet(source/f"{name}.parquet") for name in ["targets", "assignments"]]
    scores = pd.read_parquet(output / "positioning_by_cb.parquet").set_index("cb_id")
    score_draws = np.load(output / "positioning_measurement_draws.npz")
    score_ids = pd.Index(score_draws["cb_ids"], name="cb_id")
    if not score_ids.equals(scores.index) or len(score_draws["draws"]) < repetitions:
        raise ValueError("Need aligned positioning draws at least as numerous as model draws")
    metadata = json.loads((output / "positioning_metadata.json").read_text())
    verify_fingerprint(metadata)
    if metadata["seed"] != seed:
        raise ValueError("Shared positioning/model game draws require identical seeds")
    games = pd.Index(sorted(set(assignments.gameId) | set(targets.gameId)))
    period_games = [pd.Index(sorted(assignments.loc[mask, "gameId"].unique()))
                    for mask in [assignments.week.le(4), assignments.week.ge(5)]]
    jobs = make_jobs(targets, assignments, games)
    associations, metric_rows, player_rows, diagnostics, coefficients, calibration, prediction_rows = [], [], [], [], [], [], []

    def evaluate(weights, current_scores, draw=None, retain=False):
        ars, mrs, prs = [], [], []
        for job in jobs:
            predicted, ds, cs = job.fit.predict(weights[job.game_codes], retain_coefficients=retain)
            metrics, cb = summarize_predictions(job, predicted, weights, scores.index)
            ars.extend(contextual_associations(job, cb, current_scores, metadata["cohorts"]))
            for statistic, value in metrics.items():
                mrs.append({"task": job.task, "model": job.model, "statistic": statistic, "estimate": value})
            if retain:
                diagnostics.extend({"task": job.task, "model": job.model, **d} for d in ds)
                coefficients.extend({"task": job.task, "model": job.model, **c} for c in cs)
                calibration.extend(calibration_table(job, predicted, scores.index))
                r = job.fit.rows.loc[job.evaluation, ["gameId", "playId", "cb_id", "week", job.outcome]].copy()
                r["task"], r["model"], r["prediction"] = job.task, job.model, predicted[job.evaluation]
                r = r.rename(columns={job.outcome: "observed"})
                prediction_rows.append(r)
            for cb_id, values in cb.iterrows():
                for measure in ["residual_rate", "reference_rate"]:
                    prs.append({"task": job.task, "model": job.model, "cb_id": cb_id,
                                "measurement": measure, "estimate": values[measure]})
            if retain:
                cb = cb.reset_index()
                cb["task"], cb["model"] = job.task, job.model
                player_rows.append(cb)
        # Paired, matched-sample loss changes from that task's pooled model.
        frame = pd.DataFrame(mrs)
        losses = frame.loc[frame.statistic.isin(["log_loss", "brier_score", "mean_squared_error", "mean_absolute_error"])]
        pooled = losses.loc[losses.model.eq("pooled"), ["task", "statistic", "estimate"]].rename(columns={"estimate": "pooled_estimate"})
        change = losses.merge(pooled, on=["task", "statistic"], validate="many_to_one")
        for row in change.itertuples():
            mrs.append({"task": row.task, "model": row.model, "statistic": f"{row.statistic}_minus_pooled",
                        "estimate": row.estimate-row.pooled_estimate})
        if draw is not None:
            for records in [ars, mrs, prs]:
                for row in records:
                    row["draw"] = draw
        return ars, mrs, prs

    point_associations, point_metrics, point_player = evaluate(np.ones(len(games)), scores, retain=True)
    # Save point checkpoints before resampling so an interrupted run is reviewable.
    pd.DataFrame(point_associations).to_csv(output / "contextual_associations_point.csv", index=False)
    pd.DataFrame(point_metrics).to_csv(output / "model_metrics_point.csv", index=False)
    pd.concat(prediction_rows, ignore_index=True).to_parquet(output / "model_predictions.parquet", index=False)
    pd.concat(player_rows, ignore_index=True).to_parquet(output / "contextual_by_cb.parquet", index=False)
    pd.DataFrame(diagnostics).to_json(output / "model_fit_diagnostics.json", orient="records", indent=2)
    pd.DataFrame(coefficients).to_csv(output / "model_coefficients.csv", index=False)
    pd.DataFrame(calibration).to_csv(output / "model_calibration.csv", index=False)
    rng = np.random.default_rng(seed)
    draw_associations, draw_metrics, draw_players = [], [], []
    measures = list(score_draws["measurements"])
    # A fresh execution overwrites this dedicated completion run only.
    for i in range(repetitions):
        weights = np.ones(len(games))
        for group in period_games:
            weights[games.get_indexer(group)] = rng.dirichlet(np.ones(len(group)))*len(group)
        current_scores = pd.DataFrame(score_draws["draws"][i], index=score_ids, columns=measures)
        ar, mr, pr = evaluate(weights, current_scores, draw=i)
        draw_associations.extend(ar)
        draw_metrics.extend(mr)
        draw_players.extend(pr)
        if progress_every and (i+1) % progress_every == 0:
            print(f"Contextual model refits {i+1}/{repetitions}", flush=True)
    for name, point, draws, keys in [
        ("contextual_associations", point_associations, draw_associations,
         ["task", "model", "cohort", "predictor", "method", "statistic"]),
        ("model_metrics", point_metrics, draw_metrics, ["task", "model", "statistic"]),
        ("contextual_measurement_intervals", point_player, draw_players, ["task", "model", "cb_id", "measurement"]),
    ]:
        sampled = pd.DataFrame(draws)
        summary = add_bands(pd.DataFrame(point), sampled, keys)
        summary["undefined_draws"] = repetitions-summary.valid_draws
        summary.to_csv(output/f"{name}.csv", index=False)
        sampled.to_parquet(output/f"{name}_draws.parquet", index=False)
    info = {"analysis_fingerprints": fingerprints, "model_draws": repetitions, "seed": seed, "refit_coefficients_every_draw": True,
        "preprocessing_held_fixed_within_training_fold": True,
        "folds": FOLDS, "crossfit_excludes_both_focal_CB_fold_and_game_fold": True,
        "forward_training_weeks": [1, 4], "forward_evaluation_weeks": [5, 9],
        "forward_excludes_focal_CB_fold": True, "score_draws_shared_with_positioning": True,
        "jobs": [{"task": j.task, "model": j.model, "outcome": j.outcome,
                  "family": j.family, "training_pool_records": len(j.fit.rows),
                  "evaluation_records": int(j.evaluation.sum())} for j in jobs],
        "limitations": ["Exploratory fixed ridge references, not causal responsibility models.",
            "No model is promoted as validated by an adjusted correlation; assess its matched held-out losses/calibration.",
            "Geometry diagnostics use a restricted primary-target sample; do not compare losses across different tasks.",
            "Realized pressure and timing may mediate coverage; this is a separate diagnostic specification.",
            "Shared recorded assignments remain dependent and game-weighted; fold training excludes all same-game records.",
            "Positive game weights refit coefficients, not fold preprocessing, cohort definitions or source labels.",
            "Conditional bands omit unknown assignment errors and dependence across games.",
            "Yardage is PBP yards gained on non-INT primary targets, not complete season yards allowed.",
            "Completion suppression is reference minus observed percentage; not directly charted CB-created incompletions.",
            "Target-choice residuals concern recorded assignments; not complete snap-level deterrence."]}
    (output/"contextual_metadata.json").write_text(json.dumps(info, indent=2)+"\n")
    return pd.read_csv(output/"model_metrics.csv")


if __name__ == "__main__":
    print(run().to_string(index=False))
