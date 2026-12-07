"""Cache four pre-throw snapshots and build receiver-choice features.

No final-test agreement, INT model or 2023 assignment is evaluated here.
See docs/assignment_movement_specification.md for the fixed design.
"""

from hashlib import sha256
from pathlib import Path
import json

import numpy as np
import pandas as pd
import polars as pl

from prepare_all_route_tracking import tracking_cache
from validate_assignment_rules import GAME_PLAY, KEYS, PROJECT, phase_for_week


DESTINATION = PROJECT / "data/staging/assignment_movement_2022"
SNAPSHOTS = ["start", "early", "mid", "end"]


def snapshot_cache(raw, destination):
    release, snaps = tracking_cache(raw, PROJECT / "data/staging/tracking_2022")
    frames = release[GAME_PLAY + ["frameId"]].drop_duplicates()
    frames = frames.loc[~frames.duplicated(GAME_PLAY, keep=False)].rename(columns={"frameId": "release"})
    snaps = snaps.loc[~snaps.duplicated(GAME_PLAY, keep=False), GAME_PLAY + ["frameId", "playDirection"]]
    frames = frames.merge(snaps.rename(columns={"frameId": "start"}), on=GAME_PLAY,
                          validate="one_to_one")
    frames["end"] = frames["release"] - 1
    frames = frames.loc[frames["end"].gt(frames["start"])].copy()
    frames["early"] = (frames["end"] - 10).where(frames["end"] - 10 >= frames["start"])
    frames["mid"] = (frames["end"] - 5).where(frames["end"] - 5 >= frames["start"])
    definitions = frames.melt(id_vars=GAME_PLAY, value_vars=SNAPSHOTS,
                              var_name="snapshot", value_name="frameId").dropna()
    definitions["frameId"] = definitions["frameId"].astype("int64")
    source_stats = json.loads((PROJECT / "data/staging/tracking_2022/cache_metadata.json").read_text())
    metadata = {"version": 1, "source_file_stats": source_stats["source_file_stats"],
                "snapshot_offsets_before_prethrow_end": [0, 5, 10], "end_before_release_frames": 1,
                "cache_boundary_hashes": {
                    name: sha256((PROJECT / "data/staging/tracking_2022" / name).read_bytes()).hexdigest()
                    for name in ["release_player_positions.parquet", "snap_ball_positions.parquet"]},
                "note": "Large raw source validity uses file size/mtime, not a fresh byte hash."}
    metadata_path = destination / "snapshot_cache_metadata.json"
    points_path = destination / "snapshot_positions.parquet"
    if metadata_path.exists() and points_path.exists() and json.loads(metadata_path.read_text()) == metadata:
        print("Using file-stat-matched movement snapshot cache.", flush=True)
        return frames, definitions, pd.read_parquet(points_path)
    query = pl.from_pandas(definitions[GAME_PLAY + ["frameId"]].drop_duplicates())
    chunks = []
    for path in sorted(raw.glob("tracking_week_*.csv")):
        points = (pl.scan_csv(path, null_values=["NA", "NaN"])
                  .select(GAME_PLAY + ["frameId", "nflId", "x", "y", "club"])
                  .join(query.lazy(), on=GAME_PLAY + ["frameId"], how="semi")
                  .filter(pl.col("nflId").is_not_null()).collect())
        chunks.append(points)
        print(f"Cached {path.name}: {points.height:,} player snapshot records", flush=True)
    points = pl.concat(chunks).to_pandas()
    if points.duplicated(GAME_PLAY + ["frameId", "nflId"]).any():
        raise ValueError("Duplicate player/frame snapshots")
    if not np.equal(points["nflId"], np.floor(points["nflId"])).all():
        raise ValueError("Noninteger player ID")
    points["nflId"] = points["nflId"].astype("int64")
    points.to_parquet(points_path, index=False)
    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n")
    return frames, definitions, points


def position_bucket(position):
    return position.where(position.isin(["WR", "TE", "RB", "FB", "QB"]), "Other")


def signed_log(values):
    return np.sign(values) * np.log1p(np.abs(values))


