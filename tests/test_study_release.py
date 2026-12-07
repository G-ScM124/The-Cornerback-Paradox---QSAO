"""Checks that the numerical handoff cannot silently alter or merge evidence."""

from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
import zipfile

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from study_release import normalize_results, select_exact, verify_metadata_files, write_archive


def fixture():
    return pd.DataFrame({"cohort": ["a", "b"], "method": ["Pearson", "Pearson"],
        "estimate": [.2, -.1], "credible_lower_95": [-.3, -.4],
        "credible_upper_95": [.5, .3], "valid_draws": [100, 98], "undefined_draws": [0, 2]})


def normalized(frame, branch="one", season=2022, procedure="first protocol"):
    return normalize_results(frame, branch, season, "CB", "results.csv", 100, procedure)


class LedgerTests(unittest.TestCase):
    def test_every_number_and_undefined_draw_is_preserved(self):
        raw = fixture()
        result = normalized(raw)
        np.testing.assert_array_equal(result.estimate, raw.estimate)
        np.testing.assert_array_equal(result.lower_95, raw.credible_lower_95)
        np.testing.assert_array_equal(result.upper_95, raw.credible_upper_95)
        np.testing.assert_array_equal(result.undefined_draws, [0, 2])
        self.assertEqual(json.loads(result.selectors.iloc[1]), {"cohort": "b", "method": "Pearson"})

    def test_same_point_and_selectors_in_different_protocols_remain_separate(self):
        first = normalized(fixture())
        second = normalized(fixture(), branch="two", season=2024, procedure="second protocol")
        combined = pd.concat([first, second], ignore_index=True)
        self.assertEqual(len(combined), 4)
        self.assertTrue(combined.result_id.is_unique)
        self.assertEqual(set(combined.season), {2022, 2024})
        self.assertEqual(len(combined.uncertainty_procedure.unique()), 2)

    def test_bad_draw_accounting_is_rejected(self):
        raw = fixture()
        raw.loc[0, "undefined_draws"] = 1
        with self.assertRaisesRegex(ValueError, "Draw accounting"):
            normalized(raw)

    def test_reversed_or_missing_supported_bounds_are_rejected(self):
        for lower in [.6, np.nan]:
            raw = fixture()
            raw.loc[0, "credible_lower_95"] = lower
            with self.assertRaises(ValueError):
                normalized(raw)

    def test_undefined_statistics_are_retained(self):
        raw = fixture()
        raw.loc[0, ["estimate", "credible_lower_95", "credible_upper_95"]] = np.nan
        raw.loc[0, ["valid_draws", "undefined_draws"]] = [0, 100]
        result = normalized(raw)
        self.assertEqual(len(result), 2)
        self.assertTrue(np.isnan(result.estimate.iloc[0]))
        self.assertEqual(result.undefined_draws.iloc[0], 100)

    def test_duplicate_result_identity_cannot_be_silently_averaged(self):
        raw = pd.concat([fixture(), fixture().iloc[[0]]], ignore_index=True)
        with self.assertRaisesRegex(ValueError, "Repeated result identity"):
            normalized(raw)

    def test_key_selection_rejects_zero_and_multiple_matches(self):
        raw = fixture()
        self.assertEqual(select_exact(raw, cohort="b", method="Pearson"), 1)
        for selectors in [{"cohort": "missing"}, {"method": "Pearson"}]:
            with self.assertRaisesRegex(ValueError, "exactly one"):
                select_exact(raw, **selectors)


class IntegrityTests(unittest.TestCase):
    def test_each_expected_hash_is_checked_even_when_content_hash_is_cached(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root/"source").write_bytes(b"original")
            correct = sha256(b"original").hexdigest()
            for name, expected in [("a.json", correct), ("b.json", "0"*64)]:
                (root/name).write_text(json.dumps({"source_hashes": {"source": expected}}))
            with self.assertRaisesRegex(ValueError, "Changed dependency"):
                verify_metadata_files(root, ["a.json", "b.json"])

    def test_changed_and_missing_inputs_fail(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root/"source").write_bytes(b"original")
            (root/"m.json").write_text(json.dumps({"source_hashes": {"source": sha256(b"original").hexdigest()}}))
            self.assertEqual(len(verify_metadata_files(root, ["m.json"])), 1)
            (root/"source").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                verify_metadata_files(root, ["m.json"])
            (root/"source").unlink()
            with self.assertRaises(FileNotFoundError):
                verify_metadata_files(root, ["m.json"])

    def test_project_external_paths_are_rejected(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root/"m.json").write_text(json.dumps({"source_hashes": {"../outside": "0"*64}}))
            with self.assertRaisesRegex(ValueError, "outside project"):
                verify_metadata_files(root, ["m.json"])

    def test_archive_contains_only_explicit_inputs_and_is_reproducible(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root/"result.csv").write_text("a,b\n1,2\n")
            (root/"unused_review.csv").write_text("do not include")
            write_archive(root/"a.zip", root, ["result.csv"])
            write_archive(root/"b.zip", root, ["result.csv"])
            self.assertEqual((root/"a.zip").read_bytes(), (root/"b.zip").read_bytes())
            with zipfile.ZipFile(root/"a.zip") as archive:
                self.assertEqual(archive.namelist(), ["result.csv"])


if __name__ == "__main__":
    unittest.main()
