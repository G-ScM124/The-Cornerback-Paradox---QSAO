"""Fixed extended positioning references required by the original context plan.

These are sensitivities, never replacements selected by their INT association.
Each full/early/late non-INT reference is independently cross-fitted excluding
the focal CB group AND game group. Own assigned-receiver route/depth/identity,
alignment, motion, QB and situation enter the main contextual specification.
Realized pressure/timing are a separately labeled mediator-sensitive diagnostic.
All models and score/outcome associations are refitted with shared game weights.
"""

import json

import numpy as np
import pandas as pd

from study_config import (MODEL_DRAWS, SEED, TARGET_NUMERIC, TARGET_CATEGORICAL,
                          REALIZED_CONTEXT, POSITIONING_VARIANTS, TAIL_RESIDUAL_YARDS)
from study_contextual import add_bands
from study_models import CrossFit
from study_positioning import association, aggregate, divide
from study_provenance import fingerprint, verify_fingerprint
from validate_assignment_rules import PROJECT


class CoverageSensitivity:
    def __init__(self, assignments, games, ids):
        mask = assignments.candidate_usable & assignments.passResult.isin(["C", "I"])
        rows = assignments.loc[mask].copy()
        # Exactly the original 18,215 eligible own-route/depth measurements.
        rows = rows.loc[rows.assigned_receiver_depth_at_release.notna()]
        if len(rows) != 18215:
            raise ValueError("Extended positioning scope differs from original non-INT reference")
        self.games, self.ids, self.models = games, ids, {}
        self.coefficients = []
        for window, subset in [("full", rows), ("early", rows.loc[rows.week.le(4)]), ("late", rows.loc[rows.week.ge(5)])]:
            for variant in POSITIONING_VARIANTS:
                numeric, categorical = TARGET_NUMERIC, TARGET_CATEGORICAL
                if variant == "pooled":
                    numeric, categorical = (), ()
                elif variant == "context_realized":
                    numeric = tuple(numeric)+tuple(REALIZED_CONTEXT)
                model = CrossFit(subset, "release_separation_yards", numeric, categorical, "gaussian")
                self.models[(window, variant)] = model

    def evaluate(self, weights, retain=False):
        results, metrics, predictions, diagnostics = {}, [], [], []
        for (window, variant), model in self.models.items():
            codes = self.games.get_indexer(model.rows.gameId)
            predictions_for_rows, fit, coefficients = model.predict(weights[codes], retain_coefficients=retain)
            residual = model.y-predictions_for_rows
            totals = aggregate(model.rows, self.ids, self.games,
                np.column_stack([np.ones(len(model.rows)), residual, residual > TAIL_RESIDUAL_YARDS]), weights)
            results[(window, variant)] = pd.DataFrame({
                "assignments": totals[:, 0], "mean": divide(totals[:, 1], totals[:, 0]),
                "tail_pct": 100*divide(totals[:, 2], totals[:, 0])}, index=self.ids)
            error = {"mean_squared_error": np.average(residual**2, weights=weights[codes]),
                     "mean_absolute_error": np.average(np.abs(residual), weights=weights[codes]),
                     "negative_reference_predictions": float((predictions_for_rows < 0).sum())}
            metrics.extend({"window": window, "model": variant, "statistic": k, "estimate": float(v)} for k, v in error.items())
            if retain:
                r = model.rows[["gameId", "playId", "cb_id", "week", "release_separation_yards"]].copy()
                r["window"], r["model"] = window, variant
                r["expected_separation"], r["residual"] = predictions_for_rows, residual
                predictions.append(r)
                diagnostics.extend({"window": window, "model": variant, **d} for d in fit)
                self.coefficients.extend({"window": window, "model": variant, **c} for c in coefficients)
        frame = pd.DataFrame(metrics)
        for window in frame.window.unique():
            for statistic in ["mean_squared_error", "mean_absolute_error"]:
                baseline = frame.loc[frame.window.eq(window) & frame.model.eq("pooled") & frame.statistic.eq(statistic), "estimate"].iloc[0]
                for variant in POSITIONING_VARIANTS:
                    value = frame.loc[frame.window.eq(window) & frame.model.eq(variant) & frame.statistic.eq(statistic), "estimate"].iloc[0]
                    metrics.append({"window": window, "model": variant, "statistic": f"{statistic}_minus_pooled", "estimate": value-baseline})
        return results, metrics, predictions, diagnostics


