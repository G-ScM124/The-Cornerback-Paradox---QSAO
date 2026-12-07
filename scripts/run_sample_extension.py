"""Larger-sample and receiver-matchup extensions; preserve existing core results.

Run: OPENBLAS_NUM_THREADS=1 .venv/bin/python scripts/run_sample_extension.py
Use --assemble-only to verify saved extension outputs and rebuild the notebook.
"""

import argparse
from hashlib import sha256
import json
import os
import subprocess
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

from study_receiver_context import run as run_receiver_context
from study_target_choice_2023 import run as run_target_choice, fingerprint
from validate_assignment_rules import PROJECT


REFERENCES = [
    {"id": "kaye_mccreery_2021", "authors": ["Matt Kaye", "Hugh McCreery"],
     "title": "NFL Big Data Bowl 2021 submission: target deterrence and pass defense",
     "url": "https://hjmbigdatabowl.github.io/bdb2021/articles/submission.html",
     "kind": "Authors' competition research and code", "season": 2018,
     "supports": "A prior framework models receiver target probabilities and distinguishes positioning-related target changes from deterrence. It directly motivates evaluating untargeted opportunities.",
     "does_not_establish": "Its nearest-defender credit heuristic is not independently verified responsibility. It does not establish a universal causal rule that a better CB receives fewer targets or validate our specific coverage measure."},
    {"id": "pff_2024", "authors": ["PFF"],
     "title": "Advanced Coverage Grade: How PFF's new metric highlights the NFL's best coverage players",
     "url": "https://www.pff.com/news/nfl-advanced-coverage-grade", "kind": "Provider methodology and internal empirical evaluation",
     "supports": "PFF explains that stronger receiver assignments can bring more targets, and that targeted reps select a defender's worse coverage. Its all-coverage method accounts for assignment difficulty and incorporates untargeted plays.",
     "does_not_establish": "Its proprietary charting and grades are not our public tracking distances. The article cannot supply missing responsibility labels or prove our own avoidance relationship."},
    {"id": "hu_et_al_2023", "authors": ["Sarah Hu", "Zach Bradlow", "Zach Drapkin", "Ryan Gross"],
     "title": "Grading NFL Defenders in Coverage Using Player Tracking Data: A Target-Agnostic Evaluation Method for Cornerbacks & Wide Receivers",
     "url": "https://analytics.wharton.upenn.edu/wp-content/uploads/2023/02/Grading-NFL-Defenders-in-Coverage-Using-Player-Tracking-Data.pdf",
     "kind": "Authors' research presentation",
     "supports": "Target-agnostic route evaluation and separate receiver/CB ratings provide precedent for evaluating matchups beyond raw separation or targeted outcomes.",
     "does_not_establish": "The presentation is not a causal estimate of target avoidance or a validation of our responsibility labels."},
    {"id": "song_et_al_2026", "authors": ["Kevin Song", "Evan Diewald", "Ornob Siddiquee", "Chris Boomhower", "Keegan Abdoo", "Mike Band", "Amy Lee"],
     "title": "Decoding Defensive Coverage Responsibilities in American Football Using Factorized Attention Based Transformer Models",
     "url": "https://arxiv.org/abs/2603.25901", "kind": "NFL/AWS research preprint",
     "supports": "Responsibility inference uses multi-agent trajectories and separately annotated matchups, assignments, and target defenders.",
     "does_not_establish": "Its 2020–2024 NGS/PFF training and testing sources are not established as freely accessible project data. Its reported accuracy does not validate our model."},
]


def verify_extension(name, draws):
    path = PROJECT/f"data/processed/{name}/metadata.json"
    metadata = json.loads(path.read_text())
    if metadata["draws"] != draws or metadata["seed"] != 42:
        raise ValueError(f"Cached extension settings differ: {name}")
    for relative, expected in metadata["source_hashes"].items():
        if fingerprint(PROJECT/relative) != expected:
            raise ValueError(f"Changed extension source: {relative}")
    if name == "study_target_choice_2023":
        prepared = json.loads((path.parent/"preparation_metadata.json").read_text())
        for group in ["preparation_sources", "raw_input_hashes"]:
            for relative, expected in prepared[group].items():
                if fingerprint(PROJECT/relative) != expected:
                    raise ValueError(f"Changed receiver-choice input: {relative}")
    return metadata


