"""Preserve per-CB credit and unknown charting when a play has shared assignments."""

from pathlib import Path
import sys
import unittest

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from prepare_cb_opportunity_context import join_context


class CBOpportunityBridgeTests(unittest.TestCase):
    def sources(self):
        records = pd.DataFrame({"gameId": [2022090100] * 2, "playId": [10] * 2,
                                "cb_id": [101, 102], "target_id": [900] * 2,
                                "pff_primaryDefensiveCoverageMatchupNflId": [900] * 2,
                                "pff_secondaryDefensiveCoverageMatchupNflId": [None] * 2,
                                "hadInterception": [1, 0], "passResult": ["IN"] * 2,
                                "passer_gsis_id": ["QB"] * 2})
        context = pd.DataFrame({"bdb_game_id": ["2022090100"], "play_id": [10],
                                "complete_pass": [0], "incomplete_pass": [0], "interception": [1],
                                "ftn_is_interception_worthy": [True], "charting_join": ["both"],
                                "passer_player_id": ["QB"], "receiver_player_id": ["WR"],
                                "interception_player_id": ["CB1"]})
        bridge = pd.DataFrame({"nfl_id": [101, 102, 900], "gsis_id": ["CB1", "CB2", "WR"]})
        return records, context, bridge

    def test_one_play_can_flag_two_records_without_crediting_both_CBs(self):
        result = join_context(*self.sources())
        self.assertEqual(len(result), 2)
        self.assertEqual(result["charted_interception_worthy"].tolist(), [True, True])
        self.assertEqual(result["actual_CB_interception"].tolist(), [True, False])
        self.assertTrue(result["CB_credit_agrees"].all())

    def test_unknown_charting_and_unknown_interceptor_stay_unknown(self):
        records, context, bridge = self.sources()
        context["ftn_is_interception_worthy"] = pd.array([pd.NA], dtype="boolean")
        context["interception_player_id"] = None
        result = join_context(records, context, bridge)
        self.assertTrue(result["charted_interception_worthy"].isna().all())
        self.assertTrue(result["CB_credit_agrees"].isna().all())
        self.assertEqual(result["actual_CB_interception"].tolist(), [True, False])

    def test_unassigned_participation_is_not_an_assigned_target(self):
        records, context, bridge = self.sources()
        records.loc[0, "pff_primaryDefensiveCoverageMatchupNflId"] = 901
        with self.assertRaisesRegex(ValueError, "not a confirmed"):
            join_context(records, context, bridge)


if __name__ == "__main__":
    unittest.main()
