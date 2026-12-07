"""Assemble the completed numerical study without selecting or refitting models.

Different seasons, cohorts, outcomes and game-weight protocols keep separate
identities. The key-results view is navigation, not an extra hypothesis family.
Every inferential table is also retained in full, including unsuccessful models.
"""

from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import zipfile

import numpy as np
import pandas as pd

from validate_assignment_rules import PROJECT

OUTPUT = PROJECT/"data/processed/numerical_study"
HASH_GROUPS = ("source_hashes", "output_hashes", "analysis_fingerprints", "code_hashes",
               "raw_input_hashes", "preparation_sources", "environment_definition_hashes")

# branch, season, analysis unit, file, draw count, uncertainty procedure
CATALOG = [
    ("tracking_original", 2022, "CB", "cb_route_comparison_uncertainty_2022.csv", 1000, "original period-normalized game weights; positioning reference refitted"),
    ("tracking_targeted_pilot", 2022, "CB", "cb_context_uncertainty_2022.csv", 1000, "targeted-pilot game weights; reference refitted"),
    ("tracking_validation", 2022, "CB", "cb_coverage_validation_uncertainty_2022.csv", 1000, "independent early/late game weights; early reference refitted"),
    ("outcome_proxy_2024", 2024, "CB", "cb_coverage_period_uncertainty_2024.csv", 1000, "independent early/late game weights; fixed 2024 cohort"),
    ("depth_sensitivity_2024", 2024, "CB", "cb_coverage_depth_sensitivity_2024.csv", 1000, "paired with 2024 main comparison; fixed cohort"),
    ("outcome_proxy_2025", 2025, "CB", "cb_coverage_period_uncertainty_2025.csv", 1000, "independent early/late game weights; fixed 2025 cohort"),
    ("depth_sensitivity_2025", 2025, "CB", "cb_coverage_depth_sensitivity_2025.csv", 1000, "paired with 2025 main comparison; fixed cohort"),
    ("throw_opportunities", 2023, "pass attempt; all defenders", "pooled_opportunity_uncertainty_2023.csv", 1000, "game weights conditional on observed attempts and charting"),
    ("positioning_extension", 2022, "CB", "study_completion_2022/positioning_associations.csv", 1000, "shared independent-period game weights; all positioning references refitted"),
    ("contextual_associations", 2022, "CB", "study_completion_2022/contextual_associations.csv", 200, "shared game weights; contextual coefficients refitted; fixed preprocessing/folds"),
    ("contextual_losses", 2022, "CB-target or recorded assignment; see task", "study_completion_2022/model_metrics.csv", 200, "shared game weights; contextual coefficients refitted; fixed preprocessing/folds"),
    ("contextual_loss_changes", 2022, "CB-target or recorded assignment; see task", "study_completion_2022/model_metrics_paired_model_contrasts.csv", 200, "paired model changes in shared refit draws"),
    ("contextual_association_changes", 2022, "CB", "study_completion_2022/contextual_associations_paired_model_contrasts.csv", 200, "paired model changes in shared refit draws"),
    ("positioning_sensitivities", 2022, "CB", "study_completion_2022/extended_positioning_associations.csv", 200, "shared game weights; alternative positioning models refitted"),
    ("positioning_sensitivity_losses", 2022, "recorded non-INT assignment", "study_completion_2022/extended_positioning_metrics.csv", 200, "shared game weights; alternative positioning models refitted"),
    ("targeting_bounds", 2022, "CB", "study_selection_2022/targeting_slope_bounds.csv", 1000, "marginal-rate identification bounds; shared game weights and positioning refits"),
    ("expanded_coverage_cohort", 2022, "CB", "study_receiver_context_2022/expanded_cohort_associations.csv", 1000, "shared independent-period game weights; full-window reference refitted"),
    ("receiver_target_choice", 2023, "included receiver choice set per throw", "study_target_choice_2023/target_choice_results.csv", 200, "early-fit/later-evaluation game weights; coefficients refitted"),
    ("assignment_final", 2022, "recorded CB assignment", "assignment_final_validation_2022/final_assignment_metrics.csv", 1000, "shared final-game weights; frozen assignment model; recorded labels"),
    ("assignment_final_changes", 2022, "recorded CB assignment", "assignment_final_validation_2022/paired_method_comparison.csv", 1000, "paired final-game weights; same denominator including abstentions"),
]

