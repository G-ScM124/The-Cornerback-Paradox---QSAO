"""Leakage boundaries, independent numeric checks and original-plan scope."""

from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from prepare_study_inputs import merge_checked
from study_models import CrossFit, ForwardFit, Design, fit_coefficients, binary_metrics
from study_positioning import association, aggregate, PositioningStudy
from study_contextual import contextual_associations, Job, add_bands
from study_config import NUMERIC_CONTEXT, CATEGORICAL_CONTEXT, TARGET_NUMERIC, TARGET_CATEGORICAL


def fixture():
    return pd.DataFrame([{
        "cb_id": cb, "gameId": game, "playId": cb+1, "week": 1+game%9,
        "x": (cb-game)/4, "receiver": f"r{(cb+game)%5}",
        "event": int((cb+game*2)%7 == 0), "yards": 2*(cb-game)/4+((cb+game)%3),
    } for cb in range(15) for game in range(18)])


class GroupedModelTests(unittest.TestCase):
    def test_training_excludes_all_same_CB_and_game_records(self):
        rows = fixture()
        model = CrossFit(rows, "event", ("x",), ("receiver",))
        coverage = np.zeros(len(rows), dtype=int)
        for train, test, *_ in model.fits:
            self.assertFalse(set(rows.loc[train, "cb_id"]) & set(rows.loc[test, "cb_id"]))
            self.assertFalse(set(rows.loc[train, "gameId"]) & set(rows.loc[test, "gameId"]))
            coverage += test
        np.testing.assert_array_equal(coverage, np.ones(len(rows)))

    def test_heldout_outcomes_cannot_change_that_folds_prediction(self):
        rows = fixture()
        model = CrossFit(rows, "event", ("x",), ("receiver",))
        p, *_ = model.predict()
        train, test, *_ = model.fits[0]
        changed = rows.copy()
        changed.loc[~train, "event"] = 1-changed.loc[~train, "event"]
        second = CrossFit(changed, "event", ("x",), ("receiver",))
        q, *_ = second.predict()
        np.testing.assert_allclose(p[test], q[test], atol=1e-9)

    def test_later_outcomes_do_not_enter_any_forward_fit(self):
        rows = fixture()
        p, *_ = ForwardFit(rows, "event", ("x",), ("receiver",)).predict()
        changed = rows.copy()
        changed.loc[changed.week.ge(5), "event"] = 1-changed.loc[changed.week.ge(5), "event"]
        q, *_ = ForwardFit(changed, "event", ("x",), ("receiver",)).predict()
        np.testing.assert_allclose(p, q, atol=1e-10, equal_nan=True)
        self.assertTrue(np.isnan(p[rows.week.le(4)]).all())
        self.assertTrue(np.isfinite(p[rows.week.ge(5)]).all())

    def test_training_preprocessing_does_not_learn_unknown_levels(self):
        train = pd.DataFrame({"x": [1., 3., np.nan], "receiver": ["a", "a", "b"]})
        design = Design.fit(train, ("x",), ("receiver",))
        test = pd.DataFrame({"x": [np.nan, 1e9], "receiver": ["unseen", "a"]})
        matrix, unseen = design.transform(test)
        self.assertEqual(unseen["receiver"], 1)
        self.assertEqual(design.medians[0], 2)
        self.assertNotIn("receiver=unseen", design.names)
        self.assertEqual(matrix.toarray()[0, 1], 0)
        self.assertEqual(matrix.toarray()[0, 2], 1)

    def test_weighted_gaussian_fit_matches_dense_ridge_equations(self):
        x = np.column_stack([np.ones(6), np.arange(6), np.arange(6)**2])
        y = np.array([0, 2, 1, 3, 8, 5.])
        weights = np.array([.2, 1, 3, .8, 2, 1])
        penalties = np.array([0, 2, 10.])
        beta, diagnostic = fit_coefficients(sparse.csr_matrix(x), y, weights, penalties, "gaussian")
        expected = np.linalg.solve(x.T@(weights[:, None]*x)+np.diag(penalties), x.T@(weights*y))
        np.testing.assert_allclose(beta, expected, atol=1e-10)
        self.assertTrue(diagnostic["converged"])

    def test_weighted_binary_intercept_matches_weighted_event_rate(self):
        y = np.array([0., 1., 0., 0., 1.])
        weights = np.array([1, 2, .4, 3, .1])
        beta, _ = fit_coefficients(sparse.csr_matrix(np.ones((5, 1))), y, weights, np.zeros(1))
        probability = 1/(1+np.exp(-beta[0]))
        self.assertAlmostEqual(probability, np.average(y, weights=weights), places=7)

    def test_binary_losses_match_explicit_weighted_calculation(self):
        y, p, w = np.array([0., 1., 1.]), np.array([.1, .7, .8]), np.array([2., 1., .5])
        actual = binary_metrics(y, p, w)
        expected = (-2*np.log(.9)-np.log(.7)-.5*np.log(.8))/3.5
        self.assertAlmostEqual(actual["log_loss"], expected)
        self.assertAlmostEqual(actual["brier_score"], np.dot(w, (y-p)**2)/w.sum())

    def test_duplicate_defender_play_records_are_rejected(self):
        rows = fixture()
        with self.assertRaises(ValueError):
            CrossFit(pd.concat([rows, rows.iloc[[0]]]), "event")

    def test_invalid_training_weights_are_rejected(self):
        model = CrossFit(fixture(), "event")
        with self.assertRaises(ValueError):
            model.predict(np.zeros(len(model.rows)))


