"""Run the original-plan completion suite against the existing source snapshot.

    OPENBLAS_NUM_THREADS=1 .venv/bin/python scripts/run_study.py

Existing branches retain their independently reproducible scripts/notebooks;
their checked outputs are carried into the combined numerical ledger. This
runner writes only new study_completion_2022 outputs and a new notebook.
"""

import argparse
from hashlib import sha256
import json
import os
import subprocess
import sys

# Set before importing numerical libraries. User-specified settings take priority.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

from prepare_study_inputs import prepare
from study_config import DRAWS, MODEL_DRAWS, SEED
from study_positioning import run as run_positioning
from study_contextual import run as run_contextual
from study_coverage_sensitivity import run as run_coverage_sensitivity
from study_outputs import assemble
from study_provenance import verify_fingerprint
from study_selection import run as run_selection
from validate_assignment_rules import PROJECT


def verify_prepared():
    path = PROJECT/"data/staging/study_completion_2022/metadata.json"
    metadata = json.loads(path.read_text())
    for group in ["source_hashes", "output_hashes"]:
        for relative, expected in metadata[group].items():
            actual = sha256((PROJECT/relative).read_bytes()).hexdigest()
            if actual != expected:
                raise ValueError(f"Changed prepared dependency: {relative}")


def verify_existing():
    # Do not rewrite existing docs/notebooks just to consolidate their results.
    for name in ["cb_route_comparison_uncertainty_2022_metadata.json",
                 "cb_coverage_period_uncertainty_2025_metadata.json",
                 "cb_coverage_depth_sensitivity_2025_metadata.json",
                 "cb_coverage_replication_uncertainty_2024_metadata.json",
                 "cb_coverage_validation_uncertainty_2022_metadata.json",
                 "passer_temporal_validation_2023_metadata.json"]:
        metadata = json.loads((PROJECT/"data/processed"/name).read_text())
        for group in ["source_hashes", "output_hashes"]:
            for relative, expected in metadata.get(group, {}).items():
                if sha256((PROJECT/relative).read_bytes()).hexdigest() != expected:
                    raise ValueError(f"Changed existing analysis dependency: {relative}")