# Preserve source-native diagnostics and wider-format results beside the tidy
# inferential ledger. In particular, do not discard the passer reference losses
# because their source schema has several statistics on each row.
SUPPORTING_TABLES = [
    "research_evidence_summary.csv", "cb_research_comparison_2022.csv",
    "passer_temporal_validation_2023.csv", "passer_opportunity_uncertainty_2023.csv",
    "cb_context_event_counts_2022.csv", "cb_passer_reference_checks_2022.csv",
    "cb_coverage_period_support_2024.csv", "cb_coverage_period_support_2025.csv",
    "cb_coverage_influence_2024.csv", "cb_source_count_review_2024.csv",
    "cb_source_count_review_2025.csv", "interception_opportunities_2023_availability.csv",
    "study_completion_2022/model_calibration.csv",
    "study_completion_2022/model_reference_assessments.csv",
    "study_completion_2022/positioning_measurement_intervals.csv",
    "study_selection_2022/participation_audit.csv", "study_selection_2022/cohort_support.csv",
    "study_selection_2022/targeting_by_cb.csv",
    "study_receiver_context_2022/expanded_cohort_support.csv",
    "study_receiver_context_2022/receiver_CB_matchup_context.csv",
    "study_receiver_context_2022/receiver_context_support.csv",
    "study_receiver_context_2022/coverage_context_intervals.csv",
    "study_target_choice_2023/period_support.csv", "study_target_choice_2023/heldout_calibration.csv",
    "assignment_final_validation_2022/probability_scores.csv",
    "assignment_final_validation_2022/probability_calibration.csv",
]


def digest(path):
    h = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8*1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()


def inside(root, relative):
    path = (root/relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"Dependency outside project: {relative}")
    return path


def verify_metadata_files(root, metadata_paths):
    """Cache content hashes, but check every recorded expected hash independently."""
    cache, rows = {}, []
    for relative in sorted(metadata_paths):
        metadata = json.loads(inside(root, relative).read_text())
        for group in HASH_GROUPS:
            for dependency, expected in metadata.get(group, {}).items():
                path = inside(root, dependency)
                if dependency not in cache:
                    cache[dependency] = digest(path)
                actual = cache[dependency]
                if actual != expected:
                    raise ValueError(f"Changed dependency {dependency}, recorded by {relative}/{group}")
                rows.append({"metadata_file": relative, "hash_group": group,
                    "dependency": dependency, "sha256": actual, "verified": True})
    return pd.DataFrame(rows)


def metadata_files(root):
    paths = list((root/"data/processed").glob("*metadata.json"))
    paths += list((root/"data/processed/study_completion_2022").glob("*metadata.json"))
    paths += [root/p for p in [
        "data/processed/study_completion_2022/run_manifest.json",
        "data/processed/study_selection_2022/metadata.json",
        "data/processed/study_receiver_context_2022/metadata.json",
        "data/processed/study_target_choice_2023/metadata.json",
        "data/processed/study_target_choice_2023/preparation_metadata.json",
        "data/processed/assignment_final_validation_2022/metadata.json",
        "data/processed/sample_extension_manifest.json",
        "data/staging/study_completion_2022/metadata.json",
        "data/staging/assignment_movement_2022/movement_model.json"]]
    return sorted({str(p.relative_to(root)) for p in paths})


