"""Count-weighting, missingness and source-preservation checks for 2025 periods."""

from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from prepare_coverage_periods_2025 import prepare_periods


class CoveragePeriodTests(unittest.TestCase):
    def games(self):
        return pd.DataFrame({"season": [2025] * 3, "pfr_player_id": ["A"] * 3,
                             "game_id": ["g1", "g2", "g3"], "week": [1, 2, 10],
                             "pfr_player_name": ["Player"] * 3, "team": ["X", "Y", "Y"],
                             "def_targets": [1., 9., 0.], "def_completions_allowed": [1., 0., 0.],
                             "def_ints": [0., 1., 0.], "def_adot": [2., 12., np.nan],
                             "def_yards_allowed": [2., np.nan, np.nan]})

    def test_sum_counts_instead_of_averaging_weekly_percentages(self):
        periods, paired, _, _, _ = prepare_periods(self.games())
        early = periods.loc[periods.period.eq("early")].iloc[0]
        self.assertEqual(early.completion_pct_allowed, 10.)
        self.assertEqual(early.INTs_per_100_source_targets, 10.)
        self.assertEqual(early.target_weighted_adot, 11.)
        self.assertEqual(early.teams, "X, Y")
        self.assertEqual(len(paired), 1)

    def test_zero_targets_and_unknown_positive_target_depth_stay_missing(self):
        games = self.games()
        games.loc[1, "def_adot"] = np.nan
        periods, _, _, _, _ = prepare_periods(games)
        early = periods.loc[periods.period.eq("early")].iloc[0]
        late = periods.loc[periods.period.eq("late")].iloc[0]
        self.assertEqual(early.targets_missing_depth, 9.)
        self.assertTrue(pd.isna(early.target_weighted_adot))
        self.assertTrue(pd.isna(late.completion_pct_allowed))
        self.assertTrue(pd.isna(late.INTs_per_100_source_targets))

    def test_partition_warnings_do_not_change_source_counts(self):
        games = self.games()
        games.loc[0, "def_ints"] = 1
        games.loc[1, "def_yards_allowed"] = 12
        original = games.copy(deep=True)
        periods, _, _, _, review = prepare_periods(games)
        pd.testing.assert_frame_equal(games, original)
        self.assertEqual(review.completions_plus_INTs_exceed_targets.sum(), 1)
        self.assertEqual(review.positive_yards_with_zero_completions.sum(), 1)
        self.assertEqual(periods.interceptions.sum(), 2)

    def test_duplicate_source_keys_and_invalid_completion_counts_stop(self):
        games = self.games()
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            prepare_periods(pd.concat([games, games]))
        games.loc[0, "def_completions_allowed"] = 2
        with self.assertRaisesRegex(ValueError, "Completions exceed"):
            prepare_periods(games)


if __name__ == "__main__":
    unittest.main()
