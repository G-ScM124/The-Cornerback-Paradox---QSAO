"""Leakage, cold-start and scoring checks for the fixed temporal references."""

from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_passer_context import fit_reference, predict, score_predictions


class TemporalPasserTests(unittest.TestCase):
    def early(self):
        return pd.DataFrame({"game_id": ["early1"] * 3 + ["early2"] * 3,
                             "play_id": range(6), "passer_player_id": ["A"] * 3 + ["B"] * 3,
                             "charted_interception_worthy": [True, True, False, True, False, False],
                             "actual_interception": [True, False, False, True, True, False]})

    def later(self):
        return pd.DataFrame({"game_id": ["late1", "late2"], "play_id": [1, 1], "week": [10, 11],
                             "passer_player_id": ["A", "C"], "passer_player_name": ["A name", "C name"],
                             "charted_interception_worthy": [True, False], "actual_interception": [True, False]})

    def test_later_flags_and_outcomes_cannot_change_predictions(self):
        counts, reference = fit_reference(self.early())
        later = self.later()
        initial = predict(later, counts, reference)
        later["charted_interception_worthy"] = pd.NA
        later["actual_interception"] = ~later["actual_interception"]
        pd.testing.assert_frame_equal(initial, predict(later, counts, reference))
        self.assertNotIn("actual_interception", initial)
        self.assertNotIn("charted_interception_worthy", initial)

    def test_unseen_passer_defaults_to_training_pooled_rate(self):
        counts, reference = fit_reference(self.early())
        predicted = predict(self.later(), counts, reference)
        unseen = predicted.loc[predicted.passer_player_id.eq("C")].iloc[0]
        self.assertFalse(unseen.passer_seen_early)
        for metric in ["p_pooled", "p_past_INT", "p_past_worthy"]:
            self.assertAlmostEqual(unseen[metric], 3 / 6)
        self.assertAlmostEqual(reference["pooled_INT_given_worthy"], 2 / 3)
        self.assertAlmostEqual(reference["pooled_INT_given_not_worthy"], 1 / 3)

    def test_loss_direction_and_paired_pooled_difference(self):
        predictions = pd.DataFrame({"game_id": ["g1", "g1", "g2"], "play_id": [1, 2, 1],
                                    "p_pooled": [.5, .5, .5], "p_past_INT": [.8, .8, .2],
                                    "p_past_worthy": [.4, .4, .4]})
        outcomes = predictions[["game_id", "play_id"]].assign(actual_interception=[True, True, False])
        _, summary, _ = score_predictions(predictions, outcomes, repetitions=50)
        good = summary.loc[summary.reference.eq("Past passer INT")].iloc[0]
        self.assertAlmostEqual(good.log_loss, -np.log(.8))
        self.assertAlmostEqual(good.Brier_score, .04)
        self.assertAlmostEqual(good.Brier_score_change_from_pooled, -.21)
        self.assertLess(good.log_loss_change_upper_95, 0)
        pooled = summary.loc[summary.reference.eq("Pooled")].iloc[0]
        self.assertEqual(pooled.log_loss_change_lower_95, 0)
        self.assertEqual(pooled.log_loss_change_upper_95, 0)
        again = score_predictions(predictions, outcomes, repetitions=50)[1]
        pd.testing.assert_frame_equal(summary, again)

    def test_unsupported_training_labels_stop_instead_of_imputation(self):
        early = self.early()
        early["charted_interception_worthy"] = pd.array(early["charted_interception_worthy"], dtype="boolean")
        early.loc[0, "charted_interception_worthy"] = pd.NA
        with self.assertRaisesRegex(ValueError, "Unknown training"):
            fit_reference(early)


if __name__ == "__main__":
    unittest.main()
