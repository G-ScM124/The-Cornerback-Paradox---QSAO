
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
import hashlib
import json

import nflreadpy as nfl
import polars as pl

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

SOURCES = {
    "weekly_rosters_2025": (
        "nflreadpy.load_rosters_weekly(seasons=[2025])",
        lambda: nfl.load_rosters_weekly(seasons=[2025]),
    ),
    "snap_counts_2025": (
        "nflreadpy.load_snap_counts(seasons=[2025])",
        lambda: nfl.load_snap_counts(seasons=[2025]),
    ),
    "players_reference": (
        "nflreadpy.load_players()",
        lambda: nfl.load_players(),
    ),
}


def file_hash(path):
    digest = hashlib.sha256()

    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)

    return digest.hexdigest()


def main():
    manifest = {
        "collected_at_utc": datetime.now(timezone.utc).isoformat(),
        "nflreadpy_version": version("nflreadpy"),
        "season": 2025,
        "datasets": {},
    }

    for name, (loader_name, loader) in SOURCES.items():
        path = RAW / f"{name}.parquet"

        if path.exists():
            print(f"Already archived: {path.name}")
            df = pl.read_parquet(path)
        else:
            print(f"Collecting: {name}", flush=True)
            df = loader()

            assert isinstance(df, pl.DataFrame)
            assert not df.is_empty(), f"Empty dataset: {name}"

            # Don't modify or filter the source observations.
            df.write_parquet(path)

        manifest["datasets"][name] = {
            "file": path.name,
            "loader": loader_name,
            "rows": df.height,
            "columns": df.width,
            "sha256": file_hash(path),
        }

        print(f"  {df.height:,} rows | {df.width} columns")

    manifest_path = RAW / "source_manifest.json"
    if manifest_path.exists():
        raise FileExistsError(
            f"Manifest already exists: {manifest_path}"
        )

    manifest_path.write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8",
    )

    print("\nSource archive complete.")
    print("Manifest:", manifest_path)


if __name__ == "__main__":
    main()
