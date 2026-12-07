"""Blinding, sampling weights, evidence eligibility and unresolved responsibility."""

from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from prepare_assignment_blind_review import (case_id, draw_strata, sample_cases, neutral_cases,
    reviewer_template, PUBLIC_CASE_COLUMNS, REVIEW_COLUMNS)
from score_assignment_blind_review import validate_reviews, consensus_reviews, conditional_metrics, player_id, workflow_status
import score_assignment_blind_review as scoring
import run_assignment_review as workflow


class SamplingTests(unittest.TestCase):
    def frame(self):
        return pd.DataFrame({"gameId": [1]*10+[2]*2, "playId": list(range(12)), "cb_id": [7]*12,
                             "stratum": ["common"]*10+["rare"]*2})

    def test_stratum_weights_recover_population_sizes(self):
        sample, strata = draw_strata(self.frame(), ["stratum"], per_stratum=3)
        self.assertEqual(len(sample), 5)
        self.assertAlmostEqual(sample.design_weight.sum(), 12)
        self.assertAlmostEqual(sample.loc[sample.stratum.eq("common"), "design_weight"].sum(), 10)
        self.assertAlmostEqual(sample.loc[sample.stratum.eq("rare"), "design_weight"].sum(), 2)
        self.assertTrue((sample.inclusion_probability <= 1).all())

    def test_sampling_is_reproducible_under_input_reordering(self):
        a, _ = draw_strata(self.frame(), ["stratum"], per_stratum=3)
        b, _ = draw_strata(self.frame().sample(frac=1, random_state=8), ["stratum"], per_stratum=3)
        pd.testing.assert_frame_equal(a, b)

    def test_duplicate_cases_cannot_enter_sampling_frame(self):
        frame = self.frame()
        with self.assertRaises(ValueError):
            draw_strata(pd.concat([frame, frame.iloc[[0]]]), ["stratum"])

    def test_nonvalidation_sampling_input_is_rejected_before_label_use(self):
        predictions = pd.DataFrame({"week": [7], "phase": ["reserved_final"]})
        with self.assertRaisesRegex(ValueError, "Only validation"):
            sample_cases(predictions, pd.DataFrame())

    def test_opaque_IDs_depend_only_on_case_identity(self):
        self.assertEqual(case_id(10, 20, 30), case_id(10., 20., 30.))
        self.assertNotEqual(case_id(10, 20, 30), case_id(10, 20, 31))
        self.assertTrue(case_id(10, 20, 30).startswith("case_"))

    def test_private_labels_do_not_pass_into_neutral_context(self):
        key = pd.DataFrame({"case_id": ["c"], "gameId": [1], "playId": [2], "cb_id": [7], "week": [5],
                            "assigned_receiver_id": [10], "proposed_receiver_id": [11], "primary_agrees": [False],
                            "top_probability": [.99], "design_weight": [20.]})
        plays = pd.DataFrame({"gameId": [1], "playId": [2], "quarter": [1], "gameClock": ["10:00"],
                              "possessionTeam": ["OFF"], "defensiveTeam": ["DEF"]})
        result = neutral_cases(key, plays, pd.Series({7: "Defender"}))
        self.assertFalse(set(result) & {"assigned_receiver_id", "proposed_receiver_id", "primary_agrees", "top_probability", "design_weight"})
        self.assertTrue(set(result) <= set(PUBLIC_CASE_COLUMNS))


