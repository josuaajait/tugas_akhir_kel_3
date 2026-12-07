
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import shutil
import tempfile
import unittest

import apply_approved_interpretations as approved


class ApprovedInterpretationTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.freeze = approved.validate_freeze()

        cls.source = approved.validate_source_package()

        cls.corpus = approved.load_json(
            approved.ROOT / "corpus.json"
        )

        cls.case_ids = {
            case["case_id"]
            for case in cls.corpus["cases"]
        }

        cls.rows = cls.source["labels"]

        cls.indexed = {
            approved.pair(row): row
            for row in cls.rows
        }

        cls.protected_hashes = {
            path: approved.sha256(path)
            for path in [
                approved.FREEZE,
                approved.RUBRIC_DIR
                / cls.freeze["rubric"],
                approved.RUBRIC_DIR
                / cls.freeze["decision_record"],
                approved.SOURCE / "SHA256SUMS.json",
                approved.ROOT / "corpus.json",
                *[
                    approved.SOURCE / name
                    for name in approved.SOURCE_HASHES
                ]
            ]
        }

    @classmethod
    def tearDownClass(cls):

        for path, expected in cls.protected_hashes.items():

            approved.require(
                approved.sha256(path) == expected,
                f"Protected source changed: {path}"
            )

        approved.validate_sources()

    def apply(self, rows=None, case_ids=None):

        return approved.apply_decisions(
            self.rows if rows is None else rows,
            self.case_ids
            if case_ids is None else case_ids
        )

    def test_01_frozen_rubric_integrity(self):

        self.assertEqual(
            self.freeze["rubric_sha256"],
            approved.RUBRIC_HASH
        )

        self.assertEqual(
            self.freeze["decision_record_sha256"],
            approved.DECISION_HASH
        )

        self.assertEqual(
            self.freeze["meeting_date"],
            "2026-12-07"
        )

        self.assertEqual(
            set(self.freeze["participants"]),
            {
                "Mikhael Josua Roganda",
                "Johannes Sitorus"
            }
        )

    def test_02_historical_evidence_integrity(self):

        self.assertEqual(
            approved.load_json(
                approved.SOURCE / "SHA256SUMS.json"
            ),
            approved.SOURCE_HASHES
        )

        for name, expected in (
            approved.SOURCE_HASHES.items()
        ):

            with self.subTest(filename=name):

                self.assertEqual(
                    approved.sha256(
                        approved.SOURCE / name
                    ),
                    expected
                )

        self.assertEqual(len(self.rows), 990)

        self.assertEqual(
            approved.distribution(self.rows),
            approved.BEFORE_COUNTS
        )

    def test_03_approved_label_changes(self):

        updated, changes, _ = self.apply()

        expected = {
            ("SYN-020", "LV-R01"),
            ("SYN-024", "LV-R01"),
            ("EDGE-005", "LV-V04")
        }

        self.assertEqual(len(changes), 3)

        self.assertEqual(
            {approved.pair(row) for row in changes},
            expected
        )

        indexed = {
            approved.pair(row): row
            for row in updated
        }

        for change in changes:

            key = approved.pair(change)

            self.assertEqual(
                change["old_label"],
                "UNDETERMINED"
            )

            self.assertEqual(
                change["new_label"],
                "COMPLIANT"
            )

            self.assertEqual(
                indexed[key]["label"],
                "COMPLIANT"
            )

            self.assertEqual(
                indexed[key]["approved_interpretation"],
                change
            )

            self.assertEqual(
                change["rubric_sha256"],
                approved.RUBRIC_HASH
            )

            self.assertEqual(
                change["decision_record_sha256"],
                approved.DECISION_HASH
            )

        self.assertEqual(
            indexed[("EDGE-005", "LV-V01")]["label"],
            "VIOLATED"
        )

    def test_04_label_distribution(self):

        updated, _, _ = self.apply()

        self.assertEqual(
            approved.distribution(updated),
            {
                "COMPLIANT": 849,
                "VIOLATED": 68,
                "NOT_APPLICABLE": 53,
                "UNDETERMINED": 20
            }
        )

        self.assertEqual(len(updated), 990)

        self.assertEqual(
            len({
                approved.pair(row)
                for row in updated
            }),
            990
        )

    def test_05_unchanged_annotations(self):

        updated, _, _ = self.apply()

        unchanged = 0

        for row in updated:

            key = approved.pair(row)

            if key not in approved.DECISIONS:

                self.assertEqual(
                    row,
                    self.indexed[key]
                )

                unchanged += 1

            else:

                for field in (
                    "case_id",
                    "review_id",
                    "origin",
                    "rule_id",
                    "controller_sha256",
                    "spec_sha256",
                    "audit_annotation",
                    "reconciliation"
                ):

                    self.assertEqual(
                        row[field],
                        self.indexed[key][field]
                    )

        self.assertEqual(unchanged, 987)

    def test_06_input_not_modified(self):

        original = deepcopy(self.rows)

        updated, _, _ = self.apply()

        self.assertEqual(
            self.rows,
            original
        )

        self.assertIsNot(
            updated,
            self.rows
        )

        updated[0]["reason"] = "temporary test value"

        self.assertEqual(
            self.rows,
            original
        )

    def test_07_unresolved_label_preservation(self):

        updated, _, unresolved = self.apply()

        self.assertEqual(len(unresolved), 20)

        self.assertTrue(
            all(
                row["case_id"] == "SYN-023"
                for row in unresolved
            )
        )

        indexed = {
            approved.pair(row): row
            for row in updated
        }

        self.assertEqual(
            indexed[("SYN-023", "LV-S01")]["label"],
            "VIOLATED"
        )

        self.assertEqual(
            indexed[("SYN-023", "LV-V05")]["label"],
            "NOT_APPLICABLE"
        )

        self.assertEqual(
            {
                approved.pair(row)
                for row in unresolved
            },
            {
                approved.pair(row)
                for row in self.rows
                if row["case_id"] == "SYN-023"
                and row["label"] == "UNDETERMINED"
            }
        )

    def test_08_invalid_annotation_matrix(self):

        missing = deepcopy(self.rows)
        missing.pop()

        duplicate = deepcopy(self.rows)
        duplicate[0] = deepcopy(duplicate[1])

        invalid = deepcopy(self.rows)
        invalid[0]["label"] = "INVALID"

        wrong_distribution = deepcopy(self.rows)

        row = next(
            row for row in wrong_distribution
            if row["label"] == "COMPLIANT"
        )

        row["label"] = "VIOLATED"

        scenarios = {
            "missing_pair": missing,
            "duplicate_pair": duplicate,
            "invalid_label": invalid,
            "wrong_distribution": wrong_distribution
        }

        for name, rows in scenarios.items():

            with self.subTest(scenario=name):

                with self.assertRaises(ValueError):

                    self.apply(rows=rows)

        invalid_cases = set(self.case_ids)
        invalid_cases.pop()

        with self.assertRaises(ValueError):

            self.apply(case_ids=invalid_cases)

    def test_09_human_attribution_rejected(self):

        scenarios = [
            ("human_review_attested", True),
            ("reviewer_name", "Invalid reviewer"),
            ("reviewed_at", "2026-12-07")
        ]

        for field, value in scenarios:

            with self.subTest(field=field):

                rows = deepcopy(self.rows)

                rows[0][field] = value

                with self.assertRaises(ValueError):

                    self.apply(rows=rows)

    def test_10_decision_preconditions(self):

        rows = deepcopy(self.rows)

        indexed = {
            approved.pair(row): row
            for row in rows
        }

        indexed[
            ("SYN-020", "LV-R01")
        ]["reconciliation"][
            "interpretation_pending"
        ] = False

        with self.assertRaises(ValueError):

            self.apply(rows=rows)

        rows = deepcopy(self.rows)

        indexed = {
            approved.pair(row): row
            for row in rows
        }

        anchor = indexed[
            ("EDGE-005", "LV-V01")
        ]

        other = next(
            row for row in rows
            if row["label"] == "COMPLIANT"
        )

        anchor["label"], other["label"] = (
            other["label"],
            anchor["label"]
        )

        self.assertEqual(
            approved.distribution(rows),
            approved.BEFORE_COUNTS
        )

        with self.assertRaises(ValueError):

            self.apply(rows=rows)

    def test_11_modified_frozen_documents(self):

        documents = [
            self.freeze["rubric"],
            self.freeze["decision_record"]
        ]

        for name in documents:

            with self.subTest(filename=name):

                with tempfile.TemporaryDirectory() as tmp:

                    folder = Path(tmp)

                    for filename in [
                        *documents,
                        approved.FREEZE.name
                    ]:

                        shutil.copy2(
                            approved.RUBRIC_DIR / filename,
                            folder / filename
                        )

                    with (folder / name).open("ab") as file:

                        file.write(b"\nModified test content\n")

                    with patch.multiple(
                        approved,
                        RUBRIC_DIR=folder,
                        FREEZE=folder / approved.FREEZE.name
                    ):

                        with self.assertRaises(ValueError):

                            approved.validate_freeze()

    def test_12_modified_historical_evidence(self):

        with tempfile.TemporaryDirectory() as tmp:

            folder = Path(tmp) / "source"

            shutil.copytree(
                approved.SOURCE,
                folder
            )

            target = folder / "pending-interpretations.json"

            with target.open("ab") as file:

                file.write(b"\n ")

            with patch.object(
                approved,
                "SOURCE",
                folder
            ):

                with self.assertRaises(ValueError):

                    approved.validate_source_package()

    def test_13_output_integration_and_overwrite(self):

        with tempfile.TemporaryDirectory() as tmp:

            destination = Path(tmp) / "output"

            with patch.object(
                approved,
                "OUTPUT",
                destination
            ):

                approved.run()

                expected_files = {
                    "updated-labels.json",
                    "applied-decisions.json",
                    "unresolved-labels.json",
                    "interpretation-manifest.json",
                    "SHA256SUMS.json"
                }

                self.assertEqual(
                    {
                        path.name
                        for path in destination.iterdir()
                    },
                    expected_files
                )

                checksums = approved.load_json(
                    destination / "SHA256SUMS.json"
                )

                self.assertEqual(
                    set(checksums),
                    expected_files - {"SHA256SUMS.json"}
                )

                for name, expected in checksums.items():

                    self.assertEqual(
                        approved.sha256(
                            destination / name
                        ),
                        expected
                    )

                manifest = approved.load_json(
                    destination / "interpretation-manifest.json"
                )

                self.assertEqual(
                    manifest["status"],
                    "EXPLORATORY_ONLY"
                )

                self.assertEqual(
                    manifest["changed_labels"],
                    3
                )

                self.assertEqual(
                    manifest["unchanged_labels"],
                    987
                )

                self.assertEqual(
                    manifest["binary_label_count"],
                    917
                )

                self.assertEqual(
                    manifest["human_reviewed_pairs"],
                    0
                )

                for field in (
                    "human_review_attested",
                    "independent_blind_annotation",
                    "independent_accuracy_evidence",
                    "ground_truth_finalized",
                    "frozen",
                    "held_out",
                    "critic_predictions_used"
                ):

                    self.assertIs(
                        manifest[field],
                        False
                    )

                output_before = {
                    path.name: approved.sha256(path)
                    for path in destination.iterdir()
                }

                with self.assertRaises(ValueError):

                    approved.run()

                self.assertEqual(
                    {
                        path.name: approved.sha256(path)
                        for path in destination.iterdir()
                    },
                    output_before
                )


if __name__ == "__main__":

    unittest.main(verbosity=2)
