"""Audit downloaded BDB 2026 tracking for compatibility with the 2022 study.

Reads every downloaded input/output file without assigning coverage responsibility
or fitting models. Output frame IDs are a separate timeline; terminal coordinates
are not relabeled as a verified pass-arrival event. Run in the project environment:
    uv run --locked python scripts/audit_bdb2026.py
"""

from hashlib import sha256
from pathlib import Path
import json

import numpy as np
import pandas as pd
import polars as pl


PROJECT = Path(__file__).resolve().parents[1]
KEYS = ["game_id", "play_id"]
PLAYER_KEYS = KEYS + ["nfl_id"]


def fingerprint(path):
    digest = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def summarize_players(frame, kind):
    """Keep frame completeness and endpoints, without inferring event semantics."""
    aggregates = [
        pl.len().alias(f"{kind}_rows"),
        pl.col("frame_id").n_unique().alias(f"{kind}_frames"),
        pl.col("frame_id").min().alias(f"{kind}_first_frame"),
        pl.col("frame_id").max().alias(f"{kind}_last_frame"),
        (pl.col("x").is_finite() & pl.col("y").is_finite()).fill_null(False)
        .all().alias(f"{kind}_coordinates_finite"),
        pl.col("x").sort_by("frame_id").last().alias(f"{kind}_last_x"),
        pl.col("y").sort_by("frame_id").last().alias(f"{kind}_last_y"),
    ]
    if kind == "input":
        for column in ["player_name", "player_position", "player_side", "player_role",
                       "player_to_predict", "num_frames_output"]:
            aggregates.extend([
                pl.col(column).first().alias(column),
                pl.col(column).n_unique().alias(f"{column}_versions"),
            ])
    return frame.group_by(PLAYER_KEYS).agg(aggregates).to_pandas()


def audit_week(input_path, output_path, supplementary):
    source = pl.read_csv(input_path, null_values=["NA", "NaN"])
    output = pl.read_csv(output_path, null_values=["NA", "NaN"])
    inputs = summarize_players(source, "input")
    outputs = summarize_players(output, "output")
    players = inputs.merge(outputs, on=PLAYER_KEYS, how="outer", validate="one_to_one",
                           indicator="tracking_join")
    present = players["tracking_join"].eq("both")
    players["output_present"] = present
    players["input_present"] = players["tracking_join"].ne("right_only")
    players["is_CB_position"] = players["player_position"].eq("CB")
    players["is_CB"] = (
        players["is_CB_position"] & players["player_side"].eq("Defense")
        & players["player_role"].eq("Defensive Coverage")
    )
    players["is_target"] = players["player_role"].eq("Targeted Receiver")
    players["predicted"] = players["player_to_predict"].eq(True)
    for kind in ["input", "output"]:
        players[f"{kind}_duplicate_frames"] = (
            players[f"{kind}_rows"] - players[f"{kind}_frames"]
        )
        players[f"{kind}_contiguous"] = players[f"{kind}_frames"].eq(
            players[f"{kind}_last_frame"] - players[f"{kind}_first_frame"] + 1
        )
    players["output_expected_length"] = (
        present & players["output_frames"].eq(players["num_frames_output"])
        & players["output_first_frame"].eq(1)
        & players["output_last_frame"].eq(players["num_frames_output"])
        & players["output_contiguous"]
    )
    last_input = players.groupby(KEYS)["input_last_frame"].transform("max")
    players["at_last_input_frame"] = players["input_last_frame"].eq(last_input)
    players["CB_at_last_input"] = (
        players["is_CB"] & players["at_last_input_frame"]
        & players["input_coordinates_finite"].eq(True)
    )
    players["CB_complete_output"] = (
        players["is_CB"] & players["output_expected_length"]
        & players["output_coordinates_finite"].eq(True)
    )
    players["target_at_last_input"] = (
        players["is_target"] & players["at_last_input_frame"]
        & players["input_coordinates_finite"].eq(True)
    )
    players["target_complete_output"] = (
        players["is_target"] & players["output_expected_length"]
        & players["output_coordinates_finite"].eq(True)
    )
    players["predicted_without_output"] = players["predicted"] & ~present
    players["output_without_prediction_flag"] = present & ~players["predicted"]
    versions = [c for c in players if c.endswith("_versions")]
    players["changing_input_metadata"] = players[versions].gt(1).any(axis=1)
    plays = players.groupby(KEYS).agg(
        input_players=("input_present", "sum"),
        output_players=("output_present", "sum"),
        targeted_receivers=("is_target", "sum"),
        CB_players=("is_CB", "sum"),
        CBs_at_last_input=("CB_at_last_input", "sum"),
        CBs_with_complete_output=("CB_complete_output", "sum"),
        targets_at_last_input=("target_at_last_input", "sum"),
        targets_with_complete_output=("target_complete_output", "sum"),
        predicted_without_output=("predicted_without_output", "sum"),
        output_without_prediction_flag=("output_without_prediction_flag", "sum"),
        input_endpoint_versions=("input_last_frame", "nunique"),
        expected_output_length_versions=("num_frames_output", "nunique"),
    ).reset_index().merge(
        supplementary, on=KEYS, how="left", validate="one_to_one", indicator="supplement_join"
    )
    week = int(input_path.stem.rsplit("w", 1)[1])
    plays["file_week"] = week
    players["file_week"] = week
    inventory = []
    for path, frame in [(input_path, source), (output_path, output)]:
        inventory.append({
            "file": str(path.relative_to(PROJECT)), "bytes": path.stat().st_size,
            "rows": frame.height, "columns": frame.width,
            "sha256": fingerprint(path), "schema": frame.columns,
        })
    return players, plays, inventory