class ReviewTests(unittest.TestCase):
    def cases(self):
        return pd.DataFrame({"case_id": ["c1", "c2"]})

    def roster(self):
        return pd.DataFrame({"case_id": ["c1", "c1", "c2", "c2"], "nflId": [10, 11, 10, 11]})

    def completed(self, reviewer="A", primary=10):
        result = reviewer_template(self.cases(), reviewer)
        result.loc[0, "decision"] = "single_receiver"
        result.loc[0, "primary_receiver_id"] = str(primary)
        result.loc[0, "evidence_kind"] = "film"
        result.loc[0, "evidence_reference"] = "independent-test-fixture"
        result.loc[0, "prior_label_exposure"] = "no"
        result.loc[0, "notes"] = "Synthetic unit fixture only; never exported to real reviewer files."
        return result

    def test_unfilled_template_is_not_film_evidence(self):
        template = reviewer_template(self.cases(), "A")
        self.assertEqual(list(template.columns), REVIEW_COLUMNS)
        parsed = validate_reviews(template, self.cases(), self.roster())
        self.assertFalse(parsed.independent_film_eligible.any())
        result = consensus_reviews(parsed, self.cases())
        self.assertTrue(result.status.eq("awaiting_independent_film_reviews").all())

    def test_tracking_only_and_previously_exposed_reviews_are_excluded(self):
        for field, value in [("evidence_kind", "tracking_only"), ("prior_label_exposure", "yes"), ("prior_label_exposure", "unknown")]:
            frame = self.completed()
            frame.loc[0, field] = value
            parsed = validate_reviews(frame, self.cases(), self.roster())
            self.assertFalse(parsed.independent_film_eligible.any())

    def test_unknown_case_and_off_roster_player_are_rejected(self):
        frame = self.completed()
        frame.loc[0, "case_id"] = "not-in-packet"
        with self.assertRaises(ValueError):
            validate_reviews(frame, self.cases(), self.roster())
        frame = self.completed(primary=99)
        with self.assertRaises(ValueError):
            validate_reviews(frame, self.cases(), self.roster())

    def test_duplicate_reviewer_case_judgments_are_rejected(self):
        frame = self.completed()
        with self.assertRaises(ValueError):
            validate_reviews(pd.concat([frame, frame.iloc[[0]]]), self.cases(), self.roster())

    def test_completed_judgments_require_evidence_and_rationale(self):
        for field in ["evidence_reference", "notes"]:
            frame = self.completed()
            frame.loc[0, field] = ""
            with self.assertRaises(ValueError):
                validate_reviews(frame, self.cases(), self.roster())

    def test_two_matching_independent_reviews_are_required_for_consensus(self):
        a = validate_reviews(self.completed("A"), self.cases(), self.roster())
        one = consensus_reviews(a, self.cases())
        self.assertEqual(one.status.iloc[0], "awaiting_second_independent_review")
        two = validate_reviews(pd.concat([self.completed("A"), self.completed("B")]), self.cases(), self.roster())
        result = consensus_reviews(two, self.cases())
        self.assertEqual(result.status.iloc[0], "consensus")
        self.assertEqual(result.primary_id.iloc[0], 10)

    def test_disagreement_is_not_resolved_by_model_or_automatic_majority(self):
        reviews = validate_reviews(pd.concat([self.completed("A"), self.completed("B", 11), self.completed("C")]), self.cases(), self.roster())
        result = consensus_reviews(reviews, self.cases())
        self.assertEqual(result.status.iloc[0], "needs_adjudication")
        self.assertTrue(pd.isna(result.primary_id.iloc[0]))

    def test_explicit_adjudicator_must_be_independent_of_initial_reviewers(self):
        reviews = validate_reviews(pd.concat([self.completed("A"), self.completed("B", 11)]), self.cases(), self.roster())
        bad = validate_reviews(self.completed("A").iloc[[0]], self.cases(), self.roster())
        with self.assertRaises(ValueError):
            consensus_reviews(reviews, self.cases(), bad)
        good = validate_reviews(self.completed("C", 11).iloc[[0]], self.cases(), self.roster())
        result = consensus_reviews(reviews, self.cases(), good)
        self.assertEqual(result.status.iloc[0], "adjudicated")
        self.assertEqual(result.primary_id.iloc[0], 11)

    def test_shared_and_zone_judgments_do_not_invent_primary_receiver(self):
        for decision in ["shared", "zone_no_single_receiver", "unclear"]:
            frame = self.completed()
            frame.loc[0, "decision"] = decision
            frame.loc[0, "primary_receiver_id"] = ""
            if decision == "shared":
                frame.loc[0, "shared_receiver_ids"] = "[10,11]"
            parsed = validate_reviews(frame, self.cases(), self.roster())
            self.assertTrue(pd.isna(parsed.primary_id.iloc[0]))
            self.assertEqual(parsed.receiver_ids.iloc[0], [10, 11] if decision == "shared" else [])

    def test_missing_performance_evidence_remains_undefined(self):
        table = pd.DataFrame({"population_domain": ["labelled_validation"],
            **{name: [np.nan] for name in ["source_primary_agrees", "model_primary_agrees", "source_set_compatible", "model_set_compatible", "source_distance_error", "model_distance_error"]}})
        result = conditional_metrics(table, np.array([5.]))
        self.assertTrue(result.estimate.isna().all())
        self.assertTrue(result.gradable_cases.eq(0).all())

    def test_paired_model_difference_uses_same_resolved_cases_and_weights(self):
        table = pd.DataFrame({"population_domain": ["labelled_validation"]*3,
            "source_primary_agrees": [1., 0, np.nan], "model_primary_agrees": [0., 1, 1],
            "source_set_compatible": [1., 0, np.nan], "model_set_compatible": [0., 1, 1],
            "source_distance_error": [1., -2, np.nan], "model_distance_error": [0., 0, np.nan]})
        result = conditional_metrics(table, np.array([1., 3, 100]))
        paired = result.loc[result.metric.eq("model_minus_source_primary_agreement")].iloc[0]
        self.assertEqual(paired.gradable_cases, 2)
        self.assertAlmostEqual(paired.estimate, .5)

    def test_invalid_or_fractional_player_IDs_are_rejected(self):
        for value in ["true", "0", "-1", "10.5", "nan", "inf"]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                player_id(value)
        self.assertEqual(player_id("10.0"), 10)

    def test_finished_round_and_unresolved_round_have_distinct_statuses(self):
        reviews = pd.DataFrame({"independent_film_eligible": [True, True]})
        completed = pd.DataFrame({"status": ["consensus", "adjudicated"]})
        self.assertEqual(workflow_status(reviews, completed), "film_review_round_complete")
        completed.loc[1, "status"] = "consensus_unresolved"
        self.assertEqual(workflow_status(reviews, completed), "film_review_round_complete_with_unresolved_cases")

    def test_complete_import_and_conditional_resampling_use_temporary_fixtures_only(self):
        # Exercise the real import/output path without ever writing synthetic
        # judgments into the production completed_reviews directory.
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            stage, public = root/"private", root/"public"
            (stage/"completed_reviews").mkdir(parents=True)
            public.mkdir()
            (stage/"manifest.json").write_text("{}")
            cases = self.cases().assign(end_frame=5)
            cases.to_csv(public/"cases.csv", index=False)
            self.roster().to_csv(public/"offensive_players.csv", index=False)
            key = pd.DataFrame({"case_id": ["c1", "c2"], "gameId": [1, 2], "playId": [1, 1], "cb_id": [7, 7],
                "population_domain": ["labelled_validation"]*2, "stratum": ["h1", "h2"], "design_weight": [1., 3],
                "assigned_receiver_id": [10, 10], "proposed_receiver_id": [11, 11],
                "recorded_distance_at_input_end": [4., 4], "proposed_distance_at_input_end": [2., 2]})
            key.to_parquet(stage/"analyst_key.parquet", index=False)
            pd.DataFrame({"gameId": [1]*3, "playId": [1]*3, "frameId": [5]*3, "nflId": [7, 10, 11],
                          "x": [0., 4, 2], "y": [0., 0, 0]}).to_parquet(public/"prethrow_positions.parquet", index=False)
            for reviewer in ["A", "B"]:
                self.completed(reviewer).to_csv(stage/f"completed_reviews/{reviewer}.csv", index=False)
            with patch.object(scoring, "STAGE", stage), patch.object(scoring, "PUBLIC", public), patch.object(scoring, "verify_packet", return_value={}):
                status = scoring.run(repetitions=4)
            self.assertEqual(status["eligible_independent_film_rows"], 2)
            self.assertFalse(status["independent_CB_replication_ready"])
            metrics = pd.read_csv(stage/"analysis/conditional_review_metrics.csv").set_index("metric")
            self.assertEqual(metrics.loc["source_primary_agrees", "estimate"], 1)
            self.assertEqual(metrics.loc["model_primary_agrees", "estimate"], 0)
            self.assertEqual(metrics.loc["model_minus_source_primary_agreement", "estimate"], -1)
            self.assertEqual(metrics.loc["source_primary_agrees", "valid_draws"], 4)

    def test_reviewer_archive_whitelist_excludes_hidden_key_and_raw_coordinates(self):
        with tempfile.TemporaryDirectory() as temporary:
            public = Path(temporary)/"public"
            (public/"plots").mkdir(parents=True)
            pd.DataFrame({"case_id": ["c1"]}).to_csv(public/"cases.csv", index=False)
            for name in ["index.html", "offensive_players.csv", "reviewer_A.csv", "reviewer_B.csv"]:
                (public/name).write_text("unit fixture")
            (public/"plots/c1.png").write_bytes(b"unit fixture")
            (public/"analyst_key.csv").write_text("must not enter archive")
            (public/"prethrow_positions.parquet").write_bytes(b"must not enter archive")
            with patch.object(workflow, "PUBLIC", public):
                archive = workflow.package_for_reviewers()
            with zipfile.ZipFile(archive) as zipped:
                names = set(zipped.namelist())
            self.assertNotIn("analyst_key.csv", names)
            self.assertNotIn("prethrow_positions.parquet", names)
            self.assertIn("plots/c1.png", names)


if __name__ == "__main__":
    unittest.main()