def normalize_results(frame, branch, season, unit, source, draws, procedure):
    bounds = next(((a, b) for a, b in [
        ("credible_lower_95", "credible_upper_95"),
        ("conditional_lower_95", "conditional_upper_95"), ("lower_95", "upper_95")]
        if a in frame and b in frame), None)
    if "estimate" not in frame or bounds is None or frame.empty:
        raise ValueError(f"Missing result schema: {source}")
    estimate = frame.estimate.to_numpy(float)
    lower, upper = (frame[c].to_numpy(float) for c in bounds)
    valid = frame.valid_draws.to_numpy(float) if "valid_draws" in frame else np.full(len(frame), draws, float)
    undefined = frame.undefined_draws.to_numpy(float) if "undefined_draws" in frame else draws-valid
    for counts in [valid, undefined]:
        if not np.isfinite(counts).all() or (counts < 0).any() or not (counts == np.floor(counts)).all():
            raise ValueError(f"Invalid draw counts: {source}")
    if not (valid+undefined == draws).all():
        raise ValueError(f"Draw accounting does not match procedure: {source}")
    supported = valid > 0
    if not (np.isfinite(lower[supported]).all() and np.isfinite(upper[supported]).all()):
        raise ValueError(f"Missing interval with valid draws: {source}")
    if (lower[supported] > upper[supported]).any() or np.isinf(estimate).any():
        raise ValueError(f"Invalid interval or estimate: {source}")
    # An undefined point estimate may coexist with defined weighted draws. Keep it.
    numeric = {"estimate", *bounds, "valid_draws", "undefined_draws"}
    selectors = frame.drop(columns=[c for c in frame if c in numeric])
    identities = selectors.to_json(orient="records", double_precision=15)
    identities = [json.dumps(row, sort_keys=True, ensure_ascii=False) for row in json.loads(identities)]
    if len(set(identities)) != len(identities):
        raise ValueError(f"Repeated result identity: {source}")
    return pd.DataFrame({"result_id": [branch+":"+sha256(i.encode()).hexdigest()[:16] for i in identities],
        "branch": branch, "season": season, "analysis_unit": unit, "source_file": source,
        "source_row": np.arange(len(frame)), "selectors": identities,
        "estimate": estimate, "lower_95": lower, "upper_95": upper,
        "valid_draws": valid.astype(int), "undefined_draws": undefined.astype(int),
        "requested_draws": draws, "uncertainty_procedure": procedure})


def select_exact(frame, **selectors):
    selected = frame
    for key, value in selectors.items():
        selected = selected.loc[selected[key].eq(value)]
    if len(selected) != 1:
        raise ValueError(f"Expected exactly one result for {selectors}; found {len(selected)}")
    return selected.index[0]


def key_results(tables, ledger):
    definitions = [
        ("Original tracking comparison", "tracking_original", {"statistic": "INT correlation: broader-assignment score"}),
        ("Positioning period consistency", "tracking_original", {"statistic": "Period correlation: broader-assignment score"}),
        ("Early positioning versus later PD", "tracking_validation", {"comparison": "Early adjusted separation vs later PD rate", "method": "Pearson"}),
        ("Early positioning versus later completion", "tracking_validation", {"comparison": "Early adjusted separation vs later completion percentage", "method": "Pearson"}),
        ("Early positioning versus later INT", "positioning_extension", {"cohort": "original_period_68", "predictor": "early_mean", "outcome": "late_INT_rate", "kind": "correlation", "method": "Pearson"}),
        ("Expanded coverage-defined cohort", "expanded_coverage_cohort", {"cohort": "coverage_50", "outcome": "assigned_INT_rate", "method": "Pearson", "statistic": "adjusted_correlation"}),
        ("Contextual excess INT association", "contextual_associations", {"task": "crossfit_INT_all_targets", "model": "context", "cohort": "original_94", "predictor": "full_mean", "method": "Pearson", "statistic": "residual_correlation"}),
        ("INT contextual-minus-pooled held-out loss", "contextual_loss_changes", {"task": "crossfit_INT_all_targets", "statistic": "log_loss", "candidate": "context", "reference": "pooled"}),
        ("2023 openness: held-out loss change", "receiver_target_choice", {"model": "openness_minus_context", "statistic": "multiclass_log_loss"}),
        ("Final assignment agreement", "assignment_final", {"method": "Movement choice", "scheme": "All", "recorded_distance_band": "All", "metric": "primary_agreement_if_accepted"}),
        ("Final assignment 10+ yard agreement", "assignment_final", {"method": "Movement choice", "scheme": "All", "recorded_distance_band": "10+", "metric": "primary_agreement_if_accepted"}),
        ("Final assignment 10+ yard distance MAE", "assignment_final", {"method": "Movement choice", "scheme": "All", "recorded_distance_band": "10+", "metric": "distance_MAE"}),
    ]
    for season in [2024, 2025]:
        definitions += [
            (f"{season} outcome-proxy comparison", f"outcome_proxy_{season}", {"comparison": "Early completion percentage vs later INT density", "method": "Pearson"}),
            (f"{season} early-depth sensitivity", f"depth_sensitivity_{season}", {"statistic": "Partial Pearson controlling early depth"}),
        ]
    selected = []
    for label, branch, selectors in definitions:
        row = select_exact(tables[branch], **selectors)
        item = ledger.loc[ledger.branch.eq(branch) & ledger.source_row.eq(row)].copy()
        if len(item) != 1:
            raise ValueError("Normalized result lost source identity")
        item.insert(0, "label", label)
        selected.append(item)
    return pd.concat(selected, ignore_index=True)


