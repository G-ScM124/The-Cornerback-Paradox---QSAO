"""Numerical and leakage-boundary checks for the receiver-labeling prototype."""

from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd
from scipy.optimize import check_grad

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from assignment_movement_model import objective, preprocess, proposals_from_scores, softmax
from validate_assignment_rules import evaluate_rows


class MovementModelTests(unittest.TestCase):
    def test_group_softmax_and_objective_gradient(self):
        design = np.array([[1., 2], [3, 1], [-1, 0], [0, 2], [2, -2]])
        starts, sizes = np.array([0, 2]), np.array([2, 3])
        truth = np.array([False, True, False, True, False])
        beta = np.array([.2, -.3])
        error = check_grad(lambda b: objective(b, design, truth, starts, sizes)[0],
                           lambda b: objective(b, design, truth, starts, sizes)[1], beta)
        self.assertLess(error, 1e-6)
        probabilities, _ = softmax(np.array([1000., 999, -900, -901, -902]), starts, sizes)
        np.testing.assert_allclose(np.add.reduceat(probabilities, starts), 1)
        shifted, _ = softmax(np.array([1010., 1009, 100, 99, 98]), starts, sizes)
        np.testing.assert_allclose(probabilities, shifted)

    def candidate_rows(self):
        return pd.DataFrame({"gameId": [1, 1, 1, 1], "playId": [1, 1, 2, 2], "cb_id": [7] * 4,
                             "week": [1] * 4, "phase": ["development"] * 4,
                             "pff_manZone": ["Man"] * 4, "receiver_id": [10, 11, 10, 11],
                             "position_bucket": ["WR", "TE", "WR", "TE"],
                             "candidate_distance": [2., 5., 2., 5.],
                             "feature_example": [1., 2., 1., 3.]})

    def test_ties_and_unsupported_candidates_abstain_for_entire_case(self):
        rows = self.candidate_rows()
        scores = np.array([0., 0., 0., 2.])
        probability, _ = softmax(scores, np.array([0, 2]), np.array([2, 2]))
        predictions = proposals_from_scores(rows, scores, probability, [True, True, False, True])
        self.assertEqual(predictions["tied_top"].tolist(), [True, False])
        self.assertEqual(predictions["movement_accepts"].tolist(), [False, False])

    def test_validation_never_refits_preprocessing(self):
        rows = self.candidate_rows()
        _, training, _ = preprocess(rows)
        original_median = training["medians"].copy()
        changed = rows.copy()
        changed["feature_example"] = [np.nan, 999, np.nan, 888]
        changed.loc[0, "position_bucket"] = "QB"
        _, after, supported = preprocess(changed, training)
        self.assertEqual(after["medians"], original_median)
        self.assertFalse(supported.iloc[0])

    def test_movement_allows_positive_distance_error_and_excludes_final_labels(self):
        proposals = pd.DataFrame({"gameId": [1, 2], "playId": [1, 1], "cb_id": [7, 7],
                                  "phase": ["validation", "reserved_final"],
                                  "proposed_receiver_id": [11, 11], "predicted_distance": [5., 5.]})
        # No final label is supplied: evaluating a reserved row would fail.
        labels = pd.DataFrame({"gameId": [1], "playId": [1], "cb_id": [7],
                               "assigned_receiver_id": [10], "true_distance": [2.],
                               "intended_target_id": [11], "assignment_targeted": [False],
                               "pff_secondaryDefensiveCoverageMatchupNflId": [11]})
        evaluated = evaluate_rows(proposals, labels, distance_column="predicted_distance",
                                   true_distance_column="true_distance", require_nearest_distance=False)
        self.assertEqual(len(evaluated), 1)
        self.assertEqual(evaluated["separation_error"].iloc[0], 3.)
        self.assertTrue(evaluated["primary_or_secondary_agrees"].iloc[0])
        self.assertTrue(evaluated["recorded_targeted"].iloc[0])
        with self.assertRaisesRegex(ValueError, "Nearest distance"):
            evaluate_rows(proposals, labels, distance_column="predicted_distance", true_distance_column="true_distance")


if __name__ == "__main__":
    unittest.main()
