
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "data" / "staging" / "cb_snap_games_2025.parquet"
STAGING = ROOT / "data" / "staging"
PROCESSED = ROOT / "data" / "processed"

COMPLETE_COUNTS = {
    "def_ints": "interceptions",
    "def_targets": "targets",
    "def_completions_allowed": "completions_allowed",
    "def_times_blitzed": "times_blitzed",
    "def_times_hurried": "times_hurried",
    "def_times_hitqb": "times_hitqb",
    "def_sacks": "sacks",
    "def_pressures": "pressures",
    "def_tackles_combined": "tackles_combined",
    "def_missed_tackles": "missed_tackles",
}

INCOMPLETE_COUNTS = {
    "def_yards_allowed": "yards_allowed_observed",
    "def_receiving_td_allowed": "receiving_td_allowed_observed",
    "def_air_yards_completed": "air_yards_completed_observed",
    "def_yards_after_catch": "yards_after_catch_observed",
}

# Existing documented corrections from the notebook
CORRECTIONS = [
    {
        "game_id": "2025_01_MIA_IND",
        "player_id": "JoneJa10",
        "expected_raw": 0.0,
        "corrected": 73.0,
        "source": (
            "https://www.si.com/nfl/dolphins/onsi/news/"
            "dolphins-2025-week-1-snap-count-observations-01k4mj2p2whs"
        ),
    },
    {
        "game_id": "2025_10_ATL_IND",
        "player_id": "GardSa00",
        "expected_raw": None,
        "corrected": 63.0,
        "source": (
            "https://www.fantasypros.com/nfl/reports/"
            "snap-count-analysis/db.php?team=IND&week=10"
        ),
    },
]


def observed_sum(values):
    return values.sum(min_count=1)


def missing_count(values):
    return int(values.isna().sum())


def clean_games(source):
    """Clean a single season, applying only corrections present in that sample."""
    games = source.copy()

    assert not games.empty
    assert games["season"].nunique() == 1
    assert games[["season", "pfr_player_id", "game_id"]].notna().all().all()

    games["defense_snaps_raw"] = games["defense_snaps"].copy()
    games["defense_snaps_clean"] = games["defense_snaps"].copy()
    games["snap_corrected"] = False
    games["snap_correction_source"] = pd.Series(
        pd.NA, index=games.index, dtype="string"
    )

    for correction in CORRECTIONS:
        if int(correction["game_id"].split("_")[0]) != games["season"].iloc[0]:
            continue
        match = (
            games["game_id"].eq(correction["game_id"])
            & games["pfr_player_id"].eq(correction["player_id"])
        )

        # A restricted week window may not include this correction's game.
        if not games["game_id"].eq(correction["game_id"]).any():
            continue
        assert match.sum() == 1, (
            f"Unexpected correction match: {correction['game_id']}"
        )

        raw = games.loc[match, "defense_snaps_raw"].iloc[0]
        expected = correction["expected_raw"]

        if expected is None:
            assert pd.isna(raw)
        else:
            assert raw == expected

        games.loc[match, "defense_snaps_clean"] = correction["corrected"]
        games.loc[match, "snap_corrected"] = True
        games.loc[match, "snap_correction_source"] = correction["source"]

    games["yards_missing"] = games["def_yards_allowed"].isna()

    games["yards_missing_with_targets"] = (
        games["yards_missing"]
        & games["def_targets"].gt(0)
    )

    assert games["defense_snaps_clean"].notna().all(), (
        "Missing defensive snaps require source verification and a documented correction"
    )
    assert games["defense_snaps_clean"].ge(0).all(), "Negative defensive snap count"
    assert games["def_targets"].le(games["defense_snaps_clean"]).all(), (
        "Targets exceed defensive snaps; verify source records before publication"
    )

    assert not (
        games["def_targets"].gt(0)
        & games["defense_snaps_clean"].eq(0)
    ).any()

    assert not games.duplicated(
        ["season", "pfr_player_id", "game_id"]
    ).any()

    return games


def aggregate_season(games):
    work = games.copy()

    assert work[list(COMPLETE_COUNTS)].notna().all().all(), (
        "A counting field expected to be complete contains missing observations"
    )

    work["_targets_missing_yards"] = work["def_targets"].where(
        work["def_yards_allowed"].isna(), 0
    )

    spec = {
        "player_name": ("pfr_player_name", "first"),
        "teams": (
            "team",
            lambda s: ", ".join(sorted(s.dropna().unique()))
        ),
        "games": ("game_id", "nunique"),
        "defensive_snaps": ("defense_snaps_clean", observed_sum),
        "corrected_snap_games": ("snap_corrected", "sum"),
        "targets_missing_yards": (
            "_targets_missing_yards", observed_sum
        ),
    }

    for source, output in COMPLETE_COUNTS.items():
        spec[output] = (source, observed_sum)

    for source, output in INCOMPLETE_COUNTS.items():
        spec[output] = (source, observed_sum)
        spec[f"{source}_missing_games"] = (
            source, missing_count
        )

    season = (
        work.groupby(["season", "pfr_player_id"], as_index=False)
        .agg(**spec)
    )

    season = season.rename(columns={
        "def_yards_allowed_missing_games": "missing_yards_games"
    })

    assert len(season) == work[["season", "pfr_player_id"]].drop_duplicates().shape[0]
    assert season["games"].sum() == len(games)
    assert season["corrected_snap_games"].sum() == games["snap_corrected"].sum()

    for source, output in COMPLETE_COUNTS.items():
        assert abs(
            games[source].sum() - season[output].sum()
        ) < 1e-8

    for source, output in INCOMPLETE_COUNTS.items():
        assert abs(
            games[source].sum() - season[output].sum()
        ) < 1e-8

        missing_col = (
            "missing_yards_games"
            if source == "def_yards_allowed"
            else f"{source}_missing_games"
        )

        assert (
            games[source].isna().sum()
            == season[missing_col].sum()
        )

    return season


def main():
    source = pd.read_parquet(SOURCE)

    games = clean_games(source)
    season = aggregate_season(games)

    # The frozen 2025 regression checks belong here, not in reusable functions.
    assert len(games) == 1812 and games["season"].eq(2025).all()
    assert len(season) == 203 and games["snap_corrected"].sum() == 2

    # Compare with already validated outputs BEFORE writing anything
    existing_games = pd.read_parquet(
        PROCESSED / "cb_game_2025.parquet"
    )
    existing_season = pd.read_parquet(
        PROCESSED / "cb_season_2025.parquet"
    )

    pd.testing.assert_frame_equal(games, existing_games)
    pd.testing.assert_frame_equal(season, existing_season)

    # Only create candidate files after exact comparisons pass
    STAGING.mkdir(parents=True, exist_ok=True)

    games.to_parquet(
        STAGING / "cb_game_2025.parquet", index=False
    )
    season.to_parquet(
        STAGING / "cb_season_2025.parquet", index=False
    )

    print("All candidate datasets match validated outputs.")
    print("Game-level:", games.shape)
    print("Season-level:", season.shape)
    print("Candidate files saved in:", STAGING)


if __name__ == "__main__":
    main()
