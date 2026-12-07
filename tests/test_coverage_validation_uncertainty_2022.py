"""Check refitted game-weight validation against explicit weighted calculations."""

from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import test_coverage_validation_2022 as fixtures
from coverage_routes import leave_cb_out_route_benchmark
from coverage_validation_uncertainty_2022 import ValidationEngine, calculate
from prepare_coverage_validation_2022 import prepare


class ValidationUncertaintyTests(unittest.TestCase):
    def source(self):
        routes, attribution = fixtures.CoverageValidationTests().source()
        table, early, later, _ = prepare(routes, attribution, [0, 1, 2, 3])
        return table, early, later

    def test_nonuniform_weights_match_explicit_refit_and_count_ratios(self):
        table, early, later = self.source()
        engine = ValidationEngine(early, later, table.cb_id)
        ew, lw = np.array([.4, 1.1, 2., .5]), np.array([1.5, .2, .8, 1.5])
        actual, _, scores, rates = engine.evaluate(ew, lw)
        weights = early.gameId.map(dict(zip(engine.early.game_ids, ew))).to_numpy()
        refit = leave_cb_out_route_benchmark(early, smoothing=10, row_weights=weights)["rows"]
        refit["weighted_score"] = refit.route_adjusted_separation * weights
        refit["weight"] = weights
        sums = refit.groupby("cb_id")[["weighted_score", "weight"]].sum().reindex(table.cb_id)
        expected_scores = (sums.weighted_score / sums.weight).to_numpy()
        weighted = later.copy()
        weighted["weight"] = weighted.gameId.map(dict(zip(engine.late_games, lw)))
        weighted["PD"] = weighted.weight * weighted.passDefensed
        weighted["completion"] = weighted.weight * weighted.passResult.eq("C")
        total = weighted.groupby("cb_id")[["weight", "PD", "completion"]].sum().reindex(table.cb_id)
        expected_rates = 100 * total[["PD", "completion"]].to_numpy() / total[["weight"]].to_numpy()
        np.testing.assert_allclose(scores, expected_scores, atol=1e-10, rtol=1e-10)
        np.testing.assert_allclose(rates, expected_rates, atol=1e-12, rtol=1e-12)
        expected = [fn(expected_scores, expected_rates[:, j]).statistic
                    for j in range(2) for fn in [pearsonr, spearmanr]]
        np.testing.assert_allclose(actual, expected, atol=1e-12, rtol=1e-12)

    def test_shared_independent_period_weights_reproduce_first_saved_draw(self):
        table, early, later = self.source()
        summary, draws, metadata = calculate(early, later, table, repetitions=20, progress_every=0)
        engine = ValidationEngine(early, later, table.cb_id)
        rng = np.random.default_rng(42)
        ew = rng.dirichlet(np.ones(4), size=20) * 4
        lw = rng.dirichlet(np.ones(4), size=20) * 4
        manual = engine.evaluate(ew[0], lw[0])[0]
        np.testing.assert_allclose(draws.iloc[0, 1:].to_numpy(float), manual, atol=1e-12)
        self.assertTrue(summary.valid_draws.eq(20).all())
        self.assertEqual(metadata["fixed_cb_ids"], [0, 1, 2, 3])
        self.assertTrue(metadata["early_reference_refitted_per_draw"])
        self.assertFalse(metadata["cohort_reselected_in_draws"])
        again = calculate(early, later, table, repetitions=20, progress_every=0)[1]
        pd.testing.assert_frame_equal(draws, again)

    def test_nonpositive_weights_or_overlapping_periods_are_rejected(self):
        table, early, later = self.source()
        engine = ValidationEngine(early, later, table.cb_id)
        with self.assertRaisesRegex(ValueError, "positive finite game weights"):
            engine.evaluate(np.zeros(4), np.ones(4))
        later.loc[later.gameId.eq(200), "gameId"] = 100
        with self.assertRaisesRegex(ValueError, "overlapping period games"):
            ValidationEngine(early, later, table.cb_id)


if __name__ == "__main__":
    unittest.main()
