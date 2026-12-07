"""Archived optional film-review workflow; excluded from the current study.

    OPENBLAS_NUM_THREADS=1 .venv/bin/python scripts/run_assignment_review.py

Completed review CSVs belong in data/staging/assignment_blind_review_2022/
completed_reviews/. Empty templates never become independent film evidence.
"""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

from prepare_assignment_blind_review import PROJECT, PUBLIC, STAGE, build
from score_assignment_blind_review import run as score


def package_for_reviewers():
    # Explicit whitelist excludes the analyst key, reviews and raw coordinates.
    import pandas as pd
    cases = pd.read_csv(PUBLIC/"cases.csv")
    names = ["index.html", "cases.csv", "offensive_players.csv", "reviewer_A.csv", "reviewer_B.csv"]
    paths = [PUBLIC/name for name in names]
    paths += [PUBLIC/f"plots/{case}.png" for case in cases.case_id if (PUBLIC/f"plots/{case}.png").exists()]
    output = PUBLIC.parent/"reviewer_packet.zip"
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, arcname=str(path.relative_to(PUBLIC)))
    return output


def analyst_notebook():
    def cell(source, kind="code", i=0):
        result = {"cell_type": kind, "id": f"blind-review-{i:03d}", "metadata": {}, "source": source.splitlines(keepends=True)}
        if kind == "code":
            result.update(execution_count=None, outputs=[])
        return result
    contents = [
        ("markdown", "# Analyst assignment-review checkpoint\n\nKeep this notebook separate from blinded reviewers. The reviewer packet hides source/model labels. Empty reviews supply no validation evidence.\n"),
        ("code", '''from pathlib import Path
import json
import pandas as pd
from IPython.display import display
PROJECT = Path.cwd() if (Path.cwd()/"pyproject.toml").exists() else Path.cwd().parent
STAGE = PROJECT/"data/staging/assignment_blind_review_2022"
manifest = json.loads((STAGE/"manifest.json").read_text())
status = json.loads((STAGE/"analysis/review_status.json").read_text())
display(pd.Series(status, dtype="object").to_frame("status"))
'''),
        ("code", 'display(pd.read_csv(STAGE/"sampling_strata.csv"))\n'),
        ("code", 'display(pd.read_csv(STAGE/"analysis/responsibility_resolution_counts.csv"))\n'),
        ("code", 'display(pd.read_csv(STAGE/"analysis/conditional_review_metrics.csv"))\n'),
        ("code", 'display(pd.read_csv(STAGE/"analysis/cases_needing_adjudication.csv"))\n'),
        ("markdown", "Metrics condition on independent film judgments with gradable responsibility. Shared, zone-only or unclear decisions do not create a fabricated primary receiver. Conditional game-weight bands omit some sampling-design and reviewer uncertainty. Source labels and reserved final-test scores remain unchanged.\n"),
    ]
    notebook = {"cells": [cell(text, kind, i) for i, (kind, text) in enumerate(contents)],
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                     "language_info": {"name": "python", "version": "3.12"}}, "nbformat": 4, "nbformat_minor": 5}
    (PROJECT/"notebooks/13_assignment_blind_review.ipynb").write_text(json.dumps(notebook, indent=1)+"\n")


def main():
    print(json.dumps({"status": "excluded_from_current_study", "film_review_required": False,
        "replacement": ".venv/bin/python scripts/run_quantitative_assignment.py",
        "note": "Archived packet and helper functions are retained; no film work or reviewer input is required."}, indent=2))


if __name__ == "__main__":
    main()
