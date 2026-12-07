"""Numeric handoff and diagnostic plots; no article or player ranking."""

from hashlib import sha256
import json
import platform

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy

from study_config import BLOCKERS
from study_provenance import verify_fingerprint
from study_models import fold_columns
from study_selection import verify_saved as verify_selection
from scipy.stats import spearmanr
from validate_assignment_rules import PROJECT


def exposure_decomposition():
    """Use eligible pass-play participation, not undocumented defensive snaps.

    The INT numerator here is credit on confirmed assigned targets. Other actual
    CB INT credits are shown separately rather than inserted into that identity.
    """
    raw = PROJECT / "data/raw/bdb2025"
    source = PROJECT / "data/staging/study_completion_2022"
    plays = pd.read_csv(raw/"plays.csv", usecols=["gameId", "playId", "passResult", "playNullifiedByPenalty", "qbSpike", "defensiveTeam"])
    eligible = plays.loc[plays.passResult.isin(["C", "I", "IN"]) & plays.playNullifiedByPenalty.eq("N") & plays.qbSpike.eq(False)]
    people = pd.read_csv(raw/"players.csv", usecols=["nflId", "position", "displayName"])
    participants = pd.read_csv(raw/"player_play.csv", usecols=["gameId", "playId", "nflId", "teamAbbr", "hadInterception"])
    cb = participants.merge(people.loc[people.position.eq("CB")], on="nflId", validate="many_to_one")
    cb = cb.merge(eligible, on=["gameId", "playId"], validate="many_to_one")
    cb = cb.loc[cb.teamAbbr.eq(cb.defensiveTeam)].rename(columns={"nflId": "cb_id"})
    if cb.duplicated(["gameId", "playId", "cb_id"]).any():
        raise ValueError("Duplicate pass participation")
    targets = pd.read_parquet(source/"targets.parquet")
    targets = targets.merge(cb[["gameId", "playId", "cb_id"]], on=["gameId", "playId", "cb_id"],
                            how="left", indicator=True, validate="one_to_one")
    if not targets._merge.eq("both").all():
        raise ValueError("Target assignment outside defensive pass participation")
    games = pd.read_csv(raw/"games.csv", usecols=["gameId", "week"])
    cb = cb.merge(games, on="gameId", validate="many_to_one")
    records = []
    for window, mask, target_mask in [
        ("full", np.ones(len(cb), bool), np.ones(len(targets), bool)),
        ("early", cb.week.le(4), targets.week.le(4)),
        ("late", cb.week.ge(5), targets.week.ge(5))]:
        participation = cb.loc[mask].groupby("cb_id").agg(
            cb_name=("displayName", "first"), eligible_pass_participations=("playId", "size"),
            all_credited_INTs_on_eligible_passes=("hadInterception", "sum"))
        assigned = targets.loc[target_mask].groupby("cb_id").agg(
            assigned_targets=("playId", "size"), assigned_target_INTs=("hadInterception", "sum"))
        table = participation.join(assigned).fillna({"assigned_targets": 0, "assigned_target_INTs": 0})
        table["unassigned_or_other_assignment_INTs"] = table.all_credited_INTs_on_eligible_passes-table.assigned_target_INTs
        if table.unassigned_or_other_assignment_INTs.lt(0).any() or (table.assigned_targets > table.eligible_pass_participations).any():
            raise ValueError("Exposure/count identity contradicted source support")
        table["assigned_target_rate_per_pass_participation"] = table.assigned_targets/table.eligible_pass_participations
        table["INT_rate_per_assigned_target"] = table.assigned_target_INTs/table.assigned_targets.where(table.assigned_targets.gt(0))
        table["identity_reconstructed_assigned_INTs"] = (table.eligible_pass_participations
            * table.assigned_target_rate_per_pass_participation * table.INT_rate_per_assigned_target)
        valid = table.assigned_targets.gt(0)
        np.testing.assert_allclose(table.loc[valid, "identity_reconstructed_assigned_INTs"], table.loc[valid, "assigned_target_INTs"], atol=1e-12)
        table["window"] = window
        records.append(table.reset_index())
    return pd.concat(records, ignore_index=True)


