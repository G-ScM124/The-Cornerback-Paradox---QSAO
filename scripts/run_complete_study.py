"""Test, audit and assemble every completed quantitative study branch.

    .venv/bin/python scripts/run_complete_study.py

The default verifies saved estimates without refitting or opening the final set
for a new model. --recompute-supported refits the existing supported extensions
against local source snapshots, then reassembles. It never tunes the frozen
assignment model, collects new data, runs film review or changes old cohorts.
Historical pilot/season analyses retain their own reproduction entry points.
"""

import argparse
import json
import os
import subprocess
import sys
import unittest

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

from validate_assignment_rules import PROJECT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recompute-supported", action="store_true",
        help="Refit supported extensions with their unchanged settings; potentially slow")
    args = parser.parse_args()
    print("[1/4] Loading and running the study tests...", flush=True)
    suite = unittest.defaultTestLoader.discover(str(PROJECT/"tests"))
    count = suite.countTestCases()
    if not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful():
        raise SystemExit(1)
    if args.recompute_supported:
        for script in ["run_study.py", "run_sample_extension.py"]:
            subprocess.run([sys.executable, str(PROJECT/"scripts"/script)], cwd=PROJECT, check=True)
    print("[2/4] Verifying saved inputs, models and numerical calculations...", flush=True)
    from run_study import verify_prepared, verify_existing
    from run_sample_extension import verify_extension
    from study_outputs import verify_predictions, verify_weighted_calculations
    from study_release import assemble
    verify_existing()
    verify_prepared()
    verify_extension("study_receiver_context_2022", 1000)
    verify_extension("study_target_choice_2023", 200)
    verify_predictions(PROJECT/"data/processed/study_completion_2022")
    verify_weighted_calculations(PROJECT/"data/processed/study_completion_2022")
    # Verify the completed final assessment; no refit or new final-set selection.
    print("[3/4] Verifying the frozen assignment assessment...", flush=True)
    from assignment_final_validation import protocol
    protocol()
    print("[4/4] Auditing source hashes and exporting the numerical study...", flush=True)
    manifest = assemble(count)
    print("Study verification and export complete.", flush=True)
    print(json.dumps(manifest["status"], indent=2))
    print("Notebook: notebooks/15_complete_numerical_study.ipynb")
    print("Numerical package: reports/numerical_study.zip")


if __name__ == "__main__":
    main()
