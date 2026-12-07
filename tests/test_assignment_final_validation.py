"""Frozen-fit independence, final-partition boundaries and paired arithmetic."""

from pathlib import Path
import sys
import copy
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from assignment_movement_model import preprocess
from assignment_final_validation import frozen_predictions, join_reference, ratios, summarize


def source():
    rows = pd.DataFrame({"gameId": [1, 1, 2, 2], "playId": [1]*4, "cb_id": [7]*4,
        "week": [1, 1, 2, 2], "phase": ["development"]*4, "pff_manZone": ["Man"]*4,
        "receiver_id": [10, 11, 10, 11], "position_bucket": ["WR", "TE", "WR", "TE"],
        "candidate_distance": [2., 5, 3, 6], "feature_example": [1., 2, 1, 3]})
    design, settings, _ = preprocess(rows)
    model = {"preprocessing": settings, "coefficients": [.3]*design.shape[1]}
    final = rows.copy()
    final["week"], final["phase"] = 7, "reserved_final"
    return final, model


class FinalValidationTests(unittest.TestCase):
    def test_final_predictions_do_not_refit_preprocessing_or_use_reference_labels(self):
        features, model = source()
        original = copy.deepcopy(model)
        _, first, _, p = frozen_predictions(features, model)
        changed = features.copy()
        changed["assigned_receiver_id"] = [11, 11, 10, 10]
        _, second, _, q = frozen_predictions(changed, model)
        self.assertEqual(model, original)
        np.testing.assert_allclose(p, q)
        pd.testing.assert_series_equal(first.proposed_receiver_id, second.proposed_receiver_id)

    def test_nonfinal_input_is_rejected(self):
        features, model = source()
        features.loc[0, "week"] = 6
        with self.assertRaises(ValueError):
            frozen_predictions(features, model)

    def test_final_scoring_uses_the_same_endpoint_not_release_distance(self):
        candidates, model = source()
        _, proposed, _, _ = frozen_predictions(candidates, model)
        reference = candidates.groupby(["gameId", "playId", "cb_id"]).first().reset_index()[["gameId", "playId", "cb_id", "week"]]
        reference["assigned_receiver_id"], reference["intended_target_id"] = 10, 11
        reference["assignment_targeted"] = False
        reference["pff_secondaryDefensiveCoverageMatchupNflId"] = 11
        reference["release_separation_yards"] = 999.
        result = join_reference(proposed, candidates, reference)
        np.testing.assert_allclose(result.recorded_distance_at_input_end, [2., 3])
        np.testing.assert_allclose(result.distance_error, result.proposed_distance_at_input_end-[2., 3])
        self.assertTrue(result.primary_or_secondary_agrees.all())

    def test_absent_reference_receiver_is_not_silently_dropped(self):
        candidates, model = source()
        _, proposed, _, _ = frozen_predictions(candidates, model)
        reference = pd.DataFrame({"gameId": [1, 2], "playId": [1, 1], "cb_id": [7, 7], "week": [7, 7],
            "assigned_receiver_id": [99, 99], "intended_target_id": [10, 10], "assignment_targeted": [False, False],
            "pff_secondaryDefensiveCoverageMatchupNflId": [np.nan, np.nan]})
        with self.assertRaisesRegex(ValueError, "absent"):
            join_reference(proposed, candidates, reference)

    def test_weighted_ratios_match_explicit_count_and_error_definitions(self):
        totals = np.array([10., 8, 6, 7, 3, 2, 1, -4, 8, 16])
        np.testing.assert_allclose(ratios(totals), [.8, .75, .6, .875, .5, 1/3, -.5, 1., np.sqrt(2)])

    def test_zero_acceptance_remains_undefined(self):
        totals = np.zeros(10)
        totals[0] = 10
        result = ratios(totals)
        self.assertEqual(result[0], 0)
        self.assertTrue(np.isnan(result[1]))
        self.assertTrue(np.isnan(result[-1]))

    def test_paired_comparison_uses_all_same_cases(self):
        base = pd.DataFrame({"gameId": [1, 2], "pff_manZone": ["Man", "Man"], "recorded_distance_band": ["0–<2"]*2,
            "target_known": [True, True], "recorded_targeted": [True, False], "proposed_targeted": [True, False],
            "distance_error": [0., 0], "primary_agrees": [True, True], "primary_or_secondary_agrees": [True, True],
            "movement_accepts": [True, True], "nearest_accepts": [True, True]})
        nearest = base.copy()
        nearest["primary_agrees"] = False
        nearest["primary_or_secondary_agrees"] = False
        summary, paired, draws, _ = summarize({"Movement choice": (base, "movement_accepts"),
            "Nearest receiver": (nearest, "nearest_accepts")}, pd.Index([1, 2]), repetitions=4)
        np.testing.assert_allclose(paired.estimate, 1.)
        np.testing.assert_allclose(paired.conditional_lower_95, 1.)
        self.assertTrue(np.isfinite(draws[:, :, 0]).all())


if __name__ == "__main__":
    unittest.main()
