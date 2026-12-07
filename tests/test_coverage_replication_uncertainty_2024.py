"""Historical replication must preserve season scope and paired game draws."""

from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from coverage_replication_uncertainty_2024 import calculate
from prepare_coverage_periods_2025 import prepare_periods


class ReplicationUncertaintyTests(unittest.TestCase):
    def source(self):
        records = []
        for early in [True, False]:
            for game in range(5):
                for i, player in enumerate(["A", "B", "C", "D"]):
                    records.append(dict(season=2024, game_id=f"{'e' if early else 'l'}{game}",
                        week=game + (1 if early else 10), pfr_player_id=player,
                        pfr_player_name=player, team="T", def_targets=10.,
                        def_completions_allowed=float((3 + i + game % 2) if early else (7 - i + game % 2)),
                        def_ints=float(i == game % 4), def_adot=float(5 + i * i + game),
                        def_yards_allowed=20.))
        games = pd.DataFrame(records)
        return games, prepare_periods(games, season=2024)[1]

    def test_replication_preserves_inputs_and_matches_paired_raw_draws(self):
        games, pairs = self.source()
        originals = games.copy(deep=True), pairs.copy(deep=True)
        summary, draws, _, depth, depth_draws, influence, support, metadata = calculate(
            games, pairs, repetitions=20, seed=42)
        chosen = draws.loc[draws.method.eq("Pearson") & draws.comparison.eq(
            "Early completion percentage vs later INT density")].sort_values("draw")
        np.testing.assert_allclose(chosen.correlation, depth_draws.unadjusted, rtol=1e-12, atol=1e-12)
        self.assertEqual(metadata["season"], 2024)
        self.assertEqual(metadata["main_CBs"], 4)
        self.assertEqual(len(influence), 4)
        self.assertEqual(set(support.pfr_player_id), set(pairs.pfr_player_id))
        self.assertTrue(summary.valid_draws.eq(20).all())
        self.assertTrue(depth.valid_draws.eq(20).all())
        pd.testing.assert_frame_equal(games, originals[0])
        pd.testing.assert_frame_equal(pairs, originals[1])

    def test_other_or_mixed_season_inputs_stop_instead_of_being_relabelled(self):
        games, pairs = self.source()
        for target in [games, pairs]:
            changed = target.copy()
            changed.loc[0, "season"] = 2025
            with self.assertRaisesRegex(ValueError, "separate 2024"):
                calculate(changed if target is games else games,
                          changed if target is pairs else pairs, repetitions=20)


if __name__ == "__main__":
    unittest.main()
