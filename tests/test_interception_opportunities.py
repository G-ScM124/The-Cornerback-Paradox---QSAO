"""Eligibility and missing-label checks for the play-level supplement."""

from pathlib import Path
import sys
import unittest

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from prepare_interception_opportunities import build_opportunities


class OpportunityPreparationTests(unittest.TestCase):
    def sources(self):
        base = dict(game_id="2023_01_A_B", play_id=1, bdb_game_id="2023090700", season=2023,
                    season_type="REG", week=1, pass_attempt=1, sack=0, qb_spike=0,
                    pbp_no_play_type=False, complete_pass=0, incomplete_pass=1, interception=0,
                    posteam="A", defteam="B", qtr=1, down=1, ydstogo=10,
                    passer_player_id="QB", passer_player_name="Passer", receiver_player_id="WR",
                    receiver_player_name="Receiver", interception_player_id=None,
                    interception_player_name=None, air_yards=5, charting_join="both",
                    ftn_is_interception_worthy=False, ftn_is_catchable_ball=False,
                    ftn_is_drop=False, ftn_is_throw_away=False, ftn_is_contested_ball=False)
        context = pd.DataFrame([base, {**base, "play_id": 2}])
        tracking = pd.DataFrame(dict(game_id=[2023090700], play_id=[1], credit_scope_eligible=[True]))
        return context, tracking

    def test_unknown_charting_stays_unknown_and_untracked_plays_remain(self):
        context, tracking = self.sources()
        context.loc[1, "charting_join"] = "left_only"
        for col in context.filter(like="ftn_is_"):
            context[col] = context[col].astype("boolean")
            context.loc[1, col] = pd.NA
        rows = build_opportunities(context, tracking)
        self.assertEqual(len(rows), 2)
        self.assertFalse(rows.loc[0, "charted_interception_worthy"])
        self.assertTrue(pd.isna(rows.loc[1, "charted_interception_worthy"]))
        self.assertEqual(rows["tracking_available"].tolist(), [True, False])

    def test_eligibility_excludes_spikes_sacks_no_plays_and_unresolved_outcomes(self):
        context, tracking = self.sources()
        changes = [{"qb_spike": 1}, {"sack": 1}, {"pbp_no_play_type": True},
                   {"incomplete_pass": 0}, {"season_type": "POST"}]
        extra = pd.DataFrame([{**context.iloc[0].to_dict(), "play_id": i + 3, **change}
                              for i, change in enumerate(changes)])
        rows = build_opportunities(pd.concat([context, extra], ignore_index=True), tracking)
        self.assertEqual(rows["play_id"].tolist(), [1, 2])

    def test_conflicting_outcomes_and_duplicate_keys_are_rejected(self):
        context, tracking = self.sources()
        bad = context.copy()
        bad.loc[0, "interception"] = 1
        with self.assertRaisesRegex(ValueError, "Conflicting PBP"):
            build_opportunities(bad, tracking)
        with self.assertRaisesRegex(ValueError, "Duplicate PBP"):
            build_opportunities(pd.concat([context, context]), tracking)

    def test_unmatched_charting_values_are_not_accepted(self):
        context, tracking = self.sources()
        context.loc[1, "charting_join"] = "left_only"
        with self.assertRaisesRegex(ValueError, "without a matching"):
            build_opportunities(context, tracking)


if __name__ == "__main__":
    unittest.main()