def independent_checks(root, tables):
    """Recalculate principal associations/counts without the estimation engines."""
    checks, support = [], []
    def check(label, actual, expected):
        np.testing.assert_allclose(actual, expected, rtol=1e-11, atol=1e-12, err_msg=label)
        checks.append({"check": label, "calculated": float(actual), "saved": float(expected), "passed": True})
    original = pd.read_parquet(root/"data/staging/study_completion_2022/cohort.parquet")
    positioning = pd.read_parquet(root/"data/processed/study_completion_2022/positioning_by_cb.parquet").set_index("cb_id")
    point = positioning.reindex(original.cb_id)
    check("Original 94-CB tracking association", point.full_mean.corr(point.full_INT_rate),
          tables["tracking_original"].loc[select_exact(tables["tracking_original"], statistic="INT correlation: broader-assignment score"), "estimate"])
    expanded = pd.read_csv(root/"data/processed/study_receiver_context_2022/coverage_context_by_CB.csv")
    part = expanded.loc[expanded.assignments.ge(50)]
    check("Expanded coverage-50 association", part.adjusted_mean_separation.corr(part.assigned_INT_rate),
          tables["expanded_coverage_cohort"].loc[select_exact(tables["expanded_coverage_cohort"], cohort="coverage_50", outcome="assigned_INT_rate", method="Pearson", statistic="adjusted_correlation"), "estimate"])
    for cohort, data in [("original_94", expanded.loc[expanded.cb_id.isin(original.cb_id)]), ("coverage_50", part)]:
        support.append({"branch": "tracking", "season": 2022, "cohort": cohort, "period": "weeks_1_9",
            "analysis_unit": "CB", "units": len(data), "recorded_assignments": int(data.assignments.sum()),
            "assigned_targets": int(data.assigned_targets.sum()), "assigned_CB_INTs": int(data.assigned_INTs.sum()),
            "all_credited_CB_INTs": int(data.all_credited_INTs.sum()), "overlap_note": "Nested cohorts in the same window; do not add counts"})
    for season in [2024, 2025]:
        pairs = pd.read_parquet(root/f"data/processed/cb_coverage_period_pairs_{season}.parquet")
        main = pairs.loc[pairs.main_cohort]
        source = tables[f"outcome_proxy_{season}"]
        check(f"{season} early-completion/later-INT association",
            main.completion_pct_allowed_early.corr(main.INTs_per_100_source_targets_late),
            source.loc[select_exact(source, comparison="Early completion percentage vs later INT density", method="Pearson"), "estimate"])
        for period in ["early", "late"]:
            support.append({"branch": "outcome_proxy", "season": season, "cohort": "main", "period": period,
                "analysis_unit": "CB", "units": len(main), "source_targets": int(main[f"targets_{period}"].sum()),
                "source_INTs": int(main[f"interceptions_{period}"].sum()),
                "CBs_with_INT": int(main[f"interceptions_{period}"].gt(0).sum()),
                "overlap_note": "Same players across periods; recurring players across seasons"})
    attempts = pd.read_parquet(root/"data/processed/interception_opportunities_2023.parquet")
    if attempts.duplicated(["game_id", "play_id"]).any():
        raise ValueError("Repeated 2023 attempt")
    meta = json.loads((root/"data/processed/interception_opportunities_2023_metadata.json").read_text())
    check("2023 attempt count", len(attempts), meta["attempts"])
    check("2023 all-defender INT count", attempts.actual_interception.sum(), meta["actual_interceptions_any_defender"])
    support.append({"branch": "throw_opportunities", "season": 2023, "cohort": "eligible_attempts", "period": "weeks_1_18",
        "analysis_unit": "pass attempt; all defenders", "units": len(attempts),
        "actual_INTs_any_defender": int(attempts.actual_interception.sum()),
        "overlap_note": "Different event definition from assigned-CB INT credit"})
    scope = json.loads((root/"data/processed/study_target_choice_2023/metadata.json").read_text())["scope"]
    for period in scope:
        support.append({"branch": "receiver_target_choice", "season": 2023, "cohort": "included_tracking_throws",
            "period": period["period"], "analysis_unit": "throw choice set", "units": period["plays"],
            "games": period["games"], "receiver_candidates": period["receiver_candidates"],
            "overlap_note": "Subset of eligible attempts; included defenders are not verified assignments"})
    # Check final saved metrics independently of the scoring implementation.
    final = pd.read_parquet(root/"data/processed/assignment_final_validation_2022/final_movement_comparisons.parquet")
    source = tables["assignment_final"]
    for band in ["All", "10+"]:
        data = final if band == "All" else final.loc[final.recorded_distance_band.eq(band)]
        accepted = data.loc[data.movement_accepts]
        for metric, actual in [("primary_agreement_if_accepted", accepted.primary_agrees.mean()),
                               ("distance_MAE", accepted.distance_error.abs().mean())]:
            row = select_exact(source, method="Movement choice", scheme="All", recorded_distance_band=band, metric=metric)
            check(f"Final movement {band} {metric}", actual, source.loc[row, "estimate"])
        support.append({"branch": "assignment_final", "season": 2022, "cohort": band, "period": "weeks_7_9",
            "analysis_unit": "recorded CB assignment", "units": len(data), "accepted_cases": len(accepted),
            "games": data.gameId.nunique(), "overlap_note": "Subset of 2022 research games; reserved for assignment-model evaluation"})
    return pd.DataFrame(checks), pd.DataFrame(support)