def verify_predictions(output):
    predictions = pd.read_parquet(output/"model_predictions.parquet")
    if predictions.duplicated(["task", "model", "gameId", "playId", "cb_id"]).any():
        raise ValueError("Repeated held-out prediction identity")
    if not np.isfinite(predictions.prediction).all():
        raise ValueError("Missing held-out prediction")
    for task, group in predictions.groupby("task"):
        expected = None
        for model, rows in group.groupby("model"):
            keys = set(map(tuple, rows[["gameId", "playId", "cb_id"]].to_numpy()))
            if expected is None:
                expected = keys
            elif keys != expected:
                raise ValueError(f"Unmatched evaluation samples: {task}/{model}")
        if task.startswith("forward_") and not group.week.between(5, 9).all():
            raise ValueError("Forward evaluation includes early records")
        if "yardage" not in task and not group.prediction.between(0, 1).all():
            raise ValueError("Invalid probability")
    return predictions


def diagnostic_figures(output):
    figures = PROJECT/"reports/figures/study_completion_2022"
    figures.mkdir(parents=True, exist_ok=True)
    position = pd.read_csv(output/"positioning_associations.csv")
    selected = position.loc[position.method.eq("Pearson") & position.predictor.eq("early_mean")
        & position.outcome.isin(["late_INT_rate", "late_target_pct_known"])]
    fig, ax = plt.subplots(figsize=(8, 4.2), layout="constrained")
    for i, row in enumerate(selected.itertuples()):
        # Quantile bands need not bracket the unweighted point estimate.
        ax.plot([row.credible_lower_95, row.credible_upper_95], [i, i], color="#147d92", lw=3)
        ax.scatter(row.estimate, i, color="#152b3c", zorder=3)
    ax.set_yticks(range(len(selected)), [f"{r.cohort}: {r.outcome}" for r in selected.itertuples()])
    ax.axvline(0, color="#89939a", ls="--", lw=1)
    ax.set(xlabel="Pearson correlation; conditional 95% game-weight band",
           title="Early adjusted positioning versus later recorded outcomes")
    for suffix in ["png", "svg"]:
        fig.savefig(figures/f"temporal_associations.{suffix}", dpi=180)
    plt.close(fig)

    metrics = pd.read_csv(output/"model_metrics.csv")
    binary = metrics.loc[metrics.statistic.eq("log_loss_minus_pooled") & ~metrics.model.eq("pooled")]
    fig, ax = plt.subplots(figsize=(10, 6), layout="constrained")
    for i, r in enumerate(binary.itertuples()):
        ax.plot([r.credible_lower_95, r.credible_upper_95], [i, i], color="#147d92", lw=3)
        ax.scatter(r.estimate, i, color="#152b3c", zorder=3)
    ax.set_yticks(range(len(binary)), [f"{r.task}: {r.model}" for r in binary.itertuples()], fontsize=8)
    ax.axvline(0, color="#89939a", ls="--", lw=1)
    ax.set(xlabel="Log-loss change from matched pooled reference (negative favors context)",
           title="Held-out contextual reference checks; conditional refit bands")
    for suffix in ["png", "svg"]:
        fig.savefig(figures/f"contextual_model_checks.{suffix}", dpi=180)
    plt.close(fig)
    scores = pd.read_parquet(output/"positioning_by_cb.parquet")
    cohort = pd.read_parquet(PROJECT/"data/staging/study_completion_2022/period_cohort.parquet")
    plotted = scores.loc[scores.cb_id.isin(cohort.cb_id)]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for ax, y, label in zip(axes, ["late_INT_rate", "late_target_pct_known"],
                            ["Later CB INTs per 100 assigned targets", "Later targets per 100 known primary assignments"]):
        ax.scatter(plotted.early_mean, plotted[y], alpha=.7, color="#147d92", s=28)
        ax.set(xlabel="Early adjusted separation (yards; lower = tighter)", ylabel=label)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Fixed original 68-CB temporal cohort; recorded assignments")
    for suffix in ["png", "svg"]:
        fig.savefig(figures/f"temporal_scatter.{suffix}", dpi=180)
    plt.close(fig)


