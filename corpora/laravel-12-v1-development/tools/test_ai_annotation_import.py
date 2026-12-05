
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
import csv
import hashlib
import io
import json
import shutil
import tempfile
import unittest

import validate_annotations as validator
import import_ai_audited_annotations as importer


class AIAnnotationImportTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.workspace = Path(self.temp.name)

        self.audit = self.workspace / "ai-annotation-audit"
        self.output = self.workspace / "imported-ai-audit"

        shutil.copytree(
            importer.AUDIT,
            self.audit
        )

        self.original_corpus = self.snapshot_corpus()

        self.actual_output = importer.OUTPUT

        self.actual_output_before = (
            self.snapshot_directory(self.actual_output)
        )

        self.original_audit = importer.AUDIT

        self.original_audit_before = (
            self.snapshot_directory(self.original_audit)
        )

        patches = [
            patch.object(importer, "AUDIT", self.audit),
            patch.object(importer, "OUTPUT", self.output)
        ]

        for item in patches:

            item.start()
            self.addCleanup(item.stop)


    def tearDown(self):

        self.assertEqual(
            self.snapshot_corpus(),
            self.original_corpus,
            "Original corpus was modified."
        )

        self.assertEqual(
            self.snapshot_directory(self.actual_output),
            self.actual_output_before,
            "Actual imported audit was modified."
        )

        self.assertEqual(
            self.snapshot_directory(self.original_audit),
            self.original_audit_before,
            "Original AI audit was modified."
        )


    def file_hash(self, path):

        return hashlib.sha256(
            path.read_bytes()
        ).hexdigest()


    def snapshot_directory(self, directory):

        if not directory.exists():
            return {}

        return {
            str(path.relative_to(directory)):
                self.file_hash(path)
            for path in directory.rglob("*")
            if path.is_file()
        }


    def snapshot_corpus(self):

        corpus_path = validator.ROOT / "corpus.json"

        corpus = validator.load_json(corpus_path)

        paths = {
            corpus_path,
            validator.ROOT / "protocol.md"
        }

        for case in corpus["cases"]:

            paths.add(
                validator.ROOT / case["controller"]
            )

            paths.add(
                validator.ROOT / case["spec"]
            )

        return {
            str(path): self.file_hash(path)
            for path in paths
        }


    def read_csv(self, filename):

        path = self.audit / filename

        with path.open(
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            return reader.fieldnames, list(reader)


    def write_csv(
        self,
        filename,
        fields,
        rows
    ):

        path = self.audit / filename

        with path.open(
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=fields
            )

            writer.writeheader()
            writer.writerows(rows)


    def refresh_simulation_checksums(self):

        # Test-only operation on temporary copies.
        # Never use this to approve real modified audit files.

        manifest_path = (
            self.audit / "audit-manifest.json"
        )

        manifest = validator.load_json(
            manifest_path
        )

        for filename in manifest["output_sha256"]:

            manifest["output_sha256"][filename] = (
                self.file_hash(
                    self.audit / filename
                )
            )

        manifest_path.write_text(
            json.dumps(
                manifest,
                indent=2,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        return self.file_hash(manifest_path)


    def run_import(self):

        buffer = io.StringIO()

        with redirect_stdout(buffer):

            importer.import_ai_audit()

        return buffer.getvalue()


    def run_simulated_modified_import(self):

        simulated_hash = (
            self.refresh_simulation_checksums()
        )

        with patch.object(
            importer,
            "AUDIT_MANIFEST_SHA256",
            simulated_hash
        ):

            return self.run_import()


    def test_01_valid_audit_import(self):

        result = self.run_import()

        self.assertIn(
            "AI audited annotation import: PASS",
            result
        )

        self.assertIn(
            "Human-reviewed pairs: 0",
            result
        )

        expected_files = {
            "ai-audited-labels.json",
            "import-manifest.json",
            "unresolved-labels.json",
            "SHA256SUMS.json"
        }

        actual_files = {
            path.name
            for path in self.output.iterdir()
            if path.is_file()
        }

        self.assertEqual(
            actual_files,
            expected_files
        )

        manifest = validator.load_json(
            self.output / "import-manifest.json"
        )

        self.assertEqual(
            manifest["pair_count"],
            990
        )

        self.assertEqual(
            manifest["changed_labels"],
            3
        )

        self.assertEqual(
            manifest["retained_labels"],
            987
        )

        self.assertEqual(
            manifest["binary_label_pairs"],
            839
        )

        self.assertEqual(
            manifest["unresolved_pairs"],
            98
        )

        self.assertEqual(
            manifest["human_reviewed_pairs"],
            0
        )

        self.assertEqual(
            manifest["label_counts"],
            {
                "COMPLIANT": 777,
                "VIOLATED": 62,
                "NOT_APPLICABLE": 53,
                "UNDETERMINED": 98
            }
        )

        for field in (
            "human_review_attested",
            "independent_blind_annotation",
            "ground_truth_finalized",
            "frozen",
            "held_out"
        ):

            self.assertFalse(manifest[field])

        self.assertEqual(
            manifest["methodology_approval"],
            "PENDING"
        )

        checksums = validator.load_json(
            self.output / "SHA256SUMS.json"
        )

        self.assertEqual(
            len(checksums),
            3
        )

        for filename, expected in checksums.items():

            self.assertEqual(
                self.file_hash(
                    self.output / filename
                ),
                expected
            )

        labels = validator.load_json(
            self.output / "ai-audited-labels.json"
        )

        self.assertEqual(
            len(labels["labels"]),
            990
        )

        for row in labels["labels"]:

            self.assertFalse(
                row["human_review_attested"]
            )

            self.assertIsNone(
                row["reviewer_name"]
            )

            self.assertIsNone(
                row["reviewed_at"]
            )


    def test_02_missing_manifest_is_rejected(self):

        path = self.audit / "audit-manifest.json"

        path.unlink()

        with self.assertRaises(FileNotFoundError):

            self.run_import()

        self.assertFalse(
            self.output.exists()
        )


    def test_03_modified_manifest_is_rejected(self):

        path = self.audit / "audit-manifest.json"

        with path.open("ab") as file:

            file.write(b"\n")

        with self.assertRaisesRegex(
            ValueError,
            "Audit manifest checksum mismatch"
        ):

            self.run_import()

        self.assertFalse(
            self.output.exists()
        )


    def test_04_modified_label_file_is_rejected(self):

        path = self.audit / "labels-ai-audited.csv"

        with path.open("ab") as file:

            file.write(b"\n")

        with self.assertRaisesRegex(
            ValueError,
            "Audit file changed"
        ):

            self.run_import()

        self.assertFalse(
            self.output.exists()
        )


    def test_05_invalid_label_is_rejected(self):

        filename = "labels-ai-audited.csv"

        fields, rows = self.read_csv(filename)

        rows[0]["label"] = "INVALID_LABEL"

        self.write_csv(
            filename,
            fields,
            rows
        )

        with self.assertRaisesRegex(
            ValueError,
            "Invalid label"
        ):

            self.run_simulated_modified_import()

        self.assertFalse(
            self.output.exists()
        )


    def test_06_duplicate_label_is_rejected(self):

        filename = "labels-ai-audited.csv"

        fields, rows = self.read_csv(filename)

        rows.append(rows[0].copy())

        self.write_csv(
            filename,
            fields,
            rows
        )

        with self.assertRaisesRegex(
            ValueError,
            "Duplicate label"
        ):

            self.run_simulated_modified_import()

        self.assertFalse(
            self.output.exists()
        )


    def test_07_human_attribution_is_rejected(self):

        filename = "labels-ai-audited.csv"

        fields, rows = self.read_csv(filename)

        rows[0]["reviewer_name"] = (
            "SIMULATION_ONLY"
        )

        rows[0]["reviewed_at"] = (
            "2000-01-01"
        )

        self.write_csv(
            filename,
            fields,
            rows
        )

        with self.assertRaisesRegex(
            ValueError,
            "Unexpected human attribution"
        ):

            self.run_simulated_modified_import()

        self.assertFalse(
            self.output.exists()
        )


    def test_08_invalid_change_history_is_rejected(self):

        filename = "label-changes.csv"

        fields, rows = self.read_csv(filename)

        self.assertGreater(
            len(rows),
            0
        )

        rows.pop()

        self.write_csv(
            filename,
            fields,
            rows
        )

        with self.assertRaisesRegex(
            ValueError,
            "Recorded audit changes mismatch"
        ):

            self.run_simulated_modified_import()

        self.assertFalse(
            self.output.exists()
        )


    def test_09_missing_evidence_is_rejected(self):

        filename = "audit-evidence.csv"

        fields, rows = self.read_csv(filename)

        rows.pop()

        self.write_csv(
            filename,
            fields,
            rows
        )

        with self.assertRaisesRegex(
            ValueError,
            "Audit evidence is incomplete"
        ):

            self.run_simulated_modified_import()

        self.assertFalse(
            self.output.exists()
        )


    def test_10_repeated_import_is_rejected(self):

        self.run_import()

        original = self.snapshot_directory(
            self.output
        )

        with self.assertRaisesRegex(
            ValueError,
            "Imported AI audit already exists"
        ):

            self.run_import()

        self.assertEqual(
            self.snapshot_directory(self.output),
            original
        )


if __name__ == "__main__":

    print("=" * 60)
    print("T3 AI ANNOTATION IMPORT TESTS")
    print("MODE: ISOLATED SIMULATION")
    print("NO HUMAN ATTESTATION")
    print("=" * 60)

    unittest.main(verbosity=2)
