"""Close assignment validation quantitatively; film review is not in scope.

    OPENBLAS_NUM_THREADS=1 .venv/bin/python scripts/run_quantitative_assignment.py

The frozen model is evaluated once on the reserved reference labels. Later runs
verify saved output hashes, without refitting or selecting a new candidate.
"""

import json
import os
import subprocess
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

from assignment_final_validation import PROJECT, OUTPUT, run


def set_quantitative_scope():
    scope = {"study_type": "quantitative_observational", "film_review": "excluded_by_user",
        "film_review_required": False, "validation_reference": "provider-recorded assignments and held-out games",
        "interpretation": "Recorded-label agreement and distance preservation; not independently verified football responsibility",
        "manual_review_packet": "archived_optional_artifact_not_a_required_phase"}
    path = PROJECT/"data/processed/study_scope.json"
    path.write_text(json.dumps(scope, indent=2)+"\n")
    old_status = PROJECT/"data/staging/assignment_blind_review_2022/analysis/review_status.json"
    if old_status.exists():
        previous = json.loads(old_status.read_text())
        previous.update(status="excluded_from_current_study_by_user", film_review_required=False)
        old_status.write_text(json.dumps(previous, indent=2)+"\n")
    return scope


def main():
    set_quantitative_scope()
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=PROJECT, check=True)
    metadata = run()
    from study_outputs import assemble
    from run_study import write_notebook
    assemble()
    write_notebook()
    summary = {"film_review_required": False, **metadata["scope"], "outputs": str(OUTPUT),
               "notebook": "notebooks/14_quantitative_assignment_validation.ipynb"}
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