class AnalysisScopeTests(unittest.TestCase):
    def test_features_do_not_include_outcomes_or_charted_causal_proxies(self):
        features = set(NUMERIC_CONTEXT+CATEGORICAL_CONTEXT+TARGET_NUMERIC+TARGET_CATEGORICAL)
        self.assertFalse(features & {"cb_id", "hadInterception", "charted_interception_worthy",
            "passResult", "completion", "yards_gained", "primary_target_outcome", "passDefensed"})
        self.assertNotIn("passLength", TARGET_NUMERIC)

    def test_shared_game_weights_match_hand_counted_assignment_rates(self):
        rows = pd.DataFrame({"cb_id": [1, 1, 2, 2], "gameId": [10, 11, 10, 11]})
        values = np.array([[1, 1], [1, 0], [1, 0], [1, 1]])
        actual = aggregate(rows, pd.Index([1, 2]), pd.Index([10, 11]), values, np.array([.5, 2.]))
        np.testing.assert_allclose(actual, [[2.5, .5], [2.5, 2.]])

    def test_tied_rank_association_matches_scipy(self):
        x, y = [0, 0, 1, 4, 8], [0, 1, 0, 2, 2]
        self.assertAlmostEqual(association(x, y, "Spearman"), spearmanr(x, y).statistic)

    def test_paired_comparisons_use_same_scores_and_players(self):
        ids = pd.Index([1, 2, 3, 4, 5])
        table = pd.DataFrame({"full_mean": [-2., -1, 0, 1, 2],
            "full_PD_rate": [25., 20, 30, 10, 5], "full_INT_rate": [0., 0, 5, 10, 0],
            "full_INTs": [0., 0, 2, 1, 0]}, index=ids)
        definitions = [{"ids": ids, "predictor": "full_mean", "outcome": "full", "method": "Spearman", "kind": k}
                       for k in ["PD_minus_INT_correlation", "rate_minus_count_alignment"]]
        actual = PositioningStudy.statistics(table, definitions)
        expected_pd = spearmanr(table.full_mean, table.full_PD_rate).statistic-spearmanr(table.full_mean, table.full_INT_rate).statistic
        expected_count = spearmanr(-table.full_mean, table.full_INT_rate).statistic-spearmanr(-table.full_mean, table.full_INTs).statistic
        np.testing.assert_allclose(actual, [expected_pd, expected_count])

    def test_completion_residual_change_uses_consistent_orientation(self):
        ids = pd.Index([1, 2, 3, 4], name="cb_id")
        scores = pd.DataFrame({"full_mean": [-1., 0, 1, 2]}, index=ids)
        cb = pd.DataFrame({"observed_rate": [20., 40, 60, 80], "residual_rate": [20., 0, -20, -40]}, index=ids)
        job = Job("crossfit_completion", "context", "completion", "binary", None, None, None)
        records = contextual_associations(job, cb, scores, {"original_94": list(ids)})
        change = [r for r in records if r["statistic"] == "residual_minus_oriented_raw"]
        for row in change:
            self.assertAlmostEqual(row["estimate"], 0)

    def test_many_to_many_source_join_cannot_expand_units(self):
        left = pd.DataFrame({"id": [1, 2]})
        right = pd.DataFrame({"id": [1, 1], "value": [0, 1]})
        with self.assertRaises(pd.errors.MergeError):
            merge_checked(left, right, ["id"])

    def test_band_keys_are_matched_by_value_not_input_order(self):
        point = pd.DataFrame({"key": ["b", "a"], "estimate": [2, 1]})
        draws = pd.DataFrame({"key": ["a", "b", "a", "b"], "draw": [0, 0, 1, 1], "estimate": [0., 10, 2, 20]})
        result = add_bands(point, draws, ["key"]).set_index("key")
        self.assertAlmostEqual(result.loc["a", "credible_lower_95"], .05)
        self.assertAlmostEqual(result.loc["b", "credible_upper_95"], 19.75)


if __name__ == "__main__":
    unittest.main()