def write_notebook():
    def cell(source, kind="code"):
        result = {"cell_type": kind, "metadata": {}, "source": source.splitlines(keepends=True)}
        if kind == "code":
            result.update(execution_count=None, outputs=[])
        return result
    setup = '''from pathlib import Path
import json
import pandas as pd
from IPython.display import display, Image
PROJECT = Path.cwd() if (Path.cwd() / "pyproject.toml").exists() else Path.cwd().parent
OUT = PROJECT / "data/processed/study_completion_2022"
DATA = PROJECT / "data/processed"
FIG = PROJECT / "reports/figures/study_completion_2022"
manifest = json.loads((OUT / "run_manifest.json").read_text())
display(pd.Series(manifest["components"], name="status").to_frame())
display(pd.Series(manifest["blocked_components"], name="data_barrier").to_frame())
'''
    cells = [cell("# Original-plan analysis completion\n\nRun `scripts/run_study.py` to reproduce the numerical suite. These cells load completed outputs.\n", "markdown"), cell(setup)]
    cells.extend([
        cell("## Existing study branches: retained results\n", "markdown"),
        cell('''existing_results = {}
for name in [
    "research_evidence_summary.csv",
    "cb_route_comparison_uncertainty_2022.csv",
    "cb_coverage_validation_uncertainty_2022.csv",
    "cb_coverage_period_uncertainty_2024.csv",
    "cb_coverage_depth_sensitivity_2024.csv",
    "cb_coverage_period_uncertainty_2025.csv",
    "cb_coverage_depth_sensitivity_2025.csv",
    "pooled_opportunity_uncertainty_2023.csv",
    "passer_temporal_validation_2023.csv",
]:
    existing_results[name] = pd.read_csv(DATA / name)
    print(name)
    display(existing_results[name])
'''),
        cell("## Charted context: distinct throw and assignment units\n", "markdown"),
        cell('''opportunities = pd.read_parquet(DATA / "interception_opportunities_2023.parquet")
print("2023 unique eligible throws; any defensive-position INT")
display(pd.crosstab(opportunities.charted_interception_worthy, opportunities.actual_interception))
bridge = pd.read_parquet(DATA / "cb_assigned_opportunity_records_2022.parquet")
print("2022 recorded CB-target assignments; specific CB credit; shared plays may repeat")
display(pd.crosstab(bridge.charted_interception_worthy, bridge.actual_CB_interception))
'''),
    ])
    for title, name in [
        ("Temporal INT, fixed tail, targeting and paired counts/rates", "positioning_associations.csv"),
        ("Matched held-out model losses and conditional refit uncertainty", "model_metrics.csv"),
        ("Contextual references: retain unsuccessful models", "model_reference_assessments.csv"),
        ("Paired loss changes between matched contextual specifications", "model_metrics_paired_model_contrasts.csv"),
        ("Paired association changes between matched contextual specifications", "contextual_associations_paired_model_contrasts.csv"),
        ("Raw and residual associations: distinct cohorts and outcome definitions", "contextual_associations.csv"),
        ("Probability calibration on held-out observations", "model_calibration.csv"),
        ("Positioning measurements with uncertainty", "positioning_measurement_intervals.csv"),
        ("Contextual measurements with uncertainty", "contextual_measurement_intervals.csv"),
        ("Extended positioning references: all fixed sensitivities", "extended_positioning_associations.csv"),
        ("Extended positioning reference predictive checks", "extended_positioning_metrics.csv"),
    ]:
        cells.extend([cell(f"## {title}\n", "markdown"), cell(f'display(pd.read_csv(OUT / "{name}"))\n')])
    for name in ["exposure_decomposition_by_cb.parquet", "contextual_by_cb.parquet"]:
        cells.append(cell(f'display(pd.read_parquet(OUT / "{name}"))\n'))
    for name in ["temporal_associations.png", "contextual_model_checks.png", "temporal_scatter.png"]:
        cells.append(cell(f'display(Image(filename=str(FIG / "{name}")))\n'))
    cells.extend([
        cell("## All-participation assignment audit and missing-target slope bounds\n", "markdown"),
        cell('''SELECTION = DATA/"study_selection_2022"
display(pd.read_csv(SELECTION/"participation_audit.csv"))
display(pd.read_csv(SELECTION/"targeting_slope_bounds.csv"))
'''),
    ])
    notebook = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.12"}}, "nbformat": 4, "nbformat_minor": 5}
    # Dedicated notebook only. Never overwrite the analyst's existing notebooks.
    for i, c in enumerate(cells):
        c["id"] = f"study-{i:03d}"
    destination = PROJECT/"notebooks/10_original_plan_completion.ipynb"
    destination.write_text(json.dumps(notebook, indent=1)+"\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse-prepared", action="store_true", help="Verify and reuse new input checkpoints")
    parser.add_argument("--reuse-positioning", action="store_true", help="Reuse completed positioning draws")
    parser.add_argument("--assemble-only", action="store_true", help="Verify and assemble already completed numerical outputs")
    parser.add_argument("--draws", type=int, default=DRAWS)
    parser.add_argument("--model-draws", type=int, default=MODEL_DRAWS)
    parser.add_argument("--skip-tests", action="store_true", help="Skip the test suite; data integrity checks still run")
    args = parser.parse_args()
    if min(args.draws, args.model_draws) < 2 or args.model_draws > args.draws:
        parser.error("Need at least two draws per procedure and model-draws <= draws")
    if not args.skip_tests:
        subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=PROJECT, check=True)
    verify_existing()
    if args.assemble_only or args.reuse_prepared:
        verify_prepared()
    else:
        prepare()
    output = PROJECT/"data/processed/study_completion_2022"
    if args.assemble_only or args.reuse_positioning:
        metadata = json.loads((output/"positioning_metadata.json").read_text())
        verify_fingerprint(metadata)
        if metadata["draws"] != args.draws or metadata["seed"] != SEED:
            raise ValueError("Reused positioning settings differ from requested run")
    else:
        run_positioning(args.draws)
    if args.assemble_only:
        metadata = json.loads((output/"contextual_metadata.json").read_text())
        verify_fingerprint(metadata)
        if metadata["model_draws"] != args.model_draws or metadata["seed"] != SEED:
            raise ValueError("Completed model settings differ from requested run")
        extended = json.loads((output/"extended_positioning_metadata.json").read_text())
        verify_fingerprint(extended)
        if extended["draws"] != args.model_draws or extended["seed"] != SEED:
            raise ValueError("Completed extended positioning settings differ from requested run")
    else:
        run_contextual(args.model_draws)
        run_coverage_sensitivity(args.model_draws)
    run_selection(args.draws)
    assemble()
    write_notebook()
    print(f"Completed numerical suite: {output}", flush=True)


if __name__ == "__main__":
    main()
