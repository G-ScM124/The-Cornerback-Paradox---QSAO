"""Create a local public-repository candidate; never initialize or push a repo.

The archive includes source, aggregate results and current figures. Older
notebooks are copied with outputs cleared; their local originals are untouched.
Raw/staging/snapshot data, credentials, Git history and review packets are absent.
"""

import argparse
import json
from pathlib import Path
import zipfile

PROJECT = Path(__file__).resolve().parents[1]
ROOT_FILES = ["README.md", "LICENSE", "THIRD_PARTY_NOTICES.md", ".gitignore",
              "pyproject.toml", "uv.lock", "environment.yml"]
RESULT_FILES = ["all_results.csv", "key_results.csv", "sample_support.csv", "component_status.csv",
    "independent_checks.csv", "source_integrity.csv", "result_catalog.csv", "supporting_table_catalog.csv",
    "chart_data.csv", "figure_catalog.json", "manifest.json"]


def public_files(root):
    files = {root/p for p in ROOT_FILES}
    for directory, pattern in [("scripts", "*.py"), ("tests", "test_*.py"), ("docs", "*.md"),
                               (".github/workflows", "*.yml")]:
        files.update((root/directory).glob(pattern))
    files.update((root/"notebooks").glob("*.ipynb"))
    files.discard(root/"notebooks/13_assignment_blind_review.ipynb")
    files.update((root/"notebooks/preparation").glob("*.ipynb"))
    files.add(root/"data/README.md")
    files.add(root/"data/references/coverage_avoidance_sources.json")
    files.update(root/"data/processed/numerical_study"/p for p in RESULT_FILES)
    figure_dir = root/"reports/figures/numerical_study"
    files.update(figure_dir.glob("*.png"))
    files.update(figure_dir.glob("*.svg"))
    files.add(figure_dir/"study_overview.pdf")
    return sorted(str(p.relative_to(root)) for p in files)


def public_bytes(root, relative):
    path = root/relative
    if path.is_symlink():
        raise ValueError(f"Public candidate contains a symlink: {relative}")
    content = path.read_bytes()
    if path.suffix == ".ipynb" and path.name != "15_complete_numerical_study.ipynb":
        notebook = json.loads(content)
        for cell in notebook["cells"]:
            if cell["cell_type"] == "code":
                cell["outputs"] = []
                cell["execution_count"] = None
        content = (json.dumps(notebook, indent=1)+"\n").encode()
    if len(content) > 10*1024*1024:
        raise ValueError(f"Unexpected large public file: {relative}")
    return content


def build(root=PROJECT, destination=None):
    from check_public_results import check
    verification = check(root)
    destination = destination or root/"reports/github_handoff.zip"
    files = public_files(root)
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for relative in files:
            info = zipfile.ZipInfo(relative, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, public_bytes(root, relative))
    return {"status": "local_candidate_pending_owner_and_project_manager_review",
        "files": len(files), "archive_bytes": destination.stat().st_size,
        "archive": str(destination), "verification": verification,
        "git_history_included": False, "source_datasets_included": False, "published": False}


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(build(), indent=2))


if __name__ == "__main__":
    main()