def movement_features(pairs):
    """Only relative pre-throw geometry, motion, and source-era position."""
    result = pd.DataFrame(index=pairs.index)
    distances = {}
    direction = pairs["playDirection"].map({"right": 1, "left": -1})
    for snapshot in SNAPSHOTS:
        dx = pairs[f"receiver_{snapshot}_x"] - pairs[f"cb_{snapshot}_x"]
        dy = pairs[f"receiver_{snapshot}_y"] - pairs[f"cb_{snapshot}_y"]
        distances[snapshot] = np.hypot(dx, dy)
        result[f"log_distance_{snapshot}"] = np.log1p(distances[snapshot])
        if snapshot in ["start", "end"]:
            result[f"forward_gap_{snapshot}"] = signed_log(direction * dx)
            result[f"lateral_gap_{snapshot}"] = np.log1p(np.abs(dy))
    for begin in ["mid", "start"]:
        result[f"distance_change_{begin}_end"] = signed_log(distances["end"] - distances[begin])
        cb_dx = pairs["cb_end_x"] - pairs[f"cb_{begin}_x"]
        cb_dy = pairs["cb_end_y"] - pairs[f"cb_{begin}_y"]
        rx = pairs["receiver_end_x"] - pairs[f"receiver_{begin}_x"]
        ry = pairs["receiver_end_y"] - pairs[f"receiver_{begin}_y"]
        cb_norm, r_norm = np.hypot(cb_dx, cb_dy), np.hypot(rx, ry)
        finite = np.isfinite(pd.concat([cb_dx, cb_dy, rx, ry], axis=1)).all(axis=1)
        defined = finite & cb_norm.gt(1e-9) & r_norm.gt(1e-9)
        cosine = ((cb_dx * rx + cb_dy * ry) / (cb_norm * r_norm).where(defined)).clip(-1, 1)
        result[f"alignment_{begin}_end"] = cosine.where(defined, 0).where(finite)
        result[f"direction_defined_{begin}_end"] = defined.astype(float).where(finite)
        span = pairs["end"] - pairs[begin]
        result[f"relative_motion_{begin}_end"] = np.log1p(np.hypot(rx - cb_dx, ry - cb_dy) / span)
        if begin == "mid":
            result["receiver_motion_mid_end"] = np.log1p(r_norm / span)
        else:
            result["receiver_forward_progress"] = signed_log(direction * rx)
            result["receiver_lateral_progress"] = np.log1p(np.abs(ry))
    if np.isinf(result.to_numpy()).any():
        raise ValueError("Infinite movement feature")
    return result.add_prefix("feature_")


