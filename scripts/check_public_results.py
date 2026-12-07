"""Verify the published numerical artifacts using only the Python standard library.

This validates published bytes and result identities. Reproducing the estimates
or checking the original input data requires the separate full local pipeline.
"""

import ast
from base64 import b64decode
import csv
from hashlib import sha256
import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]


def safe_path(root, relative):
    path = (root/relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"Artifact outside project: {relative}")
    return path


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def csv_rows(path):
    with path.open(newline="") as source:
        return list(csv.DictReader(source))


def check(root=PROJECT):
    out = root/"data/processed/numerical_study"
    manifest = json.loads((out/"manifest.json").read_text())
    verified = 0
    for relative, expected in manifest["output_hashes"].items():
        if digest(safe_path(root, relative)) != expected:
            raise ValueError(f"Published artifact changed: {relative}")
        verified += 1
    # Original raw-source paths deliberately are not prerequisites for this mode.
    code_hashes = {p: h for p, h in manifest["source_hashes"].items() if p.startswith("scripts/")}
    integrity_file = out/"source_integrity.csv"
    if integrity_file.exists():
        for row in csv_rows(integrity_file):
            if row["dependency"].startswith("scripts/"):
                previous = code_hashes.setdefault(row["dependency"], row["sha256"])
                if previous != row["sha256"]:
                    raise ValueError(f"Inconsistent code fingerprints: {row['dependency']}")
    for relative, expected in code_hashes.items():
        if digest(safe_path(root, relative)) != expected:
            raise ValueError(f"Recorded analytical code changed: {relative}")
    results, keys = [csv_rows(out/name) for name in ["all_results.csv", "key_results.csv"]]
    ids = [r["result_id"] for r in results]
    if len(ids) != len(set(ids)) or len(results) != manifest["status"]["result_rows"]:
        raise ValueError("Public result identities or row counts changed")
    by_id = {r["result_id"]: r for r in results}
    for key in keys:
        if key["result_id"] not in by_id:
            raise ValueError("Key result absent from the complete ledger")
        original = by_id[key["result_id"]]
        if any(key[name] != original[name] for name in original):
            raise ValueError("Key result differs from the complete ledger")
    notebook = json.loads((root/"notebooks/15_complete_numerical_study.ipynb").read_text())
    previews = []
    code_cells = 0
    for cell in notebook["cells"]:
        if cell["cell_type"] != "code":
            continue
        code_cells += 1
        ast.parse("".join(cell["source"]))
        for output in cell["outputs"]:
            if output["output_type"] == "error":
                raise ValueError("Public notebook contains an execution error")
            encoded = output.get("data", {}).get("image/png")
            if encoded:
                previews.append(sha256(b64decode(encoded, validate=True)).hexdigest())
    figures = manifest["figure_overview"]
    expected_previews = [digest(safe_path(root, f["png"])) for f in figures]
    if sorted(previews) != sorted(expected_previews) or len(figures) != manifest["status"]["overview_figures"]:
        raise ValueError("Embedded notebook charts do not match the exported figures")
    return {"published_artifact_hashes": verified, "analytical_code_hashes": len(code_hashes),
        "result_rows": len(results), "key_results": len(keys), "chart_previews": len(previews),
        "notebook_code_cells": code_cells, "raw_source_data_checked": False,
        "mode": "public_artifact_verification_not_raw_data_reproduction"}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