def verify_weighted_calculations(output):
    """Check one real-data draw with explicit arithmetic independent of fits."""
    source = PROJECT/"data/staging/study_completion_2022"
    targets = pd.read_parquet(source/"targets.parquet")
    assignments = pd.read_parquet(source/"assignments.parquet")
    games = pd.Index(sorted(set(targets.gameId) | set(assignments.gameId)))
    metadata = json.loads((output/"positioning_metadata.json").read_text())
    rng = np.random.default_rng(metadata["seed"])
    game_weights = pd.Series(1., index=games)
    for mask in [assignments.week.le(4), assignments.week.ge(5)]:
        group = pd.Index(sorted(assignments.loc[mask, "gameId"].unique()))
        game_weights.loc[group] = rng.dirichlet(np.ones(len(group)))*len(group)
    w = targets.gameId.map(game_weights).to_numpy(float)
    y = targets.hadInterception.to_numpy(float)
    cb_fold, game_fold = fold_columns(targets)
    predicted = np.full(len(targets), np.nan)
    for a in np.unique(cb_fold):
        for b in np.unique(game_fold):
            train = (cb_fold != a) & (game_fold != b)
            test = (cb_fold == a) & (game_fold == b)
            predicted[test] = np.dot(w[train], y[train])/w[train].sum()
    loss = np.average(-y*np.log(predicted)-(1-y)*np.log1p(-predicted), weights=w)
    draws = pd.read_parquet(output/"model_metrics_draws.parquet")
    selected = draws.loc[draws.draw.eq(0) & draws.task.eq("crossfit_INT_all_targets") & draws.model.eq("pooled")]
    expected_loss = selected.loc[selected.statistic.eq("log_loss"), "estimate"].item()
    expected_total = selected.loc[selected.statistic.eq("expected"), "estimate"].item()
    np.testing.assert_allclose(loss, expected_loss, atol=1e-8, rtol=1e-7)
    np.testing.assert_allclose(np.dot(w, predicted), expected_total, atol=1e-5, rtol=1e-7)
    score_draws = np.load(output/"positioning_measurement_draws.npz")
    full_column = list(score_draws["measurements"]).index("full_mean")
    score = pd.Series(score_draws["draws"][0, :, full_column], index=score_draws["cb_ids"])
    ids = pd.read_parquet(source/"cohort.parquet").cb_id
    counted = targets.assign(weight=w, int_weight=w*y).groupby("cb_id").agg(
        denominator=("weight", "sum"), numerator=("int_weight", "sum")).reindex(ids)
    benchmark = -score.reindex(ids).to_numpy()
    rank_difference = (spearmanr(benchmark, 100*counted.numerator/counted.denominator).statistic
                       - spearmanr(benchmark, counted.numerator).statistic)
    summary = pd.read_csv(output/"positioning_associations.csv")
    statistic_id = summary.index[summary.cohort.eq("original_94") & summary.method.eq("Spearman")
                                 & summary.kind.eq("rate_minus_count_alignment")].item()
    stored = pd.read_parquet(output/"positioning_draws.parquet").iloc[0, statistic_id+1]
    np.testing.assert_allclose(rank_difference, stored, atol=1e-12)
    checks = {"real_data_first_draw_pooled_log_loss": float(loss),
              "real_data_first_draw_expected_INTs": float(np.dot(w, predicted)),
              "real_data_first_draw_rank_rate_minus_count": float(rank_difference),
              "independent_weighted_checks_passed": True}
    (output/"numerical_verification.json").write_text(json.dumps(checks, indent=2)+"\n")
    return checks


