"""Preparation checks for public context joins; no statistical model tests."""

from pathlib import Path
import sys
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from collect_context_data import PBP_COLUMNS, prepare_play_context


class ContextDataTests(unittest.TestCase):
    def sources(self):
        rows = []
        for play_id in (10, 20):
            row = {column: None for column in PBP_COLUMNS}
            row.update(game_id="2022_01_BUF_LA", old_game_id="2022090800",
                       play_id=float(play_id), season=2022, season_type="REG", week=1,
                       receiver_player_id="00-TEST", play_type="pass")
            rows.append(row)
        pbp = pd.DataFrame(rows)
        ftn = pd.DataFrame({"nflverse_game_id": ["2022_01_BUF_LA"],
                            "nflverse_play_id": [10], "season": [2022], "week": [1],
                            "is_drop": [False]})
        return pbp, ftn

    def test_unmatched_charting_is_retained_and_not_filled_false(self):
        joined, audit = prepare_play_context(*self.sources(), 2022)
        self.assertEqual(len(joined), 2)
        self.assertEqual(audit["charting_matched_rows"], 1)
        self.assertEqual(audit["charting_unmatched_rows"], 1)
        self.assertFalse(joined.loc[joined.play_id.eq(10), "ftn_is_drop"].iloc[0])
        self.assertTrue(pd.isna(joined.loc[joined.play_id.eq(20), "ftn_is_drop"].iloc[0]))
        self.assertTrue(joined["bdb_game_id"].eq("2022090800").all())
        self.assertNotIn("cb_player_id", joined.columns)
        self.assertNotIn("forced_incompletion", joined.columns)

    def test_duplicate_source_keys_are_rejected(self):
        pbp, ftn = self.sources()
        with self.assertRaisesRegex(ValueError, "Duplicate FTN"):
            prepare_play_context(pbp, pd.concat([ftn, ftn], ignore_index=True), 2022)
        with self.assertRaisesRegex(ValueError, "Duplicate PBP"):
            prepare_play_context(pd.concat([pbp, pbp], ignore_index=True), ftn, 2022)

    def test_week_mismatch_is_rejected(self):
        pbp, ftn = self.sources()
        ftn.loc[:, "week"] = 2
        with self.assertRaisesRegex(ValueError, "week mismatch"):
            prepare_play_context(pbp, ftn, 2022)

    def test_noninteger_identifiers_are_rejected(self):
        pbp, ftn = self.sources()
        pbp.loc[0, "play_id"] = 10.5
        with self.assertRaisesRegex(ValueError, "non-integer"):
            prepare_play_context(pbp, ftn, 2022)

    def test_pilot_window_and_regular_season_are_explicit(self):
        pbp, ftn = self.sources()
        later = pbp.iloc[[0]].copy()
        later.loc[:, "week"] = 10
        later.loc[:, "play_id"] = 30
        postseason = pbp.iloc[[0]].copy()
        postseason.loc[:, "season_type"] = "POST"
        postseason.loc[:, "play_id"] = 40
        joined, _ = prepare_play_context(pd.concat([pbp, later, postseason]), ftn, 2022, 9)
        self.assertEqual(joined.play_id.tolist(), [10, 20])


if __name__ == "__main__":
    unittest.main()