def prepare():
    raw = PROJECT / "data/raw/bdb2025"
    DESTINATION.mkdir(parents=True, exist_ok=True)
    frames, definitions, points = snapshot_cache(raw, DESTINATION)
    original = pd.read_parquet(PROJECT / "data/processed/cb_primary_route_release_2022.parquet")
    labels = original.loc[original["candidate_usable"]].copy()
    labels["phase"] = phase_for_week(labels["week"])
    valid = points.loc[np.isfinite(points[["x", "y"]]).all(axis=1)]
    # Two named snapshots can coincide on a quick pass; preserve both names.
    named = definitions.merge(valid, on=GAME_PLAY + ["frameId"], validate="many_to_many")
    if named.duplicated(GAME_PLAY + ["snapshot", "nflId"]).any():
        raise ValueError("Duplicate named player snapshot")
    wide = named.pivot(index=GAME_PLAY + ["nflId", "club"], columns="snapshot", values=["x", "y"])
    wide.columns = [f"{snapshot}_{axis}" for axis, snapshot in wide.columns]
    wide = wide.reset_index()
    people = pd.read_csv(raw / "players.csv", usecols=["nflId", "position"])
    participants = pd.read_csv(raw / "player_play.csv", usecols=GAME_PLAY + [
        "nflId", "teamAbbr", "wasRunningRoute", "wasTargettedReceiver"])
    offense = labels[GAME_PLAY + ["possessionTeam"]].drop_duplicates()
    receivers = participants.merge(offense, on=GAME_PLAY, validate="many_to_one")
    receivers = receivers.loc[receivers["teamAbbr"].eq(receivers["possessionTeam"])
                              & (receivers["wasRunningRoute"].eq(1)
                                 | receivers["wasTargettedReceiver"].eq(1))]
    receivers = receivers.merge(people, on="nflId", validate="many_to_one").merge(
        wide, on=GAME_PLAY + ["nflId"], validate="one_to_many")
    receivers = receivers.loc[receivers["club"].eq(receivers["possessionTeam"])]
    receivers["position_bucket"] = position_bucket(receivers["position"])
    receivers = receivers.rename(columns={"nflId": "receiver_id", **{
        f"{s}_{a}": f"receiver_{s}_{a}" for s in SNAPSHOTS for a in ["x", "y"]}})
    receiver_cols = GAME_PLAY + ["receiver_id", "position_bucket"] + [
        f"receiver_{s}_{a}" for s in SNAPSHOTS for a in ["x", "y"]]
    receivers = receivers[receiver_cols].dropna(subset=["receiver_end_x", "receiver_end_y"])
    cb_wide = wide.rename(columns={"nflId": "cb_id", "club": "cb_club", **{
        f"{s}_{a}": f"cb_{s}_{a}" for s in SNAPSHOTS for a in ["x", "y"]}})
    cases = labels[KEYS + ["week", "phase", "pff_manZone", "defensiveTeam"]].merge(
        frames[GAME_PLAY + SNAPSHOTS + ["playDirection"]], on=GAME_PLAY, how="left", validate="many_to_one")
    cases = cases.merge(cb_wide, on=KEYS, how="left", validate="one_to_many")
    cases["timing_available"] = cases["end"].notna()
    cases["CB_end_available"] = (np.isfinite(cases[["cb_end_x", "cb_end_y"]]).all(axis=1)
                                  & cases["cb_club"].eq(cases["defensiveTeam"]))
    pairs = cases.loc[cases["timing_available"] & cases["CB_end_available"]].merge(
        receivers, on=GAME_PLAY, validate="many_to_many")
    if pairs.duplicated(KEYS + ["receiver_id"]).any():
        raise ValueError("Duplicate receiver choices")
    pairs["candidate_distance"] = np.hypot(pairs["receiver_end_x"] - pairs["cb_end_x"],
                                            pairs["receiver_end_y"] - pairs["cb_end_y"])
    # Pool-presence/coordinate check only, including final cases; no final correctness.
    truth = pairs[KEYS + ["receiver_id", "candidate_distance"]].merge(
        labels[KEYS + ["assigned_receiver_id"]], on=KEYS, validate="many_to_one")
    truth = truth.loc[truth["receiver_id"].eq(truth["assigned_receiver_id"]),
                      KEYS + ["candidate_distance"]].rename(columns={
                          "candidate_distance": "recorded_distance_at_input_end"})
    cases = cases.merge(truth, on=KEYS, how="left", validate="one_to_one")
    cases["recorded_receiver_in_pool"] = cases["recorded_distance_at_input_end"].notna()
    cases["retained"] = cases["timing_available"] & cases["CB_end_available"] & cases["recorded_receiver_in_pool"]
    retained_keys = cases.loc[cases["retained"], KEYS]
    pairs = pairs.merge(retained_keys, on=KEYS, validate="many_to_one")
    features = movement_features(pairs)
    out = pd.concat([pairs[KEYS + ["week", "phase", "pff_manZone", "receiver_id",
                                   "position_bucket", "candidate_distance"]], features], axis=1)
    out = out.sort_values(KEYS + ["receiver_id"], kind="stable").reset_index(drop=True)
    out.to_parquet(DESTINATION / "candidate_features.parquet", index=False)
    label_fields = KEYS + ["assigned_receiver_id", "intended_target_id", "assignment_targeted",
                           "pff_secondaryDefensiveCoverageMatchupNflId"]
    exposed = labels.loc[labels["phase"].isin(["development", "validation"]), label_fields].merge(
        cases.loc[cases["retained"], KEYS + ["recorded_distance_at_input_end"]],
        on=KEYS, validate="one_to_one")
    exposed.to_parquet(DESTINATION / "dev_validation_labels.parquet", index=False)
    audit = cases.groupby("phase", observed=True).agg(
        original_usable=("cb_id", "size"), timing_available=("timing_available", "sum"),
        CB_end_available=("CB_end_available", "sum"), recorded_receiver_in_pool=("recorded_receiver_in_pool", "sum"),
        retained=("retained", "sum"))
    audit.to_csv(DESTINATION / "retention_audit.csv")
    pd.DataFrame({"feature": features.columns, "missing_pairs": features.isna().sum().to_numpy()}).to_csv(
        DESTINATION / "feature_missingness.csv", index=False)
    metadata = {"candidate_pairs": len(out), "retained_cases": int(cases["retained"].sum()),
                "numeric_features": list(features.columns), "final_test_labels_exported": False,
                "source_hashes": {str(p.relative_to(PROJECT)): sha256(p.read_bytes()).hexdigest()
                                  for p in [PROJECT / "data/processed/cb_primary_route_release_2022.parquet",
                                            raw / "players.csv", raw / "player_play.csv"]}}
    (DESTINATION / "preparation_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(audit.to_string(), flush=True)
    print(f"Prepared {len(out):,} candidate pairs; final-test labels remain unexported.", flush=True)


if __name__ == "__main__":
    prepare()
