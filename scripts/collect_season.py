"""Archive, validate and build an additional season without replacing frozen 2025 data.

Online:  uv run python scripts/collect_season.py --season 2024
Offline: uv run python scripts/collect_season.py --season 2026 --source-dir /path/to/files

Offline files: defense_2026.parquet, weekly_rosters_2026.parquet,
snap_counts_2026.parquet (or their original nflverse filenames).
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import urllib.error
import urllib.request

import pandas as pd

from season_data import build_season

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://github.com/nflverse/nflverse-data/releases/download"


def source_paths(season):
    return {
        "defense": f"pfr_advstats/advstats_week_def_{season}.parquet",
        "weekly_rosters": f"weekly_rosters/roster_weekly_{season}.parquet",
        "snap_counts": f"snap_counts/snap_counts_{season}.parquet",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--season", type=int, required=True)
    parser.add_argument("--source-dir", type=Path, help="Import already downloaded source files")
    args = parser.parse_args()
    if args.season == 2025:
        parser.error("Use build_data.py to reproduce the protected 2025 baseline; this collector cannot replace it.")
    if args.season < 2018:
        parser.error("The advanced-stat collection requires a season from 2018 onwards.")

    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%S%fZ")
    archive = ROOT / "data" / "raw" / str(args.season) / stamp
    archive.mkdir(parents=True, exist_ok=False)
    manifest = {
        "season": args.season, "collected_at_utc": now.isoformat(),
        "collection_method": "local_import" if args.source_dir else "direct_https",
        "datasets": {},
    }
    frames = {}
    try:
        for name, remote in source_paths(args.season).items():
            dest = archive / f"{name}_{args.season}.parquet"
            url = f"{BASE}/{remote}"
            entry = {"file": dest.name, "url": url}
            if args.source_dir:
                candidates = [args.source_dir / dest.name, args.source_dir / Path(remote).name]
                source = next((p for p in candidates if p.is_file()), None)
                if source is None:
                    raise FileNotFoundError(f"Missing {dest.name} in {args.source_dir}")
                shutil.copyfile(source, dest)
                entry["imported_from"] = str(source.resolve())
                # This is an import timestamp, not a claim about original retrieval time.
            else:
                print(f"Downloading {url}", flush=True)
                request = urllib.request.Request(url, headers={"User-Agent": "cornerback-paradox/0.1"})
                with urllib.request.urlopen(request, timeout=30) as response:
                    dest.write_bytes(response.read())
                    entry["http_last_modified"] = response.headers.get("Last-Modified")
                    entry["http_etag"] = response.headers.get("ETag")
            frame = pd.read_parquet(dest)
            if frame.empty:
                raise ValueError(f"Empty source: {name}")
            frames[name] = frame
            entry.update(rows=len(frame), columns=len(frame.columns),
                         sha256=hashlib.sha256(dest.read_bytes()).hexdigest())
            manifest["datasets"][name] = entry

        # New source problems halt publication rather than filling or discarding them.
        games, totals, coverage = build_season(
            frames["defense"], frames["weekly_rosters"], frames["snap_counts"], args.season,
        )
    except Exception as exc:
        manifest.update(status="failed", error=f"{type(exc).__name__}: {exc}")
        (archive / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        raise SystemExit(
            f"Season {args.season} was not published: {exc}\n"
            f"Attempt recorded in {archive / 'manifest.json'}\n"
            "If network access is unavailable, download the three source files and use --source-dir."
        ) from exc

    manifest["status"] = "validated"
    (archive / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    # Preserve every validated build before updating the notebook's current-season files.
    games.to_parquet(archive / f"cb_game_{args.season}.parquet", index=False)
    totals.to_parquet(archive / f"cb_season_{args.season}.parquet", index=False)
    coverage.update(source_manifest=str((archive / "manifest.json").relative_to(ROOT)),
                    collected_at_utc=now.isoformat())
    (archive / "coverage.json").write_text(json.dumps(coverage, indent=2) + "\n")
    processed = ROOT / "data" / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    for filename in [f"cb_game_{args.season}.parquet", f"cb_season_{args.season}.parquet"]:
        temporary = processed / f".{filename}.tmp"
        shutil.copyfile(archive / filename, temporary)
        temporary.replace(processed / filename)
    (processed / f"cb_coverage_{args.season}.json").write_text(json.dumps(coverage, indent=2) + "\n")
    print(f"Validated {args.season}: {len(games):,} player-games; {len(totals):,} players")
    print(f"Observed weeks: {coverage['week_min']}–{coverage['week_max']}")
    print(f"Source games without CB observations: {len(coverage['source_games_without_cb'])}")
    print(f"Archived sources: {archive}")
    print("Rerun notebooks/01_data_exploration.ipynb to include the new season.")


if __name__ == "__main__":
    main()