def assemble(coverage_draws=1000, choice_draws=200):
    receiver = verify_extension("study_receiver_context_2022", coverage_draws)
    choice = verify_extension("study_target_choice_2023", choice_draws)
    directory = PROJECT/"data/references"
    directory.mkdir(parents=True, exist_ok=True)
    bibliography = {"sources": REFERENCES, "claim_boundary":
        "Literature motivates the avoidance mechanism; external findings are not substituted for an unidentified effect in our CB sample.",
        "candidate_sources_not_added": [{"url": "https://github.com/shaque32/RavensBeyondReceivingYards",
            "reason": "README describes closest-CB mean-distance matchups and inferred man coverage. This is not a new independently charted matchup season."}]}
    (directory/"coverage_avoidance_sources.json").write_text(json.dumps(bibliography, indent=2)+"\n")
    cells = []
    def add(source, kind="code"):
        c = {"cell_type": kind, "metadata": {}, "id": f"sample-extension-{len(cells):03d}", "source": source.splitlines(keepends=True)}
        if kind == "code":
            c.update(execution_count=None, outputs=[])
        cells.append(c)
    add("# Receiver context, expanded CB support and 2023 target choice\n\nDistinct analysis units and seasons remain separate.\n", "markdown")
    add('''from pathlib import Path
import json
import pandas as pd
from IPython.display import display, Image
PROJECT = Path.cwd() if (Path.cwd()/"pyproject.toml").exists() else Path.cwd().parent
RECEIVER = PROJECT/"data/processed/study_receiver_context_2022"
CHOICE = PROJECT/"data/processed/study_target_choice_2023"
''')
    add("## Prior research and claim boundaries\n", "markdown")
    for ref in REFERENCES:
        add(f"[{ref['title']}]({ref['url']})\n\n{ref['supports']}\n\nLimit: {ref['does_not_establish']}\n", "markdown")
    for label, file in [("Expanded 2022 support: existing cohort retained", "expanded_cohort_support.csv"),
                        ("All fixed cohort comparisons and paired changes", "expanded_cohort_associations.csv"),
                        ("Receiver–CB matchup descriptions", "receiver_CB_matchup_context.csv"),
                        ("Receiver-context support", "receiver_context_support.csv"),
                        ("Raw, reference and adjusted positioning intervals", "coverage_context_intervals.csv")]:
        add(f"## {label}\n", "markdown")
        add(f'display(pd.read_csv(RECEIVER/"{file}"))\n')
    add('''matchups = pd.read_csv(RECEIVER/"receiver_CB_matchup_context.csv")
display(matchups.loc[matchups.assigned_receiver_name.str.contains("Tyreek Hill|Justin Jefferson|Davante Adams", case=False, na=False)])
print("2022 named receiver examples use 2022 context. JSN is not added to this season.")
display(Image(filename=str(PROJECT/"reports/figures/study_receiver_context_2022/matchup_reference.png")))
''')
    add("## Separate 2023 receiver-level openness analysis\n\nNo CB assignment or grade is created. Last-input geometry supports a conditional target-choice association.\n", "markdown")
    for file in ["period_support.csv", "target_choice_results.csv", "heldout_calibration.csv"]:
        add(f'print("{file}")\ndisplay(pd.read_csv(CHOICE/"{file}"))\n')
    add('display(Image(filename=str(PROJECT/"reports/figures/study_target_choice_2023/target_choice_calibration.png")))\n')
    notebook = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.12"}}, "nbformat": 4, "nbformat_minor": 5}
    path = PROJECT/"notebooks/12_receiver_context_and_target_choice.ipynb"
    path.write_text(json.dumps(notebook, indent=1)+"\n")
    manifest = {"coverage_2022_support": receiver["support"], "target_choice_2023_scope": choice["scope"],
        "independent_CB_tracking_replication_completed": False,
        "sources": "data/references/coverage_avoidance_sources.json",
        "code_hashes": {str(p.relative_to(PROJECT)): fingerprint(p) for p in [PROJECT/"scripts/run_sample_extension.py",
            PROJECT/"scripts/study_receiver_context.py", PROJECT/"scripts/study_target_choice_2023.py"]},
        "output_hashes": {str(p.relative_to(PROJECT)): fingerprint(p)
            for folder in [PROJECT/"data/processed/study_receiver_context_2022", PROJECT/"data/processed/study_target_choice_2023"]
            for p in sorted(folder.iterdir()) if p.is_file()}}
    (PROJECT/"data/processed/sample_extension_manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assemble-only", action="store_true")
    parser.add_argument("--coverage-draws", type=int, default=1000)
    parser.add_argument("--choice-draws", type=int, default=200)
    args = parser.parse_args()
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=PROJECT, check=True)
    if not args.assemble_only:
        run_receiver_context(args.coverage_draws)
        run_target_choice(args.choice_draws)
    assemble(args.coverage_draws, args.choice_draws)
    print("Sample extension complete: notebooks/12_receiver_context_and_target_choice.ipynb")


if __name__ == "__main__":
    main()