def paired_model_contrasts(output):
    """Compare matched specifications using their shared refit draws.

    No contrast crosses a task, cohort, metric or evaluation sample. Positive
    loss changes favor the reference model; correlation changes are signed
    differences, not causal shares explained.
    """
    pairs = [("context", "pooled"), ("context_separation", "context"), ("context_realized", "context")]
    for stem, keys, allowed in [
        ("contextual_associations", ["task", "cohort", "predictor", "method", "statistic"], {"residual_correlation"}),
        ("model_metrics", ["task", "statistic"], {"log_loss", "brier_score", "mean_squared_error", "mean_absolute_error"}),
    ]:
        points = pd.read_csv(output/f"{stem}.csv")
        draws = pd.read_parquet(output/f"{stem}_draws.parquet")
        points, draws = points.loc[points.statistic.isin(allowed)], draws.loc[draws.statistic.isin(allowed)]
        results, sampled = [], []
        for candidate, reference in pairs:
            def difference(frame, columns):
                a = frame.loc[frame.model.eq(candidate), columns+["estimate"]]
                b = frame.loc[frame.model.eq(reference), columns+["estimate"]]
                joined = a.merge(b, on=columns, suffixes=("_candidate", "_reference"), validate="one_to_one")
                joined["estimate"] = joined.estimate_candidate-joined.estimate_reference
                joined["candidate"], joined["reference"] = candidate, reference
                return joined[columns+["candidate", "reference", "estimate"]]
            results.append(difference(points, keys))
            sampled.append(difference(draws, keys+["draw"]))
        point = pd.concat(results, ignore_index=True)
        sample = pd.concat(sampled, ignore_index=True)
        records = []
        group_keys = keys+["candidate", "reference"]
        for labels, group in sample.groupby(group_keys):
            finite = group.estimate[np.isfinite(group.estimate)]
            records.append(dict(zip(group_keys, labels)) | {
                "credible_lower_95": finite.quantile(.025), "credible_upper_95": finite.quantile(.975),
                "valid_draws": len(finite), "undefined_draws": len(group)-len(finite)})
        point.merge(pd.DataFrame(records), on=group_keys, validate="one_to_one").to_csv(
            output/f"{stem}_paired_model_contrasts.csv", index=False)
        sample.to_parquet(output/f"{stem}_paired_model_contrast_draws.parquet", index=False)

