"""Tie handling and shared-game-weight checks for 2025 period correlations."""

from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from coverage_period_uncertainty_2025 import calculate, correlation, rates
from prepare_coverage_periods_2025 import prepare_periods


class CoverageUncertaintyTests(unittest.TestCase):
    def test_correlations_match_reference_and_handle_ties(self):
        x = np.array([[1, 2, 2, 4], [3, 3, 2, 1]], dtype=float)
        y = np.array([[1, 3, 4, 2], [1, 3, 2, 4]], dtype=float)
        for i in range(2):
            self.assertAlmostEqual(correlation(x, y, "Pearson")[i], pearsonr(x[i], y[i]).statistic)
            self.assertAlmostEqual(correlation(x, y, "Spearman")[i], spearmanr(x[i], y[i]).statistic)

    def test_constant_vectors_and_zero_denominators_stay_undefined(self):
        self.assertTrue(np.isnan(correlation([1, 1, 1], [1, 2, 3])))
        self.assertTrue(np.isnan(correlation([1, 2, 3], [0, 0, 0], "Spearman")))
        self.assertTrue(np.isnan(rates(np.array([0., 0., 0.]))).all())

    def source(self):
        rows = []
        for early in [True, False]:
            for g in range(5):
                for i, player in enumerate(["A", "B", "C"]):
                    completions = [3 + g % 2, 5, 7 - g % 2][i] if early else [4, 6 - g % 2, 7][i]
                    rows.append(dict(season=2025, game_id=f"{'e' if early else 'l'}{g}",
                                     week=g + (1 if early else 10), pfr_player_id=player,
                                     pfr_player_name=player, team="T", def_targets=10.,
                                     def_completions_allowed=float(completions),
                                     def_ints=float(i == g % 3), def_adot=10., def_yards_allowed=20.))
        games = pd.DataFrame(rows)
        return games, prepare_periods(games)[1]

    def test_weighted_draw_uses_one_weight_for_all_CBs_in_same_game(self):
        games, pairs = self.source()
        _, draws, _, metadata = calculate(games, pairs, repetitions=25, seed=42)
        rng = np.random.default_rng(42)
        early_weights = rng.dirichlet(np.ones(5), size=25)[0] * 5
        late_weights = rng.dirichlet(np.ones(5), size=25)[0] * 5
        manual = []
        for is_early, weights in [(True, early_weights), (False, late_weights)]:
            rows = games.loc[games.week.le(9).eq(is_early)].copy()
            weights_by_game = dict(zip(sorted(rows.game_id.unique()), weights))
            w = rows.game_id.map(weights_by_game)
            rows["wt"] = rows.def_targets * w
            rows["wc"] = rows.def_completions_allowed * w
            rows["wi"] = rows.def_ints * w
            totals = rows.groupby("pfr_player_id")[["wt", "wc", "wi"]].sum()
            manual.append((100 * totals.wc / totals.wt, 100 * totals.wi / totals.wt))
        expected = manual[0][0].corr(manual[1][1])
        chosen = draws.loc[draws["draw"].eq(0) & draws.method.eq("Pearson")
                           & draws.comparison.eq("Early completion percentage vs later INT density")]
        self.assertAlmostEqual(chosen.correlation.iloc[0], expected)
        self.assertEqual(metadata["main_CBs"], 3)
        again = calculate(games, pairs, repetitions=25, seed=42)[1]
        pd.testing.assert_frame_equal(draws, again)


if __name__ == "__main__":
    unittest.main()
