"""Plot one validation disagreement using every tracked pre-throw frame.

Default is the largest absolute-distance disagreement in the prepared Man/10+
validation review. No labels are changed and no new model is fitted.
"""

import argparse
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import polars as pl

from validate_assignment_rules import PROJECT, KEYS


def prepare_case(review_row=0):
    destination = PROJECT / "data/staging/assignment_movement_2022"
    review = pd.read_csv(destination / "validation_man_wide_primary_disagreements.csv")
    case = review.iloc[review_row]
    routes = pd.read_parquet(PROJECT / "data/processed/cb_primary_route_release_2022.parquet")
    selected = routes.loc[np.logical_and.reduce([routes[k].eq(case[k]) for k in KEYS])]
    if len(selected) != 1 or not selected["week"].between(5, 6).all():
        raise ValueError("Expected a single validation record")
    source = selected.iloc[0]
    start, end = int(source["snap_frame"]), int(source["release_frame"]) - 1
    game_id, play_id, cb_id = [int(case[k]) for k in KEYS]
    stem = f"case_review_{game_id}_{play_id}_{cb_id}"
    raw = PROJECT / f"data/raw/bdb2025/tracking_week_{int(source['week'])}.csv"
    tracking = (pl.scan_csv(raw, null_values=["NA", "NaN"])
                .filter(pl.col("gameId").eq(game_id) & pl.col("playId").eq(play_id)
                        & pl.col("frameId").is_between(start, end))
                .select(["gameId", "playId", "frameId", "nflId", "x", "y", "club", "event", "time"])
                .collect().to_pandas())
    if tracking.duplicated(["frameId", "nflId"]).any():
        raise ValueError("Duplicate player/frame")
    identities = {"cb": cb_id, "recorded": int(case["assigned_receiver_id"]),
                  "proposed": int(case["proposed_receiver_id"])}
    paths = {}
    for role, identity in identities.items():
        path = tracking.loc[tracking["nflId"].eq(identity)].sort_values("frameId")
        if path["frameId"].tolist() != list(range(start, end + 1)) or not np.isfinite(path[["x", "y"]]).all(axis=None):
            raise ValueError("Case needs complete finite positions for all three players")
        paths[role] = path.set_index("frameId")
    distances = pd.DataFrame({"frameId": paths["cb"].index})
    for role in ["recorded", "proposed"]:
        distances[f"{role}_receiver_distance"] = np.hypot(
            paths[role]["x"] - paths["cb"]["x"], paths[role]["y"] - paths["cb"]["y"]).to_numpy()
    np.testing.assert_allclose(distances.iloc[-1][["recorded_receiver_distance", "proposed_receiver_distance"]].to_numpy(float),
                              case[["recorded_distance_at_input_end", "proposed_distance_at_input_end"]].to_numpy(float))
    tracking.to_parquet(destination / f"{stem}_tracking.parquet", index=False)
    distances.to_csv(destination / f"{stem}_distances.csv", index=False)
    colors = {"cb": "#222222", "recorded": "#c45e25", "proposed": "#217c9a"}
    names = {"cb": case["cb_name"], "recorded": f"Recorded primary: {case['recorded_receiver_name']}",
             "proposed": f"Model proposal: {case['proposed_receiver_name']}"}
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.4))
    for role, path in paths.items():
        axes[0].plot(path["x"], path["y"], color=colors[role], label=names[role], lw=2)
        axes[0].scatter(path.iloc[0]["x"], path.iloc[0]["y"], color=colors[role], marker="o", s=45,
                        facecolors="none", linewidths=1.5)
        axes[0].scatter(path.iloc[-1]["x"], path.iloc[-1]["y"], color=colors[role], marker="X", s=60)
    axes[0].set(xlabel=f"Field x (yards; offense moves {source['play_direction']})", ylabel="Field y (yards)",
                title="All pre-throw positions · circle = snap, X = end")
    axes[0].set_aspect("equal", adjustable="datalim")
    axes[0].legend(fontsize=8, loc="upper left")
    for role in ["recorded", "proposed"]:
        axes[1].plot(distances["frameId"], distances[f"{role}_receiver_distance"], color=colors[role],
                     label=names[role], lw=2)
    for frame in sorted({start, max(start, end - 10), max(start, end - 5), end}):
        axes[1].axvline(frame, color="gray", alpha=.25, lw=1)
    axes[1].set(xlabel="Tracking frame", ylabel="Distance from CB (yards)",
                title="Distance to each receiver; faint lines = model snapshots")
    axes[1].legend(fontsize=8)
    for ax in axes:
        ax.grid(alpha=.15)
    fig.suptitle(f"{case['cb_name']} · game {game_id}, play {play_id}\n"
                 "Source-label disagreement: movement does not establish responsibility", fontsize=12)
    fig.tight_layout()
    figures = PROJECT / "reports/figures"
    figures.mkdir(parents=True, exist_ok=True)
    for suffix in ["png", "svg"]:
        fig.savefig(figures / f"{stem}.{suffix}", dpi=180, bbox_inches="tight")
    plt.close(fig)
    assignment_rows = routes.loc[routes.gameId.eq(game_id) & routes.playId.eq(play_id),
                                ["cb_name", "assigned_receiver_name", "pff_defensiveCoverageAssignment"]]
    metadata = {"gameId": game_id, "playId": play_id, "cb_id": cb_id,
                "start_frame": start, "end_frame": end, "complete_frames_per_player": len(distances),
                "recorded_end_distance": float(distances.iloc[-1]["recorded_receiver_distance"]),
                "proposed_end_distance": float(distances.iloc[-1]["proposed_receiver_distance"]),
                "labels_changed": False, "film_reviewed": False,
                "source_assignments_on_play": assignment_rows.to_dict("records"),
                "raw_source": str(raw.relative_to(PROJECT)), "raw_bytes": raw.stat().st_size,
                "raw_mtime_ns": raw.stat().st_mtime_ns,
                "raw_hash_reverified": False,
                "note": "Plot uses every frame from snap through one frame before pass_forward; no post-throw data."}
    (destination / f"{stem}_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(json.dumps(metadata, indent=2))
    print(figures / f"{stem}.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-row", type=int, default=0)
    prepare_case(parser.parse_args().review_row)
