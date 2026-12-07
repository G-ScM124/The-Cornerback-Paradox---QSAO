"""OLS equivalence and missing-depth checks for the single-control sensitivity."""

from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from coverage_depth_sensitivity_2025 import early_depth_blocks, partial_pearson


class CoverageDepthTests(unittest.TestCase):
    def test_batched_partial_correlation_matches_two_explicit_OLS_projections(self):
        rng = np.random.default_rng(7)
        x, y, z = rng.normal(size=(3, 5, 12))
        results = partial_pearson(x, y, z)
        expected = []
        for i in range(5):
            design = np.column_stack([np.ones(12), z[i]])
            xr = x[i] - design @ np.linalg.lstsq(design, x[i], rcond=None)[0]
            yr = y[i] - design @ np.linalg.lstsq(design, y[i], rcond=None)[0]
            expected.append(np.corrcoef(xr, yr)[0, 1])
        np.testing.assert_allclose(results, expected, rtol=1e-12, atol=1e-12)

    def test_undefined_control_or_residual_does_not_become_zero(self):
        self.assertTrue(np.isnan(partial_pearson([1, 2, 3], [3, 1, 4], [1, 1, 1])))
        self.assertTrue(np.isnan(partial_pearson([1, 1, 1], [3, 1, 4], [1, 2, 3])))

    def test_target_weighted_depth_and_missingness_respect_fixed_selected_ids(self):
        games = pd.DataFrame({"game_id": ["g1", "g2", "g1"], "week": [1, 2, 1],
                              "pfr_player_id": ["A", "A", "B"], "def_targets": [2., 0., 5.],
                              "def_adot": [3., np.nan, np.nan]})
        # Missing depth for a zero-target row or an unselected CB is not imputed as a real depth.
        blocks = early_depth_blocks(games, ["g1", "g2"], ["A"])
        np.testing.assert_allclose(blocks, [[6.], [0.]])
        games.loc[1, "def_targets"] = 1
        with self.assertRaisesRegex(ValueError, "Unknown positive-target early depth"):
            early_depth_blocks(games, ["g1", "g2"], ["A"])


if __name__ == "__main__":
    unittest.main()