def run(repetitions=MODEL_DRAWS, seed=SEED, progress_every=10):
    fingerprints = fingerprint("extended_positioning")
    source = PROJECT/"data/staging/study_completion_2022"
    out = PROJECT/"data/processed/study_completion_2022"
    assignments, targets, participation = [pd.read_parquet(source/f"{name}.parquet") for name in ["assignments", "targets", "participation"]]
    original = pd.read_parquet(source/"cohort.parquet").cb_id
    metadata = json.loads((out/"positioning_metadata.json").read_text())
    verify_fingerprint(metadata)
    if metadata["seed"] != seed or metadata["draws"] < repetitions:
        raise ValueError("Need matching positioning game-weight settings")
    cohorts = {name: pd.Index(ids) for name, ids in metadata["cohorts"].items()}
    ids = pd.Index(sorted(assignments.cb_id.unique()), name="cb_id")
    games = pd.Index(sorted(participation.gameId.unique()))
    periods = [pd.Index(sorted(participation.loc[mask, "gameId"].unique())) for mask in [participation.week.le(4), participation.week.ge(5)]]
    engine = CoverageSensitivity(assignments, games, ids)
    contextual_point = pd.read_parquet(out/"contextual_by_cb.parquet")
    contextual_draws = pd.read_parquet(out/"contextual_measurement_intervals_draws.parquet")
    contextual_meta = json.loads((out/"contextual_metadata.json").read_text())
    verify_fingerprint(contextual_meta)
    if contextual_meta["seed"] != seed or contextual_meta["model_draws"] < repetitions:
        raise ValueError("Need aligned refit contextual model draws")
    actual_draws = set(contextual_draws.draw.unique())
    if not set(range(repetitions)) <= actual_draws:
        raise ValueError("Incomplete contextual draw identities")
    contextual_draws = contextual_draws.loc[contextual_draws.measurement.eq("residual_rate")
        & contextual_draws.model.eq("context") & contextual_draws.task.isin(["crossfit_INT_all_targets", "forward_INT_all_targets"])]
    indexed_draws = {i: d for i, d in contextual_draws.groupby("draw")}

    def summarize(result, weights, adjustment):
        rows = []
        for name, cohort in cohorts.items():
            temporal = name != "original_94"
            score_window, outcome_window = ("early", "late") if temporal else ("full", "full")
            selected = targets.loc[targets.week.ge(5)] if temporal else targets
            cb_counts = aggregate(selected, ids, games,
                np.column_stack([np.ones(len(selected)), selected.hadInterception]), weights)
            raw_rate = pd.Series(100*divide(cb_counts[:, 1], cb_counts[:, 0]), index=ids)
            primary = selected.loc[selected.primary_target & selected.passResult.isin(["C", "I"])]
            pd_counts = aggregate(primary, ids, games, np.column_stack([np.ones(len(primary)), primary.passDefensed]), weights)
            pd_rate = pd.Series(100*divide(pd_counts[:, 1], pd_counts[:, 0]), index=ids)
            adj_task = "forward_INT_all_targets" if temporal else "crossfit_INT_all_targets"
            adjusted = adjustment.loc[adjustment.task.eq(adj_task)].set_index("cb_id")["estimate"]
            for variant in POSITIONING_VARIANTS:
                for measure in ["mean", "tail_pct"]:
                    x = result[(score_window, variant)][measure].reindex(cohort)
                    outcomes = {"INT_rate": raw_rate.reindex(cohort), "PD_rate": pd_rate.reindex(cohort),
                                "contextual_INT_excess_diagnostic": adjusted.reindex(cohort)}
                    if temporal:
                        outcomes["same_measure_later"] = result[("late", variant)][measure].reindex(cohort)
                    for outcome, y in outcomes.items():
                        valid = x.notna() & y.notna()
                        for method in ["Pearson", "Spearman"]:
                            rows.append({"cohort": name, "model": variant, "measurement": measure,
                                "score_window": score_window, "outcome_window": outcome_window,
                                "outcome": outcome, "method": method, "CBs": int(valid.sum()),
                                "estimate": association(x.loc[valid], y.loc[valid], method)})
        return rows

    point, metrics, predictions, diagnostics = engine.evaluate(np.ones(len(games)), retain=True)
    adj = contextual_point.loc[contextual_point.model.eq("context"), ["task", "cb_id", "residual_rate"]].rename(columns={"residual_rate": "estimate"})
    point_associations = summarize(point, np.ones(len(games)), adj)
    # Full per-CB score uncertainty for later inspection, without player sorting.
    def player_records(result):
        return [{"window": window, "model": variant, "cb_id": cb_id, "measurement": measure,
                 "estimate": value} for (window, variant), table in result.items()
                for cb_id, values in table.iterrows() for measure, value in values.items() if measure != "assignments"]
    point_players = player_records(point)
    sampled_associations, sampled_metrics, sampled_players = [], [], []
    rng = np.random.default_rng(seed)
    for i in range(repetitions):
        weights = np.ones(len(games))
        for group in periods:
            weights[games.get_indexer(group)] = rng.dirichlet(np.ones(len(group)))*len(group)
        current, current_metrics, _, _ = engine.evaluate(weights)
        for destination, records in [(sampled_associations, summarize(current, weights, indexed_draws[i])),
                                     (sampled_metrics, current_metrics), (sampled_players, player_records(current))]:
            destination.extend(row | {"draw": i} for row in records)
        if progress_every and (i+1) % progress_every == 0:
            print(f"Extended positioning reference refits {i+1}/{repetitions}", flush=True)
    for name, points, draws, keys in [
        ("extended_positioning_associations", point_associations, sampled_associations,
         ["cohort", "model", "measurement", "score_window", "outcome_window", "outcome", "method"]),
        ("extended_positioning_metrics", metrics, sampled_metrics, ["window", "model", "statistic"]),
        ("extended_positioning_measurements", point_players, sampled_players, ["window", "model", "cb_id", "measurement"]),
    ]:
        sampled = pd.DataFrame(draws)
        summary = add_bands(pd.DataFrame(points), sampled, keys)
        summary["undefined_draws"] = repetitions-summary.valid_draws
        summary.to_csv(out/f"{name}.csv", index=False)
        sampled.to_parquet(out/f"{name}_draws.parquet", index=False)
    pd.concat(predictions, ignore_index=True).to_parquet(out/"extended_positioning_predictions.parquet", index=False)
    pd.DataFrame(diagnostics).to_json(out/"extended_positioning_fit_diagnostics.json", orient="records", indent=2)
    pd.DataFrame(engine.coefficients).to_csv(out/"extended_positioning_coefficients.csv", index=False)
    info = {"analysis_fingerprints": fingerprints, "draws": repetitions, "seed": seed, "reference_non_INT_assignments": 18215,
        "variants": list(POSITIONING_VARIANTS), "refit_coefficients_every_draw": True,
        "crossfit_excludes_both_focal_CB_fold_and_game_fold": True,
        "early_reference_uses_early_games_only": True,
        "preprocessing_held_fixed_within_training_fold": True,
        "tail_residual_threshold_yards": TAIL_RESIDUAL_YARDS,
        "limitations": ["Additional exploratory sensitivity; original positioning measure retained.",
            "Alignment is the recorded play-level receiver alignment, not complete film alignment/help.",
            "Realized timing/pressure may mediate coverage; do not interpret adjusted differences causally.",
            "Contextual INT excess remains diagnostic because the INT references did not demonstrate predictive improvement.",
            "Bands are conditional on fixed source assignments, preprocessing, folds and cohorts."]}
    (out/"extended_positioning_metadata.json").write_text(json.dumps(info, indent=2)+"\n")


if __name__ == "__main__":
    run()
