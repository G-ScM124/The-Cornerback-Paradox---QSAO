
"""Reproduce and validate the 2025 cornerback datasets."""

from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"

STAGES = [
    "rebuild_joins.py",
    "rebuild_from_snapshot.py",
]

def main():
    for script in STAGES:
        print(f"\n=== Running {script} ===", flush=True)

        subprocess.run(
            [sys.executable, str(SCRIPTS / script)],
            cwd=ROOT,
            check=True,
        )

    print("\nData pipeline completed successfully.")
    print("Validated candidate outputs: data/staging/")
    print("Existing processed datasets remain unchanged.")

if __name__ == "__main__":
    main()
