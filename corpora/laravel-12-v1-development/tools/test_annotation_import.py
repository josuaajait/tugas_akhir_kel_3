
from pathlib import Path
from contextlib import redirect_stdout
from unittest.mock import patch
import tempfile
import unittest
import hashlib
import json
import csv
import io

import validate_annotations as validator
import import_reviewed_annotations as importer


SIMULATED_REVIEWER = "SIMULATION_ONLY"
SIMULATED_DATE = "2000-01-01"


class AnnotationImportTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.workspace = Path(self.temp.name)

        self.returned = (
            self.workspace / "returned-review"
        )

        self.output = (
            self.workspace / "imported-review"
        )

        self.returned.mkdir()

        self.labels_path = (
            self.returned / "labels.csv"
        )

        self.reviewer_path = (
            self.returned / "reviewer.json"
        )

        patches = [
            patch.object(
                validator,
                "RETURNED",
                self.returned
            ),
            patch.object(
                importer,
                "RETURNED",
                self.returned
            ),
            patch.object(
                importer,
                "OUTPUT",
                self.output
            )
        ]

        for item in patches:
            item.start()
            self.addCleanup(item.stop)

        self.corpus_before = self.hash_corpus()


    def tearDown(self):

        self.assertEqual(
            self.hash_corpus(),
            self.corpus_before,
            "Original corpus was modified."
        )


    def hash_corpus(self):

        paths = [
            validator.ROOT / "corpus.json"
        ]

        corpus = validator.load_json(
            paths[0]
        )

        for case in corpus["cases"]:
            paths.extend([
                validator.ROOT / case["controller"],
                validator.ROOT / case["spec"]
            ])

        return {
            str(path): hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
            for path in set(paths)
        }


    def create_simulated_review(self):

        source = (
            validator.DRAFT / "labels-ai-draft.csv"
        )

        with source.open(
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            self.fields = reader.fieldnames
            self.rows = list(reader)

        self.assertEqual(
            len(self.rows),
            990
        )

        for row in self.rows:

            row["reviewer_name"] = (
                SIMULATED_REVIEWER
            )

            row["reviewed_at"] = (
                SIMULATED_DATE
            )

        self.reviewer = validator.load_json(
            validator.PACKET / "reviewer.json"
        )

        self.reviewer.update({
            "reviewer_name": SIMULATED_REVIEWER,
            "review_started_at": SIMULATED_DATE,
            "review_completed_at": SIMULATED_DATE,
            "additional_notes": (
                "TEST DATA ONLY. "
                "No actual human review occurred."
            )
        })

        self.reviewer["previous_exposure"] = {
            "t1_critic_results": False,
            "mutation_design": False,
            "proposed_labels": True,
            "previous_exposure_details": (
                "Simulated values for unit testing only."
            )
        }

        self.reviewer["attestations"] = {
            "read_controllers_and_specs": True,
            "reviewed_rule_references": True,
            "did_not_use_critic_predictions": True,
            "labels_reflect_own_review": True
        }

        self.write_simulated_labels()
        self.write_simulated_reviewer()


    def write_simulated_labels(self):

        with self.labels_path.open(
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=self.fields
            )

            writer.writeheader()
            writer.writerows(self.rows)


    def write_simulated_reviewer(self):

        self.reviewer_path.write_text(
            json.dumps(
                self.reviewer,
                indent=2
            ),
            encoding="utf-8"
        )


    def run_import(self):

        buffer = io.StringIO()

        with redirect_stdout(buffer):
            importer.import_annotations()

        return buffer.getvalue()


    def test_01_missing_review_is_blocked(self):

        result = self.run_import()

        self.assertIn(
            "Import status: BLOCKED",
            result
        )

        self.assertFalse(
            self.output.exists()
        )


    def test_02_incomplete_review_is_rejected(self):

        self.create_simulated_review()

        self.reviewer_path.unlink()

        with self.assertRaisesRegex(
            ValueError,
            "Incomplete human review files"
        ):
            self.run_import()

        self.assertFalse(
            self.output.exists()
        )


    def test_03_invalid_label_is_rejected(self):

        self.create_simulated_review()

        self.rows[0]["label"] = "INVALID_LABEL"

        self.write_simulated_labels()

        with self.assertRaisesRegex(
            ValueError,
            "Invalid label"
        ):
            self.run_import()

        self.assertFalse(
            self.output.exists()
        )


    def test_04_wrong_reviewer_is_rejected(self):

        self.create_simulated_review()

        self.rows[0]["reviewer_name"] = (
            "DIFFERENT_SIMULATED_REVIEWER"
        )

        self.write_simulated_labels()

        with self.assertRaisesRegex(
            ValueError,
            "Reviewer identity mismatch"
        ):
            self.run_import()

        self.assertFalse(
            self.output.exists()
        )


    def test_05_duplicate_label_is_rejected(self):

        self.create_simulated_review()

        self.rows.append(
            self.rows[0].copy()
        )

        self.write_simulated_labels()

        with self.assertRaisesRegex(
            ValueError,
            "Duplicate label"
        ):
            self.run_import()

        self.assertFalse(
            self.output.exists()
        )


    def test_06_critic_exposure_is_rejected(self):

        self.create_simulated_review()

        self.reviewer["attestations"][
            "did_not_use_critic_predictions"
        ] = False

        self.write_simulated_reviewer()

        with self.assertRaisesRegex(
            ValueError,
            "Review used Critic predictions"
        ):
            self.run_import()

        self.assertFalse(
            self.output.exists()
        )


    def test_07_valid_review_is_imported(self):

        self.create_simulated_review()

        # Artificial correction to test change tracking.
        target = next(
            row for row in self.rows
            if row["label"] == "COMPLIANT"
        )

        target["label"] = "VIOLATED"

        target["reason"] = (
            "Artificial correction for testing only."
        )

        self.write_simulated_labels()

        result = self.run_import()

        self.assertIn(
            "Human annotation import: PASS",
            result
        )

        expected_files = {
            "reviewed-labels.json",
            "label-changes.json",
            "unresolved-labels.json",
            "reviewer.json",
            "import-manifest.json",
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
            manifest["human_reviewed_pairs"],
            990
        )

        self.assertEqual(
            manifest["changed_labels"],
            1
        )

        self.assertEqual(
            manifest["unchanged_labels"],
            989
        )

        self.assertFalse(
            manifest["ground_truth_finalized"]
        )

        self.assertFalse(
            manifest["corpus_frozen"]
        )

        self.assertFalse(
            manifest["independent_blind_annotation"]
        )

        self.assertEqual(
            manifest["reviewer_name"],
            SIMULATED_REVIEWER
        )

        labels = validator.load_json(
            self.output / "reviewed-labels.json"
        )

        self.assertEqual(
            len(labels["labels"]),
            990
        )

        corpus = validator.load_json(
            validator.ROOT / "corpus.json"
        )

        expected_pairs = {
            (case["case_id"], rule_id)
            for case in corpus["cases"]
            for rule_id in corpus["rule_ids"]
        }

        actual_pairs = {
            (entry["case_id"], entry["rule_id"])
            for entry in labels["labels"]
        }

        self.assertEqual(
            actual_pairs,
            expected_pairs
        )

        changes = validator.load_json(
            self.output / "label-changes.json"
        )

        self.assertEqual(
            changes["changed_labels"],
            1
        )

        self.assertEqual(
            changes["changes"][0]["ai_label"],
            "COMPLIANT"
        )

        self.assertEqual(
            changes["changes"][0]["reviewed_label"],
            "VIOLATED"
        )

        checksums = validator.load_json(
            self.output / "SHA256SUMS.json"
        )

        self.assertEqual(
            len(checksums),
            5
        )

        for filename, expected in checksums.items():

            actual = hashlib.sha256(
                (self.output / filename).read_bytes()
            ).hexdigest()

            self.assertEqual(
                actual,
                expected
            )


    def test_08_repeated_import_is_rejected(self):

        self.create_simulated_review()

        self.run_import()

        manifest_path = (
            self.output / "import-manifest.json"
        )

        original = manifest_path.read_bytes()

        with self.assertRaisesRegex(
            ValueError,
            "Imported review already exists"
        ):
            self.run_import()

        self.assertEqual(
            manifest_path.read_bytes(),
            original
        )


if __name__ == "__main__":

    print("=" * 60)
    print("T3 ANNOTATION IMPORT TESTS")
    print("MODE: SIMULATION ONLY")
    print("NO ACTUAL HUMAN ATTESTATION")
    print("=" * 60)

    unittest.main(verbosity=2)
