"""Checks for weighted game grouping, sparse denominators and pooled scope."""

from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from passer_opportunity_uncertainty import calculate, rates


class PasserUncertaintyTests(unittest.TestCase):
    def rows(self):
        rows = pd.DataFrame({
            "game_id": ["g1", "g1", "g2", "g3", "g2", "g3"],
            "play_id": [1, 2, 1, 1, 2, 2],
            "passer_player_id": ["A", "A", "A", "A", "B", "C"],
            "passer_player_name": ["Passer A"] * 4 + ["Passer B", "Passer C"],
            "charted_interception_worthy": pd.array([True, True, True, False, True, pd.NA], dtype="boolean"),
            "actual_interception": [True, False, False, True, True, False],
        })
        return rows

    def test_correct_intersection_numerator_and_full_pooled_scope(self):
        summary, pooled, _, metadata = calculate(self.rows(), repetitions=20, minimum_attempts=3)
        row = summary.iloc[0]
        self.assertEqual(row["passer_player_id"], "A")
        self.assertEqual(row["worthy_INTs"], 1)
        self.assertEqual(row["unflagged_INTs"], 1)
        self.assertAlmostEqual(row["INT_pct_among_worthy"], 100 / 3)
        self.assertEqual(row["games_with_worthy_throws"], 2)
        self.assertEqual(pooled["known_attempts"].iloc[0], 5)
        self.assertEqual(pooled.loc[pooled.metric.eq("INT_pct_among_worthy"), "estimate"].iloc[0], 50)
        self.assertEqual(metadata["unknown_charting_attempts_excluded"], 1)

    def test_one_shared_weight_for_all_attempts_in_a_game(self):
        _, _, draws, _ = calculate(self.rows(), repetitions=20, seed=42, minimum_attempts=3)
        first_weights = np.random.default_rng(42).dirichlet(np.ones(3), size=20)[0] * 3
        # A has two worthy throws / one worthy INT in g1, one worthy throw in g2.
        expected = 100 * first_weights[0] / (2 * first_weights[0] + first_weights[1])
        self.assertAlmostEqual(draws.loc[draws.draw.eq(0), "INT_pct_among_worthy"].iloc[0], expected)
        other = calculate(self.rows(), repetitions=20, seed=42, minimum_attempts=3)[2]
        pd.testing.assert_frame_equal(draws, other)

    def test_zero_denominators_remain_undefined_and_duplicates_fail(self):
        result = rates(np.array([[0., 0, 0, 0], [1., 0, 1, 0]]))
        self.assertTrue(np.isnan(result[0]).all())
        self.assertTrue(np.isnan(result[1, 2]))
        self.assertEqual(result[1, 1], 100.)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            calculate(pd.concat([self.rows(), self.rows()]), minimum_attempts=3)


if __name__ == "__main__":
    unittest.main()