def assemble():
    output = PROJECT/"data/processed/study_completion_2022"
    for name in ["positioning_metadata.json", "contextual_metadata.json", "extended_positioning_metadata.json"]:
        verify_fingerprint(json.loads((output/name).read_text()))
    predictions = verify_predictions(output)
    verify_weighted_calculations(output)
    paired_model_contrasts(output)
    selection_metadata = verify_selection()
    exposure_decomposition().to_parquet(output/"exposure_decomposition_by_cb.parquet", index=False)
    metrics = pd.read_csv(output/"model_metrics.csv")
    checks = metrics.loc[metrics.statistic.isin(["log_loss_minus_pooled", "mean_squared_error_minus_pooled"])
                         & ~metrics.model.eq("pooled")].copy()
    checks["assessment"] = np.select(
        [checks.credible_upper_95.lt(0), checks.credible_lower_95.gt(0)],
        ["lower held-out loss under conditional procedure", "higher held-out loss under conditional procedure"],
        default="conditional band includes zero")
    checks.to_csv(output/"model_reference_assessments.csv", index=False)
    # Neither predictive improvement nor a residual association confers causal
    # credit. Every model remains available, including unsuccessful references.
    diagnostic_figures(output)
    ledger = pd.read_csv(PROJECT/"data/processed/research_evidence_summary.csv")
    ledger["analysis_branch"] = "existing_completed_results"
    positioning = pd.read_csv(output/"positioning_associations.csv")
    positioning["analysis_branch"] = "positioning_extensions"
    contextual = pd.read_csv(output/"contextual_associations.csv")
    contextual["analysis_branch"] = "contextual_extensions"
    extended = pd.read_csv(output/"extended_positioning_associations.csv")
    extended["analysis_branch"] = "extended_positioning_sensitivity"
    pd.concat([ledger, positioning, contextual, extended], ignore_index=True).to_csv(output/"all_association_results.csv", index=False)
    components = {
        "original_tracking_proxy_and_INT_comparison": "completed_existing",
        "outcome_proxy_season_comparisons_2024_2025": "completed_existing",
        "charted_opportunity_and_passer_context_2023": "completed_existing",
        "temporal_positioning_vs_INT": "completed",
        "raw_counts_vs_rates_paired_uncertainty": "completed",
        "raw_total_INT_volume_with_unassigned_credits_retained": "completed",
        "paired_PD_vs_INT_correlation_contrasts": "completed_exploratory",
        "fixed_contextual_separation_tail": "completed",
        "recorded_assignment_targeting_and_unknown_label_bounds": "completed_restricted_denominator",
        "offensive_situational_INT_reference_with_and_without_separation": "completed_exploratory_models_evaluated",
        "realized_pressure_timing_diagnostic": "completed_exploratory",
        "contextual_completion_suppression": "completed_proxy_not_direct_causal_credit",
        "contextual_non_INT_target_yardage": "completed_restricted_outcome",
        "early_only_contextual_forward_evaluation": "completed",
        "extended_positioning_context_and_realized_context_sensitivities": "completed_exploratory_original_measure_retained",
        "matched_support_calibration_losses_and_refit_uncertainty": "completed",
        "source_pass_participation_decomposition": "completed_restricted_denominator",
        "all_participation_assignment_completeness_and_targeting_bounds": "completed_missing_label_sensitivity_not_verified_coverage_snaps",
    }
    scope_path = PROJECT/"data/processed/study_scope.json"
    scope = json.loads(scope_path.read_text()) if scope_path.exists() else {}
    blockers = dict(BLOCKERS)
    if scope.get("film_review_required") is False:
        blockers.pop("film_verified_responsibility", None)
    assignment_path = PROJECT/"data/processed/assignment_final_validation_2022/metadata.json"
    assignment = None
    if assignment_path.exists():
        assignment = json.loads(assignment_path.read_text())
        for group in ["source_hashes", "output_hashes"]:
            for relative, expected in assignment[group].items():
                if sha256((PROJECT/relative).read_bytes()).hexdigest() != expected:
                    raise ValueError(f"Changed final assignment assessment: {relative}")
        if assignment["scope"].get("assignment_final_test_scored") is True:
            blockers.pop("assignment_model_final_test", None)
            components["frozen_assignment_model_final_assessment"] = "completed_against_provider_recorded_labels"
    manifest = {"status": "feasible_original_plan_analyses_executed_with_explicit_data_barriers",
        "components": components, "blocked_components": blockers,
        "predictions": len(predictions), "no_final_true_ability_ranking": True,
        "no_causal_QB_fault_allocation": True,
        "assignment_final_test_scored": bool(assignment and assignment["scope"].get("assignment_final_test_scored")),
        "scope_decisions": scope,
        "assignment_assessment": ({"metadata_file": str(assignment_path.relative_to(PROJECT)),
            "metadata_sha256": sha256(assignment_path.read_bytes()).hexdigest(),
            "scope": assignment["scope"], "limitations": assignment["limitations"]} if assignment else None),
        "scope_metadata_sha256": sha256(scope_path.read_bytes()).hexdigest() if scope_path.exists() else None,
        "selection_audit": {"metadata_file": "data/processed/study_selection_2022/metadata.json",
                            "metadata_sha256": sha256((PROJECT/"data/processed/study_selection_2022/metadata.json").read_bytes()).hexdigest(),
                            "scope_counts": selection_metadata["scope_counts"]},
        "environment": {"python": platform.python_version(), "numpy": np.__version__,
                        "pandas": pd.__version__, "scipy": scipy.__version__,
                        "matplotlib": matplotlib.__version__},
        "environment_definition_hashes": {name: sha256((PROJECT/name).read_bytes()).hexdigest()
                                           for name in ["pyproject.toml", "uv.lock"]},
        "code_hashes": {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
                        for p in sorted((PROJECT/"scripts").glob("study_*.py"))
                        if p.name != "study_outputs.py"} | {
                            "scripts/study_outputs.py": sha256((PROJECT/"scripts/study_outputs.py").read_bytes()).hexdigest(),
                            "scripts/run_study.py": sha256((PROJECT/"scripts/run_study.py").read_bytes()).hexdigest(),
                            "scripts/prepare_study_inputs.py": sha256((PROJECT/"scripts/prepare_study_inputs.py").read_bytes()).hexdigest()},
        "input_metadata_sha256": sha256((PROJECT/"data/staging/study_completion_2022/metadata.json").read_bytes()).hexdigest(),
        "output_hashes": {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
                          for p in sorted(output.iterdir()) if p.is_file() and p.name != "run_manifest.json"}}
    (output/"run_manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    return manifest


if __name__ == "__main__":
    print(json.dumps(assemble(), indent=2))
