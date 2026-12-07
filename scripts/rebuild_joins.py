
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
SNAPSHOTS = ROOT / "data" / "snapshots"
STAGING = ROOT / "data" / "staging"


def compare(name, actual, expected, keys):
    """Compare datasets independently of row ordering."""
    assert actual.columns.tolist() == expected.columns.tolist(), (
        f"{name}: column mismatch\n"
        f"Actual: {actual.columns.tolist()}\n"
        f"Expected: {expected.columns.tolist()}"
    )

    assert len(actual) == len(expected), (
        f"{name}: {len(actual)} rows versus "
        f"{len(expected)} archived rows"
    )

    actual_sorted = (
        actual.sort_values(keys)
        .reset_index(drop=True)
    )
    expected_sorted = (
        expected.sort_values(keys)
        .reset_index(drop=True)
    )

    pd.testing.assert_frame_equal(
        actual_sorted,
        expected_sorted,
        check_dtype=False,
        check_categorical=False,
        check_exact=True,
    )

    print(f"PASS: {name} ({len(actual):,} records)")


# 1. Rebuild regular-season defensive statistics
defense = pd.read_parquet(
    SNAPSHOTS / "defense_2025.parquet"
)

regular = defense.loc[
    defense["game_type"].eq("REG")
].copy()

compare(
    "Regular-season defensive statistics",
    regular,
    pd.read_parquet(SNAPSHOTS / "regular_2025.parquet"),
    ["game_id", "pfr_player_id"],
)

# 2. Reconstruct weekly roster lookup
rosters = pd.read_parquet(
    RAW / "weekly_rosters_2025.parquet"
)

rosters_2025 = rosters.loc[
    rosters["week"].between(1, 18)
].copy()

roster_lookup = (
    rosters_2025[
        [
            "pfr_id",
            "team",
            "week",
            "position",
            "depth_chart_position",
        ]
    ]
    .dropna(subset=["pfr_id"])
    .drop_duplicates()
    .rename(columns={"position": "roster_position"})
    .copy()
)

roster_keys = ["pfr_id", "team", "week"]

assert not roster_lookup.duplicated(roster_keys).any(), (
    "Conflicting weekly roster records"
)

# 3. Rebuild the verified cornerback sample
role_data = regular.merge(
    roster_lookup,
    how="left",
    left_on=["pfr_player_id", "team", "week"],
    right_on=["pfr_id", "team", "week"],
    validate="many_to_one",
    indicator=True,
)

cb_verified = role_data.loc[
    role_data["_merge"].eq("both")
    & role_data["depth_chart_position"].eq("CB")
].copy()

compare(
    "Verified cornerback sample",
    cb_verified,
    pd.read_parquet(SNAPSHOTS / "cb_verified_2025.parquet"),
    ["game_id", "pfr_player_id", "team"],
)

# 4. Reconstruct the snap-count lookup
snaps = pd.read_parquet(
    RAW / "snap_counts_2025.parquet"
)

snaps_reg = snaps.loc[
    snaps["season"].eq(2025)
    & snaps["game_type"].eq("REG")
].copy()

snap_keys = ["game_id", "pfr_player_id", "team"]

assert not snaps_reg.duplicated(snap_keys).any(), (
    "Duplicate defensive snap-count records"
)

snap_lookup = snaps_reg[
    snap_keys + ["defense_snaps", "defense_pct"]
].copy()

# 5. Rebuild the original snap-count merge
cb_snap_games = cb_verified.merge(
    snap_lookup,
    on=snap_keys,
    how="left",
    validate="one_to_one",
    indicator="snap_merge",
)

compare(
    "Cornerback snap-count merge",
    cb_snap_games,
    pd.read_parquet(SNAPSHOTS / "cb_snap_games_2025.parquet"),
    snap_keys,
)

# 6. Save reconstructed intermediates only after validation
STAGING.mkdir(parents=True, exist_ok=True)

cb_verified.to_parquet(
    STAGING / "cb_verified_2025.parquet",
    index=False,
)

cb_snap_games.to_parquet(
    STAGING / "cb_snap_games_2025.parquet",
    index=False,
)

print("\nAll upstream joins reproduced successfully.")
print("Verified CBs:", cb_verified.shape)
print("CBs with snap merge:", cb_snap_games.shape)
print("Candidate outputs:", STAGING)
