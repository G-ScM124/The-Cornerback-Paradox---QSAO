"""Run tests and public artifact checks without requiring third-party datasets.

    python scripts/run_checks.py
    python scripts/run_checks.py --with-local-data

The default excludes the ten frozen-source integration tests in
test_season_data.py. They remain mandatory in the full run_complete_study.py
workflow and can be requested here when those source fixtures are available.
"""

import argparse
import json
import os
from pathlib import Path
import sys
import unittest

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
PROJECT = Path(__file__).resolve().parents[1]
LOCAL_FIXTURES = ["data/snapshots/defense_2025.parquet", "data/raw/weekly_rosters_2025.parquet",
    "data/raw/snap_counts_2025.parquet", "data/processed/cb_game_2025.parquet",
    "data/processed/cb_season_2025.parquet"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-local-data", action="store_true")
    args = parser.parse_args()
    if args.with_local_data:
        missing = [p for p in LOCAL_FIXTURES if not (PROJECT/p).is_file()]
        if missing:
            parser.error("Local integration fixtures are unavailable: "+", ".join(missing))
    print("Loading tests...", flush=True)
    tests = PROJECT/"tests"
    sys.path.insert(0, str(tests))
    suite = unittest.TestSuite()
    for path in sorted(tests.glob("test_*.py")):
        if path.name == "test_season_data.py" and not args.with_local_data:
            continue
        suite.addTests(unittest.defaultTestLoader.loadTestsFromName(path.stem))
    count = suite.countTestCases()
    if not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful():
        raise SystemExit(1)
    from check_public_results import check
    print(json.dumps({"tests_passed": count,
        "frozen_source_integration_module_included": args.with_local_data,
        "public_results": check()}, indent=2), flush=True)


if __name__ == "__main__":
    main()
