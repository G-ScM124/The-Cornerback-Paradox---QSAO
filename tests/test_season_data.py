"""Offline regression and failure checks; synthetic seasons never touch project data."""

from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import collect_season
from season_data import add_metrics, aggregate_season, build_season


class SeasonDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.defense = pd.read_parquet(ROOT / "data/snapshots/defense_2025.parquet")
        cls.rosters = pd.read_parquet(ROOT / "data/raw/weekly_rosters_2025.parquet")
        cls.snaps = pd.read_parquet(ROOT / "data/raw/snap_counts_2025.parquet")
        cls.games = pd.read_parquet(ROOT / "data/processed/cb_game_2025.parquet")
        cls.totals = pd.read_parquet(ROOT / "data/processed/cb_season_2025.parquet")

    def synthetic_sources(self, season=2026):
        """Relabel a restricted baseline solely to exercise later-season code paths."""
        excluded = {"2025_01_MIA_IND", "2025_10_ATL_IND"}
        frames = [self.defense.copy(), self.rosters.copy(), self.snaps.copy()]
        for i, frame in enumerate(frames):
            if "game_id" in frame:
                frame = frame.loc[~frame["game_id"].isin(excluded) & frame["week"].le(12)].copy()
                frame["game_id"] = frame["game_id"].str.replace("2025_", f"{season}_", regex=False)
            frame["season"] = season
            frames[i] = frame
        return frames

    def test_generalized_builder_exactly_matches_frozen_baseline(self):
        games, totals, coverage = build_season(self.defense, self.rosters, self.snaps, 2025)
        pd.testing.assert_frame_equal(games, self.games)
        pd.testing.assert_frame_equal(totals, self.totals)
        self.assertEqual((coverage["source_games"], coverage["cb_games"]), (272, 268))
        self.assertEqual(len(coverage["source_games_without_cb"]), 4)

    def test_later_season_uses_dynamic_dimensions_and_no_old_corrections(self):
        games, totals, coverage = build_season(*self.synthetic_sources(), 2026)
        self.assertTrue(games["season"].eq(2026).all())
        self.assertEqual(games["snap_corrected"].sum(), 0)
        self.assertEqual(coverage["week_max"], 12)
        self.assertEqual(totals["games"].sum(), len(games))
        self.assertLess(len(games), len(self.games))

    def test_historical_season_keeps_true_year_and_no_2025_corrections(self):
        games, totals, coverage = build_season(*self.synthetic_sources(2024), 2024)
        self.assertTrue(games["season"].eq(2024).all())
        self.assertTrue(games["game_id"].str.startswith("2024_").all())
        self.assertEqual(games["snap_corrected"].sum(), 0)
        self.assertEqual(coverage["season"], 2024)
        self.assertEqual(totals["games"].sum(), len(games))

    def test_collector_cannot_replace_protected_2025(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            args = ["collect_season.py", "--season", "2025"]
            with patch.object(collect_season, "ROOT", root), patch.object(sys, "argv", args):
                from contextlib import redirect_stderr
                with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                    collect_season.main()
            self.assertEqual(caught.exception.code, 2)
            self.assertFalse((root / "data").exists())

    def test_missing_snap_halts_build(self):
        defense, rosters, snaps = self.synthetic_sources()
        player_id = self.games.loc[self.games["week"].eq(2), "pfr_player_id"].iloc[0]
        snaps = snaps.loc[~snaps["pfr_player_id"].eq(player_id)]
        with self.assertRaises(AssertionError):
            build_season(defense, rosters, snaps, 2026)

    def test_conflicting_roster_key_halts_build(self):
        defense, rosters, snaps = self.synthetic_sources()
        conflict = rosters.loc[rosters["pfr_id"].notna()].head(1).copy()
        conflict["depth_chart_position"] = "TEST_CONFLICT"
        with self.assertRaisesRegex(AssertionError, "Conflicting weekly roster"):
            build_season(defense, pd.concat([rosters, conflict], ignore_index=True), snaps, 2026)

    def test_rates_preserve_missingness_and_zero_denominators(self):
        metrics = add_metrics(self.totals)
        self.assertTrue(metrics.loc[metrics["missing_yards_games"].gt(0), "yards_per_target_complete"].isna().all())
        row = self.totals.head(1).copy()
        row[["targets", "interceptions", "defensive_snaps"]] = 0
        result = add_metrics(row)
        self.assertTrue(result[["int_per_100_targets", "targets_per_100_def_snaps", "int_ci_lower", "int_ci_upper"]].isna().all().all())
        positive = metrics["targets"].gt(0)
        np.testing.assert_allclose(
            metrics.loc[positive, "int_per_1000_def_snaps"],
            metrics.loc[positive, "targets_per_100_def_snaps"] * metrics.loc[positive, "int_per_100_targets"] / 10,
        )

    def test_player_seasons_are_not_pooled(self):
        later, totals, _ = build_season(*self.synthetic_sources(), 2026)
        combined = aggregate_season(pd.concat([self.games, later], ignore_index=True))
        self.assertEqual(len(combined), len(self.totals) + len(totals))
        self.assertFalse(combined.duplicated(["season", "pfr_player_id"]).any())

    def test_local_import_archives_sources_and_preserves_baseline(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source_dir = root / "inputs"
            source_dir.mkdir()
            for name, frame in zip(["defense", "weekly_rosters", "snap_counts"], self.synthetic_sources()):
                frame.to_parquet(source_dir / f"{name}_2026.parquet", index=False)
            processed = root / "data/processed"
            processed.mkdir(parents=True)
            baseline = processed / "cb_game_2025.parquet"
            baseline.write_bytes(b"baseline must remain untouched")
            args = ["collect_season.py", "--season", "2026", "--source-dir", str(source_dir)]
            with patch.object(collect_season, "ROOT", root), patch.object(sys, "argv", args), redirect_stdout(io.StringIO()):
                collect_season.main()
            self.assertEqual(baseline.read_bytes(), b"baseline must remain untouched")
            games = pd.read_parquet(processed / "cb_game_2026.parquet")
            self.assertTrue(games["season"].eq(2026).all())
            meta = json.loads((processed / "cb_coverage_2026.json").read_text())
            manifest = json.loads((root / meta["source_manifest"]).read_text())
            self.assertEqual(manifest["status"], "validated")
            self.assertEqual(len(manifest["datasets"]), 3)

    def test_failed_import_does_not_publish_processed_files(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            args = ["collect_season.py", "--season", "2026", "--source-dir", str(root)]
            with patch.object(collect_season, "ROOT", root), patch.object(sys, "argv", args):
                with self.assertRaises(SystemExit):
                    collect_season.main()
            self.assertFalse((root / "data/processed").exists())
            manifest_path = next((root / "data/raw/2026").glob("*/manifest.json"))
            self.assertEqual(json.loads(manifest_path.read_text())["status"], "failed")


if __name__ == "__main__":
    unittest.main()
