"""Coverage validation must separate reference fitting from later outcomes."""

from pathlib import Path
import sys
import unittest

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from prepare_coverage_validation_2022 import prepare


class CoverageValidationTests(unittest.TestCase):
    def source(self):
        routes = []
        for early in [True, False]:
            for player in range(4):
                for play in range(12):
                    result = "C" if play % 2 else "I"
                    routes.append(dict(gameId=(100 if early else 200) + play // 3,
                        playId=play, cb_id=player, cb_name=f"CB {player}", season=2022,
                        week=(1 if early else 5) + play // 3, assigned_receiver_id=10 + play % 2,
                        assigned_receiver_route="HITCH", pff_manZone="Man", passResult=result,
                        assigned_receiver_depth_at_release=5., release_separation_yards=1. + player + play / 10,
                        candidate_usable=True, playNullifiedByPenalty="N", assignment_targeted=True,
                        primary_matchup_targeted=True, passDefensed=int(result == "I" and play % 3 == 0),
                        hadInterception=0))
        routes = pd.DataFrame(routes)
        attribution = routes.copy()
        # A valid later target without geometry must remain in the outcome denominator.
        extra = {**attribution.iloc[-1].to_dict(), "playId": 999, "cb_id": 0,
                 "passResult": "I", "passDefensed": 1}
        attribution = pd.concat([attribution, pd.DataFrame([extra])], ignore_index=True)
        return routes, attribution

    def test_counts_include_valid_outcomes_without_geometry_and_inputs_stay_unchanged(self):
        routes, attribution = self.source()
        original = routes.copy(deep=True)
        table, _, outcomes, audit = prepare(routes, attribution, [0, 1, 2, 3])
        cb = table.set_index("cb_id").loc[0]
        self.assertEqual(cb.late_non_int_primary_targets, 13)
        self.assertEqual(cb.late_completions_allowed, 6)
        self.assertEqual(cb.late_passes_defended, 3)
        self.assertAlmostEqual(cb.late_completion_pct, 100 * 6 / 13)
        self.assertEqual(len(outcomes), 49)
        self.assertEqual(audit["fixed_CBs"], 4)
        self.assertFalse(audit["new_validation_correlations_computed"])
        pd.testing.assert_frame_equal(routes, original)

    def test_changing_later_outcomes_cannot_change_the_early_score(self):
        routes, attribution = self.source()
        first = prepare(routes, attribution, [0, 1, 2, 3])[0]
        attribution.loc[attribution.week.ge(5), "passDefensed"] = 0
        attribution.loc[attribution.week.ge(5), "passResult"] = "I"
        second = prepare(routes, attribution, [0, 1, 2, 3])[0]
        pd.testing.assert_series_equal(first.early_adjusted_separation, second.early_adjusted_separation)
        self.assertTrue(second.late_completion_pct.eq(0).all())

    def test_unknown_credit_and_completed_pass_PD_stop_preparation(self):
        for invalid in [None, 1]:
            routes, attribution = self.source()
            index = attribution.index[attribution.week.ge(5) & attribution.passResult.eq("C")][0]
            attribution.loc[index, "passDefensed"] = invalid
            with self.assertRaisesRegex(ValueError, "credit|inconsistency"):
                prepare(routes, attribution, [0, 1, 2, 3])


if __name__ == "__main__":
    unittest.main()
