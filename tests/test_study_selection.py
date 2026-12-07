"""Unknown-label handling and independent proofs of marginal slope bounds."""

from itertools import product
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from study_selection import label_primary_status, slope_box, with_rates, verify_credit


class TargetStatusTests(unittest.TestCase):
    def test_unobserved_responsibility_is_unknown_even_with_known_intended_target(self):
        rows = pd.DataFrame({"primary_receiver_id": [1., 2, np.nan, 1, np.nan],
                             "intended_target_id": [1., 1, 1, np.nan, np.nan]})
        actual = label_primary_status(rows)
        pd.testing.assert_series_equal(actual, pd.Series([True, False, pd.NA, pd.NA, pd.NA], dtype="boolean"))

    def test_invalid_player_IDs_are_rejected(self):
        for value in [0., -2, 1.5, np.inf]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                label_primary_status(pd.DataFrame({"primary_receiver_id": [value], "intended_target_id": [1.]}))

    def test_unknown_target_bounds_include_all_missing_labels(self):
        counts = pd.DataFrame({"participations": [10., 5, 4], "known_targets": [2., 0, 0],
            "known_untargeted": [5., 0, 4], "unknown_target_status": [3., 5, 0],
            "primary_recorded": [7., 0, 4], "measured_positioning": [6., 0, 4],
            "man_records": [5., 0, 4], "unknown_scheme_records": [0., 0, 0]})
        rates = with_rates(counts)
        np.testing.assert_allclose(rates.target_pct_lower, [20., 0, 0])
        np.testing.assert_allclose(rates.target_pct_upper, [50., 100, 0])
        self.assertTrue(np.isnan(rates.target_pct_known_only.iloc[1]))
        self.assertAlmostEqual(rates.target_pct_known_only.iloc[0], 200/7)

    def test_unknown_status_partition_cannot_be_silently_inconsistent(self):
        counts = pd.DataFrame({"participations": [10.], "known_targets": [2.], "known_untargeted": [5.],
            "unknown_target_status": [4.], "primary_recorded": [6.], "man_records": [5.], "unknown_scheme_records": [0.]})
        with self.assertRaises(ValueError):
            with_rates(counts)

    def test_unmatched_receiver_responsibility_does_not_prevent_INT_credit_verification(self):
        rows = pd.DataFrame({"gameId": [10, 10], "playId": [1, 1], "cb_id": [100, 101],
            "passResult": ["IN", "IN"], "hadInterception": [1, 0], "intended_target_id": [np.nan, np.nan]})
        context = pd.DataFrame({"bdb_game_id": [10], "play_id": [1], "complete_pass": [0],
            "incomplete_pass": [0], "interception": [1], "receiver_player_id": ["WR"], "interception_player_id": ["CB1"]})
        bridge = pd.DataFrame({"nfl_id": [100, 101], "gsis_id": ["CB1", "CB2"]})
        result = verify_credit(rows, context, bridge)
        self.assertTrue(result.pbp_CB_credit_agrees.all())
        self.assertTrue(result.pbp_target_identity_agrees.isna().all())
        changed = rows.copy()
        changed.loc[1, "hadInterception"] = 1
        with self.assertRaises(ValueError):
            verify_credit(changed, context, bridge)


class SlopeBoundTests(unittest.TestCase):
    def check_exhaustive(self, x, lower, upper, controls=None):
        design = np.column_stack([np.ones(len(x)), x] + ([] if controls is None else [controls]))
        values = []
        for corners in product([0, 1], repeat=len(x)):
            y = np.where(corners, upper, lower)
            values.append(np.linalg.lstsq(design, y, rcond=None)[0][1])
        bound = slope_box(x, lower, upper, controls)
        self.assertAlmostEqual(bound["slope_lower"], min(values), places=10)
        self.assertAlmostEqual(bound["slope_upper"], max(values), places=10)

    def test_box_extrema_match_every_corner_by_independent_OLS(self):
        self.check_exhaustive(np.array([-2., -1, 0, 1, 4]),
                              np.array([5., 10, 8, 20, 0]), np.array([50., 20, 40, 30, 50]))

    def test_controlled_box_extrema_match_independent_full_design_OLS(self):
        x = np.array([-2., -1, .2, 1, 4, 3])
        controls = np.array([0., 1, 0, 1, 0, 1])[:, None]
        self.check_exhaustive(x, np.array([5., 10, 8, 20, 0, 15]),
                              np.array([50., 20, 40, 30, 50, 35]), controls)

    def test_complete_labels_collapse_to_one_slope(self):
        x = np.array([-3., -1, 2, 4])
        y = np.array([3., 5, 7, 14])
        result = slope_box(x, y, y)
        self.assertAlmostEqual(result["slope_lower"], result["slope_upper"])
        expected = np.polyfit(x, y, 1)[0]
        self.assertAlmostEqual(result["slope_lower"], expected)

    def test_all_zero_and_all_one_scenarios_need_not_bound_the_slope(self):
        x = np.array([-1., 0, 1])
        low, high = np.zeros(3), np.ones(3)
        result = slope_box(x, low, high)
        self.assertLess(result["slope_lower"], 0)
        self.assertGreater(result["slope_upper"], 0)
        self.assertAlmostEqual(np.polyfit(x, low, 1)[0], 0)
        self.assertAlmostEqual(np.polyfit(x, high, 1)[0], 0)

    def test_scores_explained_by_controls_return_undefined(self):
        x = np.arange(5.)
        result = slope_box(x, np.zeros(5), np.ones(5), x[:, None])
        self.assertTrue(np.isnan(result["slope_lower"]))
        self.assertTrue(np.isnan(result["slope_upper"]))

    def test_invalid_or_reversed_intervals_stop_the_analysis(self):
        with self.assertRaises(ValueError):
            slope_box([0., 1, 2], [0., 3, 0], [1., 2, 1])


if __name__ == "__main__":
    unittest.main()
