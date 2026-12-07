"""Prepare attributed 2022 route measurements, including untargeted assignments.

This creates candidate observations and quality flags, not a new coverage model,
rankings or a target-avoidance claim. A reusable release/snap cache avoids future
rescans. Existing targeted checkpoints are only read for reconciliation.
    uv run --locked python scripts/prepare_all_route_tracking.py
"""

from pathlib import Path
import json

import numpy as np
import pandas as pd
import polars as pl


PROJECT = Path(__file__).resolve().parents[1]
KEYS = ["gameId", "playId"]


def tracking_cache(raw, staging):
    """Read each large tracking file once; reuse cache if source file stats agree."""
    sources = sorted(raw.glob("tracking_week_*.csv"))
    if len(sources) != 9:
        raise ValueError("Expected the original nine 2022 tracking weeks")
    inventory = [{"file": str(p.relative_to(PROJECT)), "bytes": p.stat().st_size,
                  "mtime_ns": p.stat().st_mtime_ns} for p in sources]
    metadata_path = staging / "cache_metadata.json"
    release_path = staging / "release_player_positions.parquet"
    snap_path = staging / "snap_ball_positions.parquet"
    metadata = {"schema_version": 1, "source_file_stats": inventory,
                "note": "Cache validity uses file size/mtime, not a new full raw-file SHA-256 verification."}
    if (metadata_path.is_file() and release_path.is_file() and snap_path.is_file()
            and json.loads(metadata_path.read_text()) == metadata):
        print("Using validated file-stat-matched release/snap cache.", flush=True)
        return pd.read_parquet(release_path), pd.read_parquet(snap_path)
    staging.mkdir(parents=True, exist_ok=True)
    releases, snaps = [], []
    for path in sources:
        events = pl.scan_csv(path, null_values=["NA", "NaN"]).select(
            KEYS + ["nflId", "frameId", "x", "y", "event", "club", "playDirection"]
        ).filter(pl.col("event").is_in(["pass_forward", "ball_snap"])).collect()
        release = events.filter(
            pl.col("event").eq("pass_forward") & pl.col("nflId").is_not_null()
        ).drop("event")
        snap = events.filter(
            pl.col("event").eq("ball_snap") & pl.col("club").eq("football")
        ).select(KEYS + ["frameId", "x", "playDirection"])
        releases.append(release)
        snaps.append(snap)
        print(f"Cached {path.name}: {release.height:,} player release records; "
              f"{snap.height:,} snap-ball records", flush=True)
    release = pl.concat(releases)
    snap = pl.concat(snaps)
    release.write_parquet(release_path)
    snap.write_parquet(snap_path)
    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n")
    return release.to_pandas(), snap.to_pandas()


def candidate_assignments(raw):
    """Preserve intended-target unknowns and actual assigned receiver route data."""
    games = pd.read_csv(raw / "games.csv", usecols=["gameId", "season", "week"])
    plays = pd.read_csv(raw / "plays.csv", usecols=KEYS + [
        "passResult", "playNullifiedByPenalty", "qbSpike", "possessionTeam", "defensiveTeam",
        "pff_manZone", "pff_passCoverage", "passLength", "timeToThrow",
    ])
    people = pd.read_csv(raw / "players.csv", usecols=["nflId", "displayName", "position"])
    records = pd.read_csv(raw / "player_play.csv", usecols=KEYS + [
        "nflId", "teamAbbr", "wasTargettedReceiver", "wasRunningRoute", "routeRan",
        "hadInterception", "passDefensed", "pff_defensiveCoverageAssignment",
        "pff_primaryDefensiveCoverageMatchupNflId",
        "pff_secondaryDefensiveCoverageMatchupNflId",
    ])
    participants = records.merge(people, on="nflId", how="left", validate="many_to_one")
    if participants.duplicated(KEYS + ["nflId"]).any():
        raise ValueError("Player-play identities must be unique")
    rows = participants.loc[participants["position"].eq("CB")].merge(
        plays, on=KEYS, how="left", validate="many_to_one"
    ).merge(games, on="gameId", how="left", validate="many_to_one")
    primary_id = "pff_primaryDefensiveCoverageMatchupNflId"
    rows = rows.loc[
        rows["passResult"].isin(["C", "I", "IN"])
        & rows["playNullifiedByPenalty"].eq("N") & rows["qbSpike"].eq(False)
        & rows[primary_id].notna()
    ].rename(columns={"nflId": "cb_id", "displayName": "cb_name"}).copy()
    receiver_fields = {"nflId": "assigned_receiver_id", "displayName": "assigned_receiver_name",
                       "position": "assigned_receiver_position", "teamAbbr": "assigned_receiver_team",
                       "wasRunningRoute": "assigned_receiver_running_route",
                       "routeRan": "assigned_receiver_route",
                       "wasTargettedReceiver": "source_assigned_receiver_target_flag"}
    receiver = participants[KEYS + list(receiver_fields)].rename(columns=receiver_fields)
    rows = rows.merge(receiver, left_on=KEYS + [primary_id],
                      right_on=KEYS + ["assigned_receiver_id"], how="left",
                      validate="many_to_one", indicator="receiver_on_play")
    targets = participants.loc[participants["wasTargettedReceiver"].eq(1),
                               KEYS + ["nflId"]].rename(columns={"nflId": "intended_target_id"})
    rows = rows.merge(targets, on=KEYS, how="left", validate="many_to_one")
    rows["target_label_known"] = rows["intended_target_id"].notna()
    rows["assignment_targeted"] = rows["assigned_receiver_id"].eq(
        rows["intended_target_id"]
    ).astype("boolean").where(rows["target_label_known"] & rows["receiver_on_play"].eq("both"))
    rows["route_context_available"] = (
        rows["assigned_receiver_running_route"].eq(1) & rows["assigned_receiver_route"].notna()
    )
    rows["source_teams_consistent"] = (
        rows["teamAbbr"].eq(rows["defensiveTeam"])
        & rows["assigned_receiver_team"].eq(rows["possessionTeam"])
    )
    return rows


