
import json
import sys
import tempfile
import unittest

from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from openpyxl import Workbook, load_workbook


TOOLS = (
    Path(__file__).resolve().parents[1]
    / "corpora/laravel-12-v1-development/tools"
)

sys.path.insert(0, str(TOOLS))

import validate_preliminary_review_v4 as validator
import import_preliminary_review_v4 as importer
import lock_preliminary_review_v4 as locker


RULES = [
    "LV-S01", "LV-S02", "LV-S03",
    "LV-S04", "LV-S05", "LV-S06",
    "LV-S07", "LV-G01", "LV-G05",
    "LV-V01", "LV-V02", "LV-V03",
    "LV-V04", "LV-V05", "LV-I01",
    "LV-I02", "LV-E01", "LV-E02",
    "LV-E03", "LV-R01", "LV-R02",
    "LV-R03",
]

EXPECTED_REVISIONS = {
    ("SYN-006", "LV-I02"),
    ("SYN-016", "LV-I02"),
    ("SYN-024", "LV-S07"),
    ("EDGE-006", "LV-I02"),
    ("EDGE-008", "LV-S07"),
    ("QWN-008", "LV-R01"),
}

REQUIRED_VIOLATIONS = {
    ("SYN-006", "LV-I01"),
    ("SYN-016", "LV-V01"),
    ("SYN-016", "LV-I01"),
    ("EDGE-005", "LV-V01"),
    ("EDGE-005", "LV-I01"),
    ("QWN-008", "LV-V02"),
    ("QWN-008", "LV-V03"),
} | EXPECTED_REVISIONS