def write_notebook(figures):
    cells = []
    def add(source, kind="code"):
        c = {"cell_type": kind, "id": f"numerical-study-{len(cells):03d}", "metadata": {}, "source": source.splitlines(keepends=True)}
        if kind == "code":
            c.update(execution_count=None, outputs=[])
        cells.append(c)
    add("# Completed numerical study: visual overview\n\nRun `scripts/run_complete_study.py` to test, verify and assemble saved analyses and figures. Charts come first; full numerical and audit tables follow. Seasons, cohorts, protocols and outcomes remain separate. Film review is excluded.\n\nExport: [seven-page figure PDF](../reports/figures/numerical_study/study_overview.pdf). Each chart is also saved as PNG and SVG.\n", "markdown")
    add('''from pathlib import Path
import json
import pandas as pd
from IPython.display import display, Image
PROJECT = Path.cwd() if (Path.cwd()/"pyproject.toml").exists() else Path.cwd().parent
OUT = PROJECT/"data/processed/numerical_study"
manifest = json.loads((OUT/"manifest.json").read_text())
display(pd.Series(manifest["status"]).to_frame("status"))
''')
    for figure in figures:
        add(f"## {figure['title']}\n\n{figure['note'].replace(chr(10), ' ')}\n", "markdown")
        add(f'display(Image(filename=str(PROJECT/"{figure["png"]}")))\n')
        # Include previews even before a user starts a kernel or runs cells.
        cells[-1]["outputs"] = [{"output_type": "display_data", "metadata": {},
            "data": {"image/png": b64encode((PROJECT/figure["png"]).read_bytes()).decode("ascii")}}]
    add("## Detailed tables and reproducibility checks\n\nThe key-results table is a navigation view. The full ledger retains all methods and sensitivities. `chart_data.csv` records the plotted values and their source rows.\n", "markdown")
    for name in ["component_status.csv", "key_results.csv", "sample_support.csv", "independent_checks.csv", "result_catalog.csv", "all_results.csv"]:
        add(f'print("{name}")\ndisplay(pd.read_csv(OUT/"{name}"))\n')
    notebook = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
    path = PROJECT/"notebooks/15_complete_numerical_study.ipynb"
    path.write_text(json.dumps(notebook, indent=1)+"\n")
    return path


def write_archive(destination, root, paths):
    """Deterministic archive; explicit allowlist excludes film packets and raw data."""
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for relative in sorted(set(paths)):
            info = zipfile.ZipInfo(relative, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, inside(root, relative).read_bytes())


