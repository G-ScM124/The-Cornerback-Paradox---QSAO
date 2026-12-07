"""Public validation rejects changed evidence without requiring source data."""

from base64 import b64encode
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from check_public_results import check
from prepare_github_handoff import public_files, public_bytes


def fixture(root):
    out = root/"data/processed/numerical_study"
    out.mkdir(parents=True)
    (root/"scripts").mkdir()
    (root/"scripts/model.py").write_text("value = 1\n")
    png = root/"reports/figures/numerical_study/example.png"
    png.parent.mkdir(parents=True)
    png.write_bytes(b"synthetic chart payload for byte verification")
    for name in ["all_results.csv", "key_results.csv"]:
        (out/name).write_text("result_id,estimate\nexample,0.25\n")
    notebook = {"cells": [{"cell_type": "code", "source": ["value = 1\n"],
        "outputs": [{"output_type": "display_data", "data": {"image/png": b64encode(png.read_bytes()).decode()}}]}]}
    path = root/"notebooks/15_complete_numerical_study.ipynb"
    path.parent.mkdir()
    path.write_text(json.dumps(notebook))
    paths = [out/"all_results.csv", out/"key_results.csv", png]
    manifest = {"source_hashes": {"scripts/model.py": sha256((root/"scripts/model.py").read_bytes()).hexdigest()},
        "output_hashes": {str(p.relative_to(root)): sha256(p.read_bytes()).hexdigest() for p in paths},
        "status": {"result_rows": 1, "overview_figures": 1},
        "figure_overview": [{"png": str(png.relative_to(root))}]}
    (out/"manifest.json").write_text(json.dumps(manifest))
    return out


def update_hash(root, out, relative):
    path = out/"manifest.json"
    manifest = json.loads(path.read_text())
    manifest["output_hashes"][relative] = sha256((root/relative).read_bytes()).hexdigest()
    path.write_text(json.dumps(manifest))


class PublicCheckoutTests(unittest.TestCase):
    def test_artifact_check_requires_no_raw_source_data(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            fixture(root)
            result = check(root)
            self.assertFalse((root/"data/raw").exists())
            self.assertFalse(result["raw_source_data_checked"])
            self.assertEqual(result["chart_previews"], 1)

    def test_modified_export_and_modified_code_are_rejected(self):
        for relative in ["data/processed/numerical_study/all_results.csv", "scripts/model.py"]:
            with self.subTest(relative=relative), TemporaryDirectory() as folder:
                root = Path(folder)
                fixture(root)
                (root/relative).write_text("changed")
                with self.assertRaisesRegex(ValueError, "changed"):
                    check(root)

    def test_rehashed_key_table_still_must_match_full_ledger(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            out = fixture(root)
            relative = "data/processed/numerical_study/key_results.csv"
            (root/relative).write_text("result_id,estimate\nexample,0.9\n")
            update_hash(root, out, relative)
            with self.assertRaisesRegex(ValueError, "differs"):
                check(root)

    def test_wrong_cached_chart_is_rejected(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            fixture(root)
            path = root/"notebooks/15_complete_numerical_study.ipynb"
            notebook = json.loads(path.read_text())
            notebook["cells"][0]["outputs"][0]["data"]["image/png"] = b64encode(b"wrong figure").decode()
            path.write_text(json.dumps(notebook))
            with self.assertRaisesRegex(ValueError, "charts"):
                check(root)

    def test_unsafe_manifest_path_is_rejected(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            out = fixture(root)
            path = out/"manifest.json"
            manifest = json.loads(path.read_text())
            manifest["output_hashes"]["../outside"] = "0"*64
            path.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "outside project"):
                check(root)

    def test_handoff_allowlist_excludes_source_datasets_and_archives(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for relative in ["data/raw/secret.csv", "data/staging/records.parquet", ".env",
                             "notebooks/archive/old.ipynb", "notebooks/13_assignment_blind_review.ipynb"]:
                p = root/relative
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("not public")
            selected = public_files(root)
            self.assertNotIn(".env", selected)
            self.assertFalse(any(p.startswith(("data/raw/", "data/staging/", "notebooks/archive/")) for p in selected))
            self.assertNotIn("notebooks/13_assignment_blind_review.ipynb", selected)

    def test_historical_outputs_are_cleared_only_in_the_public_copy(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            path = root/"historical.ipynb"
            original = json.dumps({"cells": [{"cell_type": "code", "source": ["print(1)"],
                "outputs": [{"output_type": "stream", "text": "1"}], "execution_count": 1}]})
            path.write_text(original)
            copy = json.loads(public_bytes(root, "historical.ipynb"))
            self.assertEqual(copy["cells"][0]["outputs"], [])
            self.assertIsNone(copy["cells"][0]["execution_count"])
            self.assertEqual(path.read_text(), original)


if __name__ == "__main__":
    unittest.main()