def add_geometry(rows, releases, snaps):
    """Require a single release frame; keep missing geometry and reason flags."""
    if releases.duplicated(KEYS + ["frameId", "nflId"]).any():
        raise ValueError("Duplicate player release coordinates")
    frames = releases[KEYS + ["frameId"]].drop_duplicates()
    counts = frames.groupby(KEYS).size().rename("release_frame_count").reset_index()
    single = frames.merge(counts, on=KEYS, validate="many_to_one")
    single = single.loc[single["release_frame_count"].eq(1), KEYS + ["frameId"]]
    result = rows.merge(counts, on=KEYS, how="left", validate="many_to_one").merge(
        single, on=KEYS, how="left", validate="many_to_one")
    for id_field, prefix in [("cb_id", "cb"), ("assigned_receiver_id", "assigned_receiver")]:
        points = releases[KEYS + ["frameId", "nflId", "x", "y", "club"]].rename(columns={
            "nflId": id_field, "x": f"{prefix}_x", "y": f"{prefix}_y",
            "club": f"{prefix}_tracking_club",
        })
        result = result.merge(points, on=KEYS + ["frameId", id_field],
                              how="left", validate="many_to_one")
    coordinates = ["cb_x", "cb_y", "assigned_receiver_x", "assigned_receiver_y"]
    result["geometry_available"] = np.isfinite(result[coordinates]).all(axis=1)
    result["release_separation_yards"] = np.hypot(
        result["cb_x"] - result["assigned_receiver_x"],
        result["cb_y"] - result["assigned_receiver_y"],
    ).where(result["geometry_available"])
    result["tracking_teams_consistent"] = (
        result["cb_tracking_club"].eq(result["defensiveTeam"])
        & result["assigned_receiver_tracking_club"].eq(result["possessionTeam"])
    )
    snap_counts = snaps.groupby(KEYS).size().rename("snap_ball_frame_count").reset_index()
    snap = snaps.merge(snap_counts, on=KEYS, validate="many_to_one")
    snap = snap.loc[snap["snap_ball_frame_count"].eq(1)].rename(columns={
        "frameId": "snap_frame", "x": "snap_ball_x", "playDirection": "play_direction"})
    result = result.merge(snap, on=KEYS, how="left", validate="many_to_one")
    direction = result["play_direction"].map({"right": 1, "left": -1})
    result["assigned_receiver_depth_at_release"] = (
        direction * (result["assigned_receiver_x"] - result["snap_ball_x"])
    )
    result["frames_from_snap_to_release"] = result["frameId"] - result["snap_frame"]
    result["receiver_depth_available"] = np.isfinite(result["assigned_receiver_depth_at_release"])
    result["release_timing_available"] = (
        result["frames_from_snap_to_release"].notna()
        & result["frames_from_snap_to_release"].gt(0)
    )
    result["candidate_usable"] = (
        result["geometry_available"] & result["route_context_available"]
        & result["source_teams_consistent"] & result["tracking_teams_consistent"]
    )
    return result.rename(columns={"frameId": "release_frame"})


