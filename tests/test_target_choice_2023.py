"""Conditional choice arithmetic, future-label independence and geometry scope."""

from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd
from scipy import sparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from study_target_choice_2023 import (choice_probabilities, choice_objective, metrics, layout,
                                     receiver_geometry, ChoiceModel, FORBIDDEN, NUMERIC, CATEGORICAL, OPENNESS)
from study_receiver_context import receiver_reference_audit


def choice_fixture():
    return pd.DataFrame([{"game_id": game, "play_id": play, "receiver_id": receiver,
        "targeted": int(receiver == (play+game)%3), "receiver_position_bucket": ["WR", "TE", "RB"][receiver],
        "QB_position": f"QB:{receiver}", "scheme_position": f"Man:{receiver}", "down_position": f"1:{receiver}",
        "own_depth": float(receiver*5+play), "own_depth_squared": float((receiver*5+play)**2),
        "lateral_from_center": float(receiver*7), OPENNESS: np.log1p(receiver+play/4)}
        for game in [1, 2] for play in range(6) for receiver in range(3)])


class ChoiceTests(unittest.TestCase):
    def test_casewise_softmax_is_invariant_to_play_constant_shifts(self):
        eta = np.array([1000., 1001, 999, -2000, -1998])
        starts, sizes = np.array([0, 3]), np.array([3, 2])
        p, _ = choice_probabilities(eta, starts, sizes)
        q, _ = choice_probabilities(eta+np.repeat([50., -100], sizes), starts, sizes)
        np.testing.assert_allclose(p, q, atol=1e-12)
        np.testing.assert_allclose(np.add.reduceat(p, starts), 1)

    def test_weighted_objective_matches_manual_case_likelihood_and_gradient(self):
        x = np.array([[1., -2], [1, 2], [1, 1], [1, -1], [1, 3]])
        y = np.array([0., 1, 0, 1, 0])
        starts, sizes = np.array([0, 2]), np.array([2, 3])
        weights, penalty, beta = np.array([.4, 2.]), np.array([0., 3]), np.array([.2, -.3])
        loss, gradient = choice_objective(beta, sparse.csr_matrix(x), y, starts, sizes, weights, penalty)
        expected = .5*np.dot(penalty, beta**2)
        eta = x@beta
        for k, (start, size) in enumerate(zip(starts, sizes)):
            p = np.exp(eta[start:start+size])/np.exp(eta[start:start+size]).sum()
            expected -= weights[k]*np.log(p[y[start:start+size].astype(bool)][0])
        self.assertAlmostEqual(loss, expected)
        eps = 1e-6
        for j in range(len(beta)):
            change = np.zeros(len(beta));change[j] = eps
            a = choice_objective(beta+change, sparse.csr_matrix(x), y, starts, sizes, weights, penalty)[0]
            b = choice_objective(beta-change, sparse.csr_matrix(x), y, starts, sizes, weights, penalty)[0]
            self.assertAlmostEqual(gradient[j], (a-b)/(2*eps), places=6)

    def test_uniform_ties_do_not_create_perfect_top_one_accuracy(self):
        rows = choice_fixture()
        starts, sizes = layout(rows)
        result = metrics(rows, np.ones(len(rows))/3, np.ones(len(starts)))
        self.assertAlmostEqual(result["tie_adjusted_top1_accuracy"], 1/3)
        self.assertAlmostEqual(result["multiclass_log_loss"], np.log(3))
        self.assertAlmostEqual(result["multiclass_brier"], 2/3)

    def test_later_target_labels_do_not_fit_coefficients_or_preprocessing(self):
        rows = choice_fixture()
        train = rows.loc[rows.game_id.eq(1)].reset_index(drop=True)
        test = rows.loc[rows.game_id.eq(2)].reset_index(drop=True)
        model = ChoiceModel(train, test, openness=True)
        p, _ = model.fit_predict(np.ones(6))
        changed = test.copy()
        changed["targeted"] = changed.receiver_id.eq((changed.play_id+1)%3).astype(int)
        other = ChoiceModel(train, changed, openness=True)
        q, _ = other.fit_predict(np.ones(6))
        np.testing.assert_allclose(p, q, atol=1e-10)
        np.testing.assert_array_equal(model.design.medians, other.design.medians)

    def test_features_exclude_source_target_and_post_throw_information(self):
        self.assertFalse((set(NUMERIC)|set(CATEGORICAL)|{OPENNESS}) & FORBIDDEN)

    def test_nonbinary_or_multiple_training_targets_are_rejected(self):
        rows = choice_fixture()
        train = rows.loc[rows.game_id.eq(1)].reset_index(drop=True)
        test = rows.loc[rows.game_id.eq(2)].reset_index(drop=True)
        for value in [1.5, 2.]:
            changed = train.copy()
            changed["targeted"] = changed.targeted.astype(float)
            changed.loc[changed.targeted.eq(1), "targeted"] = value
            with self.assertRaises(ValueError):
                ChoiceModel(changed, test, openness=True)

    def test_nonpositive_play_weights_are_rejected(self):
        rows = choice_fixture()
        train = rows.loc[rows.game_id.eq(1)].reset_index(drop=True)
        test = rows.loc[rows.game_id.eq(2)].reset_index(drop=True)
        model = ChoiceModel(train, test, openness=True)
        with self.assertRaises(ValueError):
            model.fit_predict(np.zeros(6))
        with self.assertRaises(ValueError):
            metrics(test, np.ones(len(test))/3, -np.ones(6))

    def test_invalid_probability_normalization_is_rejected(self):
        rows = choice_fixture()
        with self.assertRaises(AssertionError):
            metrics(rows, np.ones(len(rows))*.5, np.ones(12))

    def test_geometry_is_unchanged_when_target_labels_swap_between_candidates(self):
        rows = pd.DataFrame({"game_id": [1]*4, "play_id": [1]*4, "nfl_id": [10, 11, 20, 21],
            "player_name": ["a", "b", "c", "d"], "player_side": ["Offense", "Offense", "Defense", "Defense"],
            "player_role": ["Targeted Receiver", "Other Route Runner", "Defensive Coverage", "Defensive Coverage"],
            "x": [0., 10, 1, 8], "y": [0., 0, 0, 0]})
        a = receiver_geometry(rows)
        changed = rows.copy()
        changed.loc[0, "player_role"], changed.loc[1, "player_role"] = "Other Route Runner", "Targeted Receiver"
        b = receiver_geometry(changed)
        np.testing.assert_allclose(a.nearest_coverage_distance, [1., 2])
        np.testing.assert_allclose(a.nearest_coverage_distance, b.nearest_coverage_distance)
        self.assertFalse(a.targeted.equals(b.targeted))

    def test_two_intended_targets_stop_geometry_preparation(self):
        rows = pd.DataFrame({"game_id": [1]*3, "play_id": [1]*3, "nfl_id": [10, 11, 20],
            "player_name": ["a", "b", "c"], "player_side": ["Offense", "Offense", "Defense"],
            "player_role": ["Targeted Receiver", "Targeted Receiver", "Defensive Coverage"],
            "x": [0., 10, 1], "y": [0., 0, 0]})
        with self.assertRaises(ValueError):
            receiver_geometry(rows)


class ReceiverAdjustmentTests(unittest.TestCase):
    def test_reference_support_excludes_every_focal_CB_assignment(self):
        rows = pd.DataFrame({"cb_id": [1, 1, 2, 2, 3], "assigned_receiver_id": [10]*5,
            "pff_manZone": ["Man", "Man", "Man", "Zone", "Man"], "route_reference_n": [2, 2, 3, 0, 3],
            "release_separation_yards": [2., 4, 6, 8, 10], "route_expected_separation": [3., 3, 5, 7, 9],
            "route_adjusted_separation": [-1., 1, 1, 1, 1]})
        audited = receiver_reference_audit(rows)
        self.assertAlmostEqual(audited.other_CB_receiver_raw_mean.iloc[0], 8)
        self.assertAlmostEqual(audited.other_CB_receiver_raw_mean.iloc[4], 5)
        wrong = rows.copy();wrong.loc[0, "route_reference_n"] = 4
        with self.assertRaises(AssertionError):
            receiver_reference_audit(wrong)


if __name__ == "__main__":
    unittest.main()