def assemble(test_count):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    dependencies = metadata_files(PROJECT)
    integrity = verify_metadata_files(PROJECT, dependencies)
    tables, normalized, catalog = {}, [], []
    source_paths = []
    for branch, season, unit, file, draws, procedure in CATALOG:
        source = "data/processed/"+file
        table = pd.read_csv(PROJECT/source)
        tables[branch] = table
        normalized.append(normalize_results(table, branch, season, unit, source, draws, procedure))
        catalog.append({"branch": branch, "season": season, "analysis_unit": unit,
            "source_file": source, "rows": len(table), "requested_draws": draws, "uncertainty_procedure": procedure})
        source_paths.append(source)
    ledger = pd.concat(normalized, ignore_index=True)
    if not ledger.result_id.is_unique:
        raise ValueError("Repeated normalized result identity")
    keys = key_results(tables, ledger)
    checks, support = independent_checks(PROJECT, tables)
    current = json.loads((PROJECT/"data/processed/study_completion_2022/run_manifest.json").read_text())
    scope = json.loads((PROJECT/"data/processed/study_scope.json").read_text())
    if scope.get("film_review_required") is not False or current.get("assignment_final_test_scored") is not True:
        raise ValueError("Current quantitative scope or final assessment is incomplete")
    components = [{"component": k, "status": v, "category": "completed_code"} for k, v in current["components"].items()]
    components += [
        {"component": "receiver_matchup_and_expanded_coverage_cohort", "status": "completed", "category": "completed_code"},
        {"component": "2023_receiver_target_choice", "status": "completed_conditional_on_included_tracking", "category": "completed_code"},
        {"component": "film_review", "status": "excluded_by_user", "category": "out_of_scope"},
    ]
    components += [{"component": k, "status": v, "category": "unsupported_inference_with_current_data"}
                   for k, v in current["blocked_components"].items()]
    supporting = []
    for file in SUPPORTING_TABLES:
        relative = "data/processed/"+file
        table = pd.read_csv(PROJECT/relative)
        supporting.append({"source_file": relative, "rows": len(table), "columns": json.dumps(list(table.columns))})
        source_paths.append(relative)
    exports = {"all_results.csv": ledger, "key_results.csv": keys, "sample_support.csv": support,
        "component_status.csv": pd.DataFrame(components), "independent_checks.csv": checks,
        "source_integrity.csv": integrity, "result_catalog.csv": pd.DataFrame(catalog),
        "supporting_table_catalog.csv": pd.DataFrame(supporting)}
    for name, frame in exports.items():
        frame.to_csv(OUTPUT/name, index=False)
    from study_figures import build as build_figures
    figure_overview = build_figures(OUTPUT)
    source_paths += figure_overview["source_files"]
    notebook = write_notebook(figure_overview["figures"])
    manifest = {"status": {"feasible_quantitative_analyses": "completed",
            "film_review_required": False, "tests_passed": test_count,
            "inferential_tables": len(catalog), "result_rows": len(ledger),
            "supporting_source_tables": len(supporting),
            "overview_figures": len(figure_overview["figures"]),
            "independent_numeric_checks": len(checks), "verified_hash_records": len(integrity),
            "unique_verified_dependencies": integrity.dependency.nunique(),
            "new_model_fits_in_assembly": 0},
        "limits": ["Completion refers to the feasible quantitative scope, not identification of every original thesis claim.",
            "No pooled cross-season coefficient, causal QB-fault allocation, universal absence-of-effect claim or final true-ability ranking.",
            "Repeated cohorts and alternative references are correlated analyses, not independent replications.",
            "Original period-normalized and later independent-period weighting protocols retain their different intervals.",
            "Intervals condition on source support and stated procedures; positive game weights cannot generate unseen INT events.",
            "Recorded assignment agreement does not establish verified responsibility or 2023 transfer suitability.",
            "The key-results table is a navigation view; all specified methods and sensitivities remain in the full ledger."],
        "metadata_files_checked": dependencies,
        "source_hashes": {p: digest(PROJECT/p) for p in sorted(set(source_paths+dependencies+[
            "scripts/study_release.py", "scripts/study_figures.py", "scripts/run_complete_study.py", "data/processed/study_scope.json"]))},
        "output_hashes": {str((OUTPUT/p).relative_to(PROJECT)): digest(OUTPUT/p) for p in exports} |
            {p: digest(PROJECT/p) for p in figure_overview["artifacts"]},
        "figure_overview": figure_overview["figures"], "figure_pdf": figure_overview["pdf"],
        "archive": "reports/numerical_study.zip", "notebook": str(notebook.relative_to(PROJECT))}
    (OUTPUT/"manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    archive_paths = source_paths+dependencies+[str(p.relative_to(PROJECT)) for p in OUTPUT.iterdir() if p.is_file()]
    archive_paths += ["data/processed/study_scope.json",
        "data/processed/assignment_final_validation_2022/frozen_protocol.json",
        "data/references/coverage_avoidance_sources.json"]
    archive_paths += [str(notebook.relative_to(PROJECT))]
    archive_paths += figure_overview["artifacts"]
    write_archive(PROJECT/"reports/numerical_study.zip", PROJECT, archive_paths)
    return manifest