def main():
    raw = PROJECT / "data/raw/bdb2025"
    staging = PROJECT / "data/staging/tracking_2022"
    processed = PROJECT / "data/processed"
    rows = candidate_assignments(raw)
    releases, snaps = tracking_cache(raw, staging)
    measured = add_geometry(rows, releases, snaps)
    if len(measured) != len(rows) or measured.duplicated(KEYS + ["cb_id"]).any():
        raise ValueError("Measurement joins changed candidate identities")
    original = pd.read_parquet(processed / "cb_primary_target_release_2022.parquet")
    known_target = measured.loc[measured["assignment_targeted"].eq(True)]
    reconciled = original.merge(known_target[KEYS + ["cb_id", "release_separation_yards"]],
                                on=KEYS + ["cb_id"], how="left", validate="one_to_one",
                                suffixes=("_original", "_new"), indicator="reconciliation")
    if not reconciled["reconciliation"].eq("both").all():
        raise ValueError("Some original targeted assignments were not recovered")
    np.testing.assert_allclose(reconciled["release_separation_yards_original"],
                               reconciled["release_separation_yards_new"],
                               equal_nan=True, atol=1e-12, rtol=1e-12)
    measured.to_parquet(processed / "cb_primary_route_release_2022.parquet", index=False)
    measured["target_status"] = measured["assignment_targeted"].astype("string").fillna("Unknown")
    audit = measured.groupby(["passResult", "target_status"], observed=True).agg(
        candidates=("cb_id", "size"), CBs=("cb_id", "nunique"),
        geometry_available=("geometry_available", "sum"),
        route_context_available=("route_context_available", "sum"),
        usable_candidates=("candidate_usable", "sum"),
    )
    audit.to_csv(processed / "cb_primary_route_release_2022_audit.csv")
    usable_ci = measured.loc[measured["candidate_usable"] & measured["passResult"].isin(["C", "I"])]
    metadata = {
        "prepared_date": "2026-12-06", "season": 2022, "weeks": [1, 9],
        "candidate_assignments": len(measured), "candidate_CBs": int(measured["cb_id"].nunique()),
        "geometry_available": int(measured["geometry_available"].sum()),
        "route_context_available": int(measured["route_context_available"].sum()),
        "non_INT_usable_assignments": len(usable_ci),
        "non_INT_usable_CBs": int(usable_ci["cb_id"].nunique()),
        "non_INT_targeted": int(usable_ci["assignment_targeted"].eq(True).sum()),
        "non_INT_untargeted": int(usable_ci["assignment_targeted"].eq(False).sum()),
        "non_INT_target_status_unknown": int(usable_ci["assignment_targeted"].isna().sum()),
        "non_INT_usable_missing_receiver_depth": int((~usable_ci["receiver_depth_available"]).sum()),
        "non_INT_usable_missing_release_timing": int((~usable_ci["release_timing_available"]).sum()),
        "source_team_mismatches": int((~measured["source_teams_consistent"]).sum()),
        "tracking_team_mismatches_with_geometry": int((measured["geometry_available"] & ~measured["tracking_teams_consistent"]).sum()),
        "missing_assigned_receiver_on_play": int(measured["receiver_on_play"].ne("both").sum()),
        "original_targeted_assignments_reconciled": len(reconciled),
        "original_measured_distances_reproduced": int(reconciled["release_separation_yards_original"].notna().sum()),
        "limitations": [
            "These are recorded primary assignments, not every coverage route or snap.",
            "Missing intended receiver IDs remain unknown, not untargeted labels.",
            "PassLength describes the actual throw, not the assigned receiver's route depth on an untargeted assignment.",
            "Assigned route depth is measured along the direction of play relative to the ball at a unique snap frame.",
            "Frames from snap to release are retained; no new model adjusts for them automatically.",
            "No all-route score, minimum-sample rule, inference model or avoidance claim is selected here.",
            "Original targeted tables and their interpretation remain unchanged.",
        ],
    }
    support_rows = []
    opportunity_counts = usable_ci.assign(
        period=np.where(usable_ci["week"].le(4), "early", "late")
    ).groupby(["cb_id", "period"]).size().unstack(fill_value=0)
    original_cohort = pd.read_parquet(processed / "cb_coverage_cohort_2022.parquet")["cb_id"]
    for threshold in [10, 20, 30, 40, 50]:
        for name, ids in [("All source CBs", opportunity_counts.index),
                          ("Original 94-CB cohort", original_cohort)]:
            counts = opportunity_counts.reindex(ids, fill_value=0)
            support_rows.append({"cohort": name,
                                 "minimum_non_INT_assignments_each_period": threshold,
                                 "CBs_retained": int(counts.ge(threshold).all(axis=1).sum())})
    pd.DataFrame(support_rows).to_csv(processed / "cb_primary_route_period_support_2022.csv", index=False)
    (processed / "cb_primary_route_release_2022_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(audit.to_string(), flush=True)
    print(json.dumps(metadata, indent=2), flush=True)


if __name__ == "__main__":
    main()