def main():
    raw = PROJECT / "data/raw/bdb2026"
    destination = PROJECT / "data/staging/bdb2026_audit"
    destination.mkdir(parents=True, exist_ok=True)
    supplementary = pd.read_csv(raw / "supplementary_data.csv", low_memory=False)
    if supplementary.duplicated(KEYS).any():
        raise ValueError("Supplementary game/play keys must be unique")
    input_paths = sorted((raw / "train").glob("input_*.csv"))
    if not input_paths:
        raise FileNotFoundError("No downloaded input tracking files found")
    player_parts, play_parts, inventory = [], [], []
    for input_path in input_paths:
        output_path = input_path.with_name(input_path.name.replace("input_", "output_", 1))
        if not output_path.is_file():
            raise FileNotFoundError(f"Missing output partner: {output_path}")
        players, plays, files = audit_week(input_path, output_path, supplementary)
        player_parts.append(players)
        play_parts.append(plays)
        inventory.extend(files)
        print(f"Audited {input_path.stem}: {len(plays):,} plays; "
              f"{len(players):,} player-play records", flush=True)
    players = pd.concat(player_parts, ignore_index=True)
    plays = pd.concat(play_parts, ignore_index=True)
    players.to_parquet(destination / "player_tracking_audit.parquet", index=False)
    eligible = plays["play_nullified_by_penalty"].eq("N") & plays["pass_result"].isin(["C", "I", "IN"])
    plays["non_nullified_eligible"] = eligible
    plays.to_parquet(destination / "play_tracking_audit.parquet", index=False)
    by_outcome = plays.groupby("pass_result", dropna=False).agg(
        plays=("play_id", "size"), eligible_plays=("non_nullified_eligible", "sum"),
        targeted_receivers=("targeted_receivers", "sum"),
        targets_at_last_input=("targets_at_last_input", "sum"),
        targets_with_complete_output=("targets_with_complete_output", "sum"),
        CB_records=("CB_players", "sum"),
        CBs_at_last_input=("CBs_at_last_input", "sum"),
        CBs_with_complete_output=("CBs_with_complete_output", "sum"),
    )
    by_week = plays.groupby(["season", "file_week"], dropna=False).agg(
        games=("game_id", "nunique"), plays=("play_id", "size"),
        CB_records=("CB_players", "sum"), CBs_with_complete_output=("CBs_with_complete_output", "sum"),
    )
    by_outcome.to_csv(destination / "tracking_by_outcome.csv")
    by_week.to_csv(destination / "tracking_by_week.csv")
    coverage = supplementary.merge(plays[KEYS], on=KEYS, how="left", validate="one_to_one",
                                    indicator="tracking_join")
    coverage_summary = coverage.groupby(["season", "tracking_join"], observed=True).agg(
        plays=("play_id", "size"), games=("game_id", "nunique"),
        week_min=("week", "min"), week_max=("week", "max"),
    )
    coverage_summary.to_csv(destination / "supplementary_tracking_coverage.csv")
    nulls = supplementary.groupby("season").apply(
        lambda s: s.isna().sum(), include_groups=False
    )
    nulls.to_csv(destination / "supplementary_missing_fields.csv")
    for column in ["player_role", "player_position", "player_side"]:
        players[column].value_counts(dropna=False).to_csv(destination / f"{column}_counts.csv")
    supp_path = raw / "supplementary_data.csv"
    inventory.append({"file": str(supp_path.relative_to(PROJECT)),
                      "bytes": supp_path.stat().st_size, "rows": len(supplementary),
                      "columns": len(supplementary.columns), "sha256": fingerprint(supp_path),
                      "schema": supplementary.columns.tolist()})
    (destination / "source_inventory.json").write_text(json.dumps(inventory, indent=2) + "\n")
    tracked_game_dates = pd.to_datetime(plays["game_date"], format="%m/%d/%Y", errors="raise")
    selected = players.loc[players["is_CB"]]
    pred_true = players["predicted"]
    summary = {
        "audit_date": "2026-12-06", "purpose": "Source compatibility, not a fitted coverage study",
        "files": len(inventory), "source_bytes": sum(i["bytes"] for i in inventory),
        "input_rows": sum(i["rows"] for i in inventory if "/input_" in i["file"]),
        "output_rows": sum(i["rows"] for i in inventory if "/output_" in i["file"]),
        "tracking_seasons": sorted(int(s) for s in plays["season"].dropna().unique()),
        "tracking_weeks": sorted(int(s) for s in plays["file_week"].unique()),
        "tracked_games": int(plays["game_id"].nunique()), "tracked_plays": len(plays),
        "non_nullified_eligible_tracked_plays": int(eligible.sum()),
        "first_tracked_game_date": str(tracked_game_dates.min().date()),
        "last_tracked_game_date": str(tracked_game_dates.max().date()),
        "CB_player_play_records": len(selected), "distinct_CBs": int(selected["nfl_id"].nunique()),
        "CB_position_records_all_roles": int(players["is_CB_position"].sum()),
        "CB_position_records_not_defensive_coverage": int((players["is_CB_position"] & ~players["is_CB"]).sum()),
        "tracked_plays_without_CB": int(plays["CB_players"].eq(0).sum()),
        "plays_without_exactly_one_target": int(plays["targeted_receivers"].ne(1).sum()),
        "plays_without_target_at_last_input": int(plays["targets_at_last_input"].ne(1).sum()),
        "plays_without_complete_target_output": int(plays["targets_with_complete_output"].ne(1).sum()),
        "CB_records_at_last_input": int(players["CB_at_last_input"].sum()),
        "CB_records_with_complete_output": int(players["CB_complete_output"].sum()),
        "input_duplicate_frame_records": int(players["input_duplicate_frames"].sum()),
        "output_duplicate_frame_records": int(players["output_duplicate_frames"].sum()),
        "cross_file_duplicate_player_keys": int(players.duplicated(PLAYER_KEYS).sum()),
        "cross_file_duplicate_play_keys": int(plays.duplicated(KEYS).sum()),
        "input_noncontiguous_players": int((players["input_present"] & ~players["input_contiguous"]).sum()),
        "output_noncontiguous_players": int((players["output_present"] & ~players["output_contiguous"]).sum()),
        "input_nonfinite_coordinate_players": int((players["input_present"] & ~players["input_coordinates_finite"].eq(True)).sum()),
        "output_nonfinite_coordinate_players": int((players["output_present"] & ~players["output_coordinates_finite"].eq(True)).sum()),
        "predicted_players_without_output": int(players["predicted_without_output"].sum()),
        "output_players_without_prediction_flag": int(players["output_without_prediction_flag"].sum()),
        "output_players_without_input": int(players["tracking_join"].eq("right_only").sum()),
        "predicted_output_length_mismatches": int((pred_true & ~players["output_expected_length"]).sum()),
        "players_with_changing_input_metadata": int(players["changing_input_metadata"].sum()),
        "plays_with_different_input_end_frames": int(plays["input_endpoint_versions"].ne(1).sum()),
        "plays_with_different_expected_output_lengths": int(plays["expected_output_length_versions"].ne(1).sum()),
        "plays_without_supplementary_match": int(plays["supplement_join"].ne("both").sum()),
        "file_week_disagrees_with_metadata": int(plays["file_week"].ne(plays["week"]).sum()),
        "explicit_receiver_CB_assignment_field": False,
        "explicit_player_INT_credit_field": False, "explicit_player_PD_credit_field": False,
        "explicit_tracking_event_or_timestamp_field": False,
        "interpretation": "Input terminal and output terminal frames are geometric boundaries, not verified release/arrival events. Coverage role is not receiver-CB responsibility.",
    }
    (destination / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2), flush=True)
    print("\nTracking by outcome:\n" + by_outcome.to_string(), flush=True)
    print("\nSupplementary coverage:\n" + coverage_summary.to_string(), flush=True)


if __name__ == "__main__":
    main()
