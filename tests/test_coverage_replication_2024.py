"""Scope quarantine must not change frozen eligibility or repair unknown exposure."""

from pathlib import Path
import sys
import unittest

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from prepare_coverage_periods_2025 import prepare_periods
from prepare_coverage_replication_2024 import prepare


class HistoricalReplicationTests(unittest.TestCase):
    def sources(self):
        defense, roster, snaps = [], [], []
        for week in [1, 2, 3, 4, 5, 10, 11, 12, 13, 14]:
            game = f"2024_{week:02d}_X_Y"
            defense.append(dict(season=2024, game_type="REG", game_id=game, week=week,
                                pfr_player_id="A", pfr_player_name="Eligible", team="X",
                                def_targets=4., def_completions_allowed=2., def_ints=0.,
                                def_adot=10., def_yards_allowed=20.))
            roster.append(dict(season=2024, week=week, pfr_id="A", team="X",
                               position="DB", depth_chart_position="CB"))
            snaps.append(dict(season=2024, game_type="REG", game_id=game, week=week,
                              pfr_player_id="A", team="X", defense_snaps=10., defense_pct=.5))
        defense.append({**defense[0], "pfr_player_id": "B", "pfr_player_name": "Out of scope", "def_targets": 1.,
                        "def_completions_allowed": 0.})
        roster.append({**roster[0], "pfr_id": "B"})
        snaps.append({**snaps[0], "pfr_player_id": "B", "defense_snaps": 0., "defense_pct": 0.})
        return pd.DataFrame(defense), pd.DataFrame(roster), pd.DataFrame(snaps)

    def test_out_of_scope_problem_is_retained_and_cohorts_stay_identical(self):
        output = prepare(*self.sources())
        candidates, _, _, problems, games, _, pairs, _, _, _, membership, counts = output
        self.assertEqual(len(candidates), 11)
        self.assertEqual(problems.pfr_player_id.tolist(), ["B"])
        self.assertEqual(games.pfr_player_id.unique().tolist(), ["A"])
        self.assertEqual(games.snap_corrected.sum(), 0)
        self.assertTrue(membership.identical_membership.all())
        self.assertEqual(pairs.targets_early.iloc[0], 20)
        self.assertEqual(pairs.targets_late.iloc[0], 20)
        self.assertEqual(counts["main_CBs"], 1)

    def test_required_comparison_player_problem_stops_instead_of_dropping_player(self):
        defense, roster, snaps = self.sources()
        snaps.loc[snaps.pfr_player_id.eq("A") & snaps.week.eq(1), "defense_snaps"] = 0
        with self.assertRaisesRegex(ValueError, "affects a prespecified comparison cohort"):
            prepare(defense, roster, snaps)

    def test_historical_year_is_explicit_and_not_relabelled(self):
        defense = self.sources()[0]
        with self.assertRaisesRegex(ValueError, "separate 2025"):
            prepare_periods(defense)
        periods = prepare_periods(defense, season=2024)[0]
        self.assertTrue(periods.season.eq(2024).all())


if __name__ == "__main__":
    unittest.main()