class PreliminaryReviewTests(unittest.TestCase):

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)

        self.base = Path(temporary.name)
        self.root = self.base / "corpus"
        self.root.mkdir()

        self.source = self.base / "updated-labels.json"
        self.workbook = self.base / "review.xlsx"
        self.rubric = self.base / "rubric.md"

        self.import_dir = self.base / "imported"
        self.lock_dir = self.base / "locked"

        self.rubric.write_text(
            "Synthetic test rubric\n",
            encoding="utf-8",
        )

        self.create_fixture()

        stack = ExitStack()
        self.addCleanup(stack.close)

        stack.enter_context(
            patch.multiple(
                validator,
                ROOT=self.root,
                SOURCE_HASH=validator.sha256(self.source),
            )
        )

        stack.enter_context(
            patch.multiple(
                importer,
                ROOT=self.root,
                SOURCE=self.source,
                WORKBOOK=self.workbook,
                RUBRIC=self.rubric,
                OUTPUT=self.import_dir,
                validate_review=self.validate,
            )
        )

        stack.enter_context(
            patch.multiple(
                locker,
                SOURCE=self.source,
                IMPORT_DIR=self.import_dir,
                LOCK_DIR=self.lock_dir,
                validate_review=self.validate,
            )
        )

    def create_fixture(self):
        spec = self.root / "spec.json"

        importer.write_json(
            spec,
            {"resource": "products"},
        )

        cases = []

        for prefix, origin, count in (
            ("SYN", "synthetic", 25),
            ("EDGE", "edge", 8),
            ("QWN", "qwen", 12),
        ):
            for index in range(1, count + 1):
                case_id = f"{prefix}-{index:03d}"

                controller = (
                    self.root / f"{case_id}.php"
                )

                controller.write_text(
                    f"<?php\n// Fixture {case_id}\n",
                    encoding="utf-8",
                )

                cases.append({
                    "case_id": case_id,
                    "origin": origin,
                    "controller": controller.name,
                    "spec": spec.name,
                    "controller_sha256":
                        validator.sha256(controller),
                    "spec_sha256":
                        validator.sha256(spec),
                })

        importer.write_json(
            self.root / "corpus.json",
            {
                "cases": cases,
                "rule_ids": RULES,
            },
        )

        pairs = [
            (case["case_id"], rule)
            for case in cases
            for rule in RULES
        ]

        assigned = {
            pair: "VIOLATED"
            for pair in REQUIRED_VIOLATIONS
        }

        remaining = [
            pair for pair in pairs
            if pair not in assigned
        ]

        for label, count in (
            (
                "VIOLATED",
                68 - len(REQUIRED_VIOLATIONS),
            ),
            ("NOT_APPLICABLE", 53),
            ("UNDETERMINED", 20),
        ):
            for pair in remaining[:count]:
                assigned[pair] = label

            remaining = remaining[count:]

        annotations = []
        workbook = Workbook()

        sheet = workbook.active
        sheet.title = "Validation"
        sheet.append(validator.HEADERS)

        self.row_numbers = {}

        for case in cases:
            for rule in RULES:
                pair = (case["case_id"], rule)

                reference_label = assigned.get(
                    pair,
                    "COMPLIANT",
                )

                row = {
                    "case_id": case["case_id"],
                    "origin": case["origin"],
                    "rule_id": rule,
                    "label": reference_label,
                    "reason": "Synthetic reference reason",
                    "reference": "Synthetic rubric",
                    "evidence": "Fixture line 2",
                    "annotation_method": "test_fixture",
                    "controller_sha256":
                        case["controller_sha256"],
                    "spec_sha256":
                        case["spec_sha256"],
                }

                annotations.append(row)

                revise = pair in EXPECTED_REVISIONS

                human_label = (
                    "COMPLIANT"
                    if revise
                    else reference_label
                )

                part = None

                if human_label == "VIOLATED":
                    if rule == "LV-V01":
                        part = "core"

                    elif rule == "LV-S05":
                        part = "public"

                sheet.append([
                    *[
                        validator.as_text(row[field])
                        for field in validator.SOURCE_FIELDS
                    ],
                    "REVISE" if revise else "ACCEPT",
                    human_label,
                    part,
                    "Synthetic review reason",
                    "Synthetic rubric",
                    "Fixture line 2",
                    "Test Researcher",
                    "2026-12-08",
                ])

                self.row_numbers[pair] = sheet.max_row

        workbook.save(self.workbook)
        workbook.close()

        importer.write_json(
            self.source,
            {
                "corpus_id": "laravel-12-v1-development",
                "corpus_version": "0.1.0",
                "rubric_sha256":
                    validator.sha256(self.rubric),
                "labels": annotations,
            },
        )

    def validate(self):
        return validator.validate_review(
            self.workbook,
            self.source,
        )

    def change_cell(self, address, value):
        workbook = load_workbook(self.workbook)

        try:
            workbook["Validation"][address] = value
            workbook.save(self.workbook)
        finally:
            workbook.close()

    # ----------------------------------------
    # Validator tests
    # ----------------------------------------

    def test_valid_workbook(self):
        result = self.validate()

        self.assertEqual(result["count"], 990)

        self.assertEqual(
            result["decisions"],
            {"ACCEPT": 984, "REVISE": 6},
        )

        self.assertEqual(
            result["distribution"],
            {
                "COMPLIANT": 855,
                "VIOLATED": 62,
                "NOT_APPLICABLE": 53,
                "UNDETERMINED": 20,
            },
        )

    def test_reference_checksum_mismatch(self):
        with self.source.open("ab") as stream:
            stream.write(b"\n")

        with self.assertRaisesRegex(
            ValueError,
            "Reference checksum mismatch",
        ):
            self.validate()

    def test_controller_modified(self):
        controller = self.root / "SYN-001.php"

        controller.write_text(
            "<?php // changed",
            encoding="utf-8",
        )

        with self.assertRaisesRegex(
            ValueError,
            "Source integrity mismatch",
        ):
            self.validate()

    def test_specification_modified(self):
        importer.write_json(
            self.root / "spec.json",
            {"resource": "changed"},
        )

        with self.assertRaisesRegex(
            ValueError,
            "Source integrity mismatch",
        ):
            self.validate()

    def test_reference_column_modified(self):
        self.change_cell("E2", "Changed reference")

        with self.assertRaisesRegex(
            ValueError,
            "Reference columns changed",
        ):
            self.validate()

    def test_invalid_dimensions(self):
        self.change_cell("Q2", "Unexpected column")

        with self.assertRaisesRegex(
            ValueError,
            "Invalid workbook dimensions",
        ):
            self.validate()

    def test_duplicate_pair(self):
        workbook = load_workbook(self.workbook)

        try:
            sheet = workbook["Validation"]

            for column in range(1, 17):
                sheet.cell(3, column).value = (
                    sheet.cell(2, column).value
                )

            workbook.save(self.workbook)
        finally:
            workbook.close()

        with self.assertRaisesRegex(
            ValueError,
            "Invalid or duplicate pair",
        ):
            self.validate()

    def test_formula_rejected(self):
        self.change_cell("L2", "=1+1")

        with self.assertRaisesRegex(
            ValueError,
            "Unexpected formula",
        ):
            self.validate()

    def test_pending_decision_rejected(self):
        self.change_cell("I2", "PENDING")

        with self.assertRaisesRegex(
            ValueError,
            "Unfinished decision",
        ):
            self.validate()

    def test_inconsistent_decision(self):
        self.change_cell("I2", "REVISE")

        with self.assertRaisesRegex(
            ValueError,
            "Inconsistent decision",
        ):
            self.validate()

    def test_missing_review_reason(self):
        self.change_cell("L2", None)

        with self.assertRaisesRegex(
            ValueError,
            "Incomplete review metadata",
        ):
            self.validate()

    def test_invalid_mixed_rule_part(self):
        row = self.row_numbers[
            ("SYN-016", "LV-V01")
        ]

        self.change_cell(f"K{row}", "invalid")

        with self.assertRaisesRegex(
            ValueError,
            "Invalid violated part",
        ):
            self.validate()

    # ----------------------------------------
    # Importer tests
    # ----------------------------------------

    def test_import_success(self):
        manifest = importer.import_review()

        self.assertEqual(manifest["count"], 990)

        self.assertEqual(
            manifest["outstanding_reconciliations"],
            4,
        )

        self.assertFalse(
            manifest["ground_truth_finalized"]
        )

        self.assertFalse(
            manifest["independent_review_completed"]
        )

        payload = validator.load_json(
            self.import_dir / "preliminary-labels.json"
        )

        actual_revisions = {
            (row["case_id"], row["rule_id"])
            for row in payload["labels"]
            if row["decision"] == "REVISE"
        }

        self.assertEqual(
            actual_revisions,
            EXPECTED_REVISIONS,
        )

        self.assertEqual(
            Counter(
                row["label"]
                for row in payload["labels"]
            ),
            {
                "COMPLIANT": 855,
                "VIOLATED": 62,
                "NOT_APPLICABLE": 53,
                "UNDETERMINED": 20,
            },
        )

    def test_import_preserves_inputs(self):
        before = importer.input_checksums()

        importer.import_review()

        self.assertEqual(
            before,
            importer.input_checksums(),
        )

    def test_import_overwrite_rejected(self):
        importer.import_review()

        manifest_path = (
            self.import_dir / "import-manifest.json"
        )

        before = validator.sha256(manifest_path)

        with self.assertRaisesRegex(
            ValueError,
            "Import already exists",
        ):
            importer.import_review()

        self.assertEqual(
            before,
            validator.sha256(manifest_path),
        )

    def test_unapproved_revision_rejected(self):
        result = self.validate()

        revised = next(
            row for row in result["labels"]
            if row["decision"] == "REVISE"
        )

        revised["case_id"] = "UNAPPROVED-CASE"

        with self.assertRaisesRegex(
            ValueError,
            "Revisions differ from approved decisions",
        ):
            importer.verify_approved_decisions(
                result
            )

    def test_rubric_modified(self):
        self.rubric.write_text(
            "Modified rubric",
            encoding="utf-8",
        )

        with self.assertRaisesRegex(
            ValueError,
            "Frozen rubric checksum mismatch",
        ):
            importer.import_review()

    # ----------------------------------------
    # Snapshot locking tests
    # ----------------------------------------

    def test_lock_success(self):
        importer.import_review()
        manifest = locker.lock_review()

        self.assertTrue(manifest["snapshot_locked"])
        self.assertFalse(manifest["frozen"])
        self.assertFalse(
            manifest["ground_truth_finalized"]
        )

        self.assertEqual(
            manifest["count"],
            990,
        )

        self.assertEqual(
            manifest["outstanding_reconciliations"],
            4,
        )

        self.assertEqual(
            locker.verify_snapshot(self.lock_dir),
            manifest,
        )

    def test_lock_overwrite_rejected(self):
        importer.import_review()
        locker.lock_review()

        manifest_path = (
            self.lock_dir / "lock-manifest.json"
        )

        before = validator.sha256(manifest_path)

        with self.assertRaisesRegex(
            ValueError,
            "Locked snapshot already exists",
        ):
            locker.lock_review()

        self.assertEqual(
            before,
            validator.sha256(manifest_path),
        )

    def test_import_tampering_detected(self):
        importer.import_review()

        path = (
            self.import_dir / "preliminary-labels.json"
        )

        with path.open("ab") as stream:
            stream.write(b"\n")

        with self.assertRaisesRegex(
            ValueError,
            "Imported output checksum mismatch",
        ):
            locker.lock_review()

        self.assertFalse(self.lock_dir.exists())

    def test_snapshot_tampering_detected(self):
        importer.import_review()
        locker.lock_review()

        path = (
            self.lock_dir / "preliminary-labels.json"
        )

        with path.open("ab") as stream:
            stream.write(b"\n")

        with self.assertRaisesRegex(
            ValueError,
            "Locked snapshot checksum mismatch",
        ):
            locker.verify_snapshot(self.lock_dir)

    def test_changed_import_with_recomputed_checksum(self):
        importer.import_review()

        path = (
            self.import_dir / "preliminary-labels.json"
        )

        payload = validator.load_json(path)

        payload["labels"][0]["reason"] = (
            "Tampered review reason"
        )

        importer.write_json(path, payload)

        manifest_path = (
            self.import_dir / "import-manifest.json"
        )

        manifest = validator.load_json(manifest_path)

        manifest["output_checksums"][
            path.name
        ] = validator.sha256(path)

        importer.write_json(
            manifest_path,
            manifest,
        )

        with self.assertRaisesRegex(
            ValueError,
            "Imported labels differ from validated workbook",
        ):
            locker.lock_review()

        self.assertFalse(self.lock_dir.exists())


if __name__ == "__main__":
    unittest.main()
