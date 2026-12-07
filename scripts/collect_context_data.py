"""Archive public football context and stage documented joins without CB attribution.

This is preparation only: it does not fit models, rank players, infer assignments,
or label an incomplete pass as CB-created. The tracking study still requires its
separately accessed Big Data Bowl files.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import urllib.request

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://github.com/nflverse/nflverse-data/releases/download"
PBP_COLUMNS = [
    "game_id", "old_game_id", "play_id", "season", "season_type", "week",
    "home_team", "away_team", "posteam", "defteam", "qtr", "down", "ydstogo",
    "yardline_100", "game_seconds_remaining", "pass_attempt", "complete_pass",
    "incomplete_pass", "interception", "sack", "qb_spike", "qb_hit",
    "passer_player_id", "passer_player_name", "receiver_player_id",
    "receiver_player_name", "interception_player_id", "interception_player_name",
    "air_yards", "yards_gained", "yards_after_catch", "pass_length", "pass_location",
    "play_type", "desc", "pass_touchdown", "epa", "cp", "cpoe",
]


def integer_key(values, name):
    number = pd.to_numeric(values, errors="raise")
    if number.isna().any() or not number.mod(1).eq(0).all():
        raise ValueError(f"Missing or non-integer {name}")
    return number.astype("int64")


def prepare_play_context(pbp, ftn, season, max_week=9):
    """Keep all PBP rows in the pilot window; missing charting remains missing."""
    required = set(PBP_COLUMNS)
    missing = sorted(required - set(pbp.columns))
    if missing:
        raise ValueError(f"PBP schema missing required fields: {missing}")
    selected = pbp.loc[
        pbp["season"].eq(season) & pbp["season_type"].eq("REG")
        & pbp["week"].between(1, max_week), PBP_COLUMNS
    ].copy()
    if selected.empty:
        raise ValueError("No play-by-play rows in the requested pilot window")
    selected["play_id"] = integer_key(selected["play_id"], "PBP play_id")
    selected["bdb_game_id"] = integer_key(selected["old_game_id"], "old_game_id").astype("string")
    keys = ["game_id", "play_id"]
    if selected.duplicated(keys).any():
        raise ValueError("Duplicate PBP game/play keys")

    charting = ftn.loc[ftn["season"].eq(season)].rename(columns={
        "nflverse_game_id": "game_id", "nflverse_play_id": "play_id",
    }).copy()
    charting["play_id"] = integer_key(charting["play_id"], "FTN play_id")
    if charting.duplicated(keys).any():
        raise ValueError("Duplicate FTN game/play keys; source review required")
    charting = charting.rename(columns={c: f"ftn_{c}" for c in charting if c not in keys})
    joined = selected.merge(charting, on=keys, how="left", validate="one_to_one", indicator="charting_join")
    if len(joined) != len(selected):
        raise ValueError("FTN join changed the PBP observation count")
    matched = joined["charting_join"].eq("both")
    if not joined.loc[matched, "ftn_season"].eq(season).all():
        raise ValueError("FTN season mismatch")
    if not joined.loc[matched, "week"].eq(joined.loc[matched, "ftn_week"]).all():
        raise ValueError("FTN week mismatch")
    joined["pbp_has_target_receiver"] = joined["receiver_player_id"].notna()
    joined["pbp_no_play_type"] = joined["play_type"].eq("no_play")
    joined["charted_context_available"] = matched
    audit = {
        "season": season, "week_min": int(joined["week"].min()),
        "week_max": int(joined["week"].max()), "rows": len(joined),
        "games": int(joined["game_id"].nunique()), "charting_matched_rows": int(matched.sum()),
        "charting_unmatched_rows": int((~matched).sum()),
        "rows_with_receiver_id": int(joined["pbp_has_target_receiver"].sum()),
        "schema": {c: str(t) for c, t in joined.dtypes.items()},
        "missing_counts": {c: int(n) for c, n in joined.isna().sum().items() if n},
        "limitations": [
            "All PBP rows in this window are retained; the analyst must define the target sample.",
            "FTN missing flags remain missing, not false.",
            "No assigned CB, measured separation, or CB-created incompletion is inferred.",
            "Receiver/player IDs are GSIS; BDB player IDs need a validated crosswalk.",
            "Source cp is an nflfastR completion-probability field, not estimated CB credit.",
        ],
    }
    return joined, audit


def download_one(item, archive, source_dir=None):
    name, path, attribution, license_name = item
    url = f"{BASE}/{path}"
    destination = archive / f"{name}.parquet"
    print(f"Collecting {name}", flush=True)
    digest = hashlib.sha256()
    size = 0
    last_modified = etag = None
    if source_dir is not None:
        source = source_dir / destination.name
        shutil.copyfile(source, destination)
        size = destination.stat().st_size
        with destination.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
    else:
        request = urllib.request.Request(url, headers={"User-Agent": "cornerback-paradox/0.1"})
        with urllib.request.urlopen(request, timeout=40) as response, destination.open("xb") as output:
            last_modified = response.headers.get("Last-Modified")
            etag = response.headers.get("ETag")
            while block := response.read(1024 * 1024):
                size += len(block)
                if size > 150 * 1024 * 1024:
                    raise ValueError(f"Unexpected source size exceeds 150 MiB: {name}")
                digest.update(block)
                output.write(block)
    frame = pd.read_parquet(destination)
    if frame.empty:
        raise ValueError(f"Empty source: {name}")
    return name, {
        "file": destination.name, "url": url, "sha256": digest.hexdigest(),
        "bytes": size, "rows": len(frame), "columns": len(frame.columns),
        "schema": {c: str(t) for c, t in frame.dtypes.items()},
        "http_last_modified": last_modified, "http_etag": etag,
        "attribution": attribution, "license": license_name,
        "collection_method": "local_import" if source_dir else "direct_https",
        "imported_from": str((source_dir / destination.name).resolve()) if source_dir else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seasons", type=int, nargs="+", default=[2022, 2025, 2026])
    parser.add_argument("--pbp-seasons", type=int, nargs="+", default=[2022])
    parser.add_argument("--max-week", type=int, default=9)
    parser.add_argument("--source-dir", type=Path, help="Reuse already archived public source files")
    parser.add_argument("--pointer-name", default="latest.json",
                        help="Pointer filename; use a separate name when collecting another season")
    args = parser.parse_args()
    if not 1 <= args.max_week <= 18:
        parser.error("--max-week must be 1–18")
    if not set(args.pbp_seasons).issubset(args.seasons):
        parser.error("Each PBP season also needs a matching FTN season")
    if Path(args.pointer_name).name != args.pointer_name or not args.pointer_name.endswith(".json"):
        parser.error("--pointer-name must be a JSON filename, without a directory path")
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%S%fZ")
    archive = ROOT / "data/raw/context" / stamp
    staging = ROOT / "data/staging/context" / stamp
    archive.mkdir(parents=True, exist_ok=False)
    manifest = {"collected_at_utc": now.isoformat(), "status": "collecting", "datasets": {}}
    items = [("ngs_receiving", "nextgen_stats/ngs_receiving.parquet", "NFL Next Gen Stats via nflverse", "CC-BY-4.0")]
    items += [(f"ftn_charting_{year}", f"ftn_charting/ftn_charting_{year}.parquet", "FTN Data via nflverse", "CC-BY-SA-4.0") for year in sorted(set(args.seasons))]
    items += [(f"pbp_{year}", f"pbp/play_by_play_{year}.parquet", "nflverse and nflfastR", "CC-BY-4.0") for year in sorted(set(args.pbp_seasons))]
    try:
        with ThreadPoolExecutor(max_workers=3) as pool:
            for name, entry in pool.map(lambda item: download_one(item, archive, args.source_dir), items):
                manifest["datasets"][name] = entry
        staging.mkdir(parents=True, exist_ok=False)
        ngs = pd.read_parquet(archive / "ngs_receiving.parquet")
        receiving = ngs.loc[ngs["season"].isin(args.seasons) & ngs["season_type"].eq("REG")].copy()
        receiving["aggregation_scope"] = receiving["week"].eq(0).map({True: "season_summary", False: "weekly_summary"})
        if receiving.duplicated(["season", "season_type", "week", "player_gsis_id", "team_abbr"]).any():
            raise ValueError("Duplicate receiver summary keys")
        receiving.to_parquet(staging / "receiver_summaries.parquet", index=False)
        reference_path = ROOT / "data/raw/players_reference.parquet"
        reference = pd.read_parquet(reference_path)
        crosswalk = reference.loc[reference["nfl_id"].notna(), ["nfl_id", "gsis_id", "pfr_id"]].drop_duplicates().copy()
        crosswalk["nfl_id"] = integer_key(crosswalk["nfl_id"], "reference nfl_id")
        if crosswalk["nfl_id"].duplicated().any():
            raise ValueError("Conflicting NFL player ID crosswalk")
        if crosswalk.loc[crosswalk["gsis_id"].notna(), "gsis_id"].duplicated().any():
            raise ValueError("Conflicting GSIS player ID crosswalk")
        crosswalk.to_parquet(staging / "player_id_crosswalk.parquet", index=False)
        manifest["local_dependencies"] = [{
            "file": str(reference_path.relative_to(ROOT)),
            "sha256": hashlib.sha256(reference_path.read_bytes()).hexdigest(),
            "crosswalk_rows": len(crosswalk),
            "note": "Identifier bridge only; the current reference position is not a historical CB classification.",
        }]
        summaries = []
        for year in sorted(set(args.pbp_seasons)):
            joined, audit = prepare_play_context(
                pd.read_parquet(archive / f"pbp_{year}.parquet"),
                pd.read_parquet(archive / f"ftn_charting_{year}.parquet"), year, args.max_week,
            )
            joined.to_parquet(staging / f"play_context_{year}.parquet", index=False)
            (staging / f"play_context_{year}_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
            summaries.append({k: audit[k] for k in ["season", "rows", "games", "charting_matched_rows", "charting_unmatched_rows"]})
        manifest.update(status="validated_context_only", staging_directory=str(staging.relative_to(ROOT)),
                        receiver_summary_rows=len(receiving), play_context_summaries=summaries)
    except Exception as exc:
        manifest.update(status="failed", error=f"{type(exc).__name__}: {exc}")
        raise
    finally:
        (archive / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (staging.parent / args.pointer_name).write_text(json.dumps({"source_manifest": str((archive / "manifest.json").relative_to(ROOT)), "staging_directory": str(staging.relative_to(ROOT))}, indent=2) + "\n")
    print(json.dumps(manifest["play_context_summaries"], indent=2))
    print(f"Receiver summary rows: {len(receiving):,}")
    print(f"Validated context only: {staging}")


if __name__ == "__main__":
    main()
