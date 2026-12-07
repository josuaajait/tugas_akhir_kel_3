
import csv
import tempfile
import unittest

from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import independent_review_results_v4 as review
import reconcile_independent_reviews_v4 as recon

from validate_annotations import (
    sha256, load_json
)

from reconcile_reference_annotations import write_json


class ReviewReconciliationTests(unittest.TestCase):

    def setUp(self):

        temporary = tempfile.TemporaryDirectory()

        self.addCleanup(temporary.cleanup)

        self.root = Path(temporary.name)

        self.digest = "a" * 64

        self.authorization = {
            "reviewers": {
                "A": "TEST REVIEWER A",
                "B": "TEST REVIEWER B"
            }
        }

        self.manifest = {
            "archive_sha256": self.digest
        }

        self.pairs = {
            ("TEST-001", "LV-S01"),
            ("TEST-001", "LV-S05"),
            ("TEST-001", "LV-V01"),
            ("TEST-001", "LV-R01")
        }

        write_json(
            self.root
            / "distribution-authorization.json",
            self.authorization
        )

        # Mock the approved packet context.
        # All data are temporary synthetic fixtures.

        context = patch.object(
            review,
            "review_context",
            return_value=(
                self.authorization,
                self.manifest,
                self.pairs
            )
        )

        context.start()
        self.addCleanup(context.stop)

        self.returned = {}

        for slot in review.SLOTS:

            self.returned[slot] = (
                self.create_returned(slot)
            )

    def create_returned(self, slot):

        folder = self.root / f"returned-{slot}"
        folder.mkdir()

        name = self.authorization[
            "reviewers"
        ][slot]

        reviewer = (
            review.generator.create_reviewer_form()
        )

        reviewer.update({
            "reviewer_name": name,
            "review_started_at": "2026-12-07",
            "review_completed_at": "2026-12-07",
            "packet_sha256": self.digest
        })

        for field in reviewer["previous_exposure"]:

            if field != "details":

                reviewer["previous_exposure"][
                    field
                ] = False

        for field in reviewer["attestations"]:

            reviewer["attestations"][field] = True

        write_json(
            folder / "reviewer.json",
            reviewer
        )

        rows = []

        for case_id, rule_id in sorted(self.pairs):

            row = {
                field: ""
                for field in review.generator.FIELDS
            }

            row.update({
                "case_id": case_id,
                "rule_id": rule_id,
                "label": "COMPLIANT",
                "reason": "Synthetic test fixture",
                "reference": "Fixture rubric",
                "reviewer_name": name,
                "reviewed_at": "2026-12-07"
            })

            if rule_id == "LV-S05":

                row["label"] = "VIOLATED"

                row["violated_part"] = (
                    "public"
                    if slot == "A"
                    else "non-static"
                )

            if rule_id == "LV-V01":

                if slot == "B":

                    row["label"] = "VIOLATED"
                    row["violated_part"] = "core"

            rows.append(row)

        with (folder / "labels.csv").open(
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=review.generator.FIELDS
            )

            writer.writeheader()
            writer.writerows(rows)

        return folder

    def lock(self, slot):

        review.lock_review(
            self.root,
            slot,
            self.returned[slot]
        )

    def lock_both(self):

        self.lock("A")
        self.lock("B")

    def create_agreement(self):

        self.lock_both()

        review.run_agreement(self.root)

    def test_01_locking_integration(self):

        self.lock("A")

        rows = review.read_locked(
            self.root,
            "A",
            self.authorization,
            self.manifest,
            self.pairs
        )

        self.assertEqual(len(rows), 4)

        self.assertTrue(
            (self.root / "locked-review-A").is_dir()
        )

        self.assertFalse(
            (self.root / "locked-review-B").exists()
        )

    def test_02_locked_review_tampering_rejected(self):

        self.lock("A")

        path = (
            self.root
            / "locked-review-A"
            / "labels.csv"
        )

        with path.open("ab") as file:

            file.write(b"\nModified fixture")

        with self.assertRaises(ValueError):

            review.read_locked(
                self.root,
                "A",
                self.authorization,
                self.manifest,
                self.pairs
            )

    def test_03_lock_overwrite_rejected(self):

        self.lock("A")

        with self.assertRaises(ValueError):

            self.lock("A")

    def test_04_missing_second_review_blocked(self):

        self.lock("A")

        with self.assertRaises(ValueError):

            review.run_agreement(self.root)

    def test_05_agreement_integration(self):

        self.create_agreement()

        report = load_json(
            self.root / "agreement.json"
        )

        metrics = report["metrics"]

        self.assertEqual(
            metrics["pair_count"], 4
        )

        self.assertEqual(
            metrics["label_matches"], 3
        )

        self.assertEqual(
            metrics["exact_matches"], 2
        )

        self.assertEqual(
            metrics["disagreement_count"], 2
        )

        self.assertFalse(
            report["ground_truth_finalized"]
        )

    def test_06_reconciliation_integration(self):

        self.create_agreement()

        recon.prepare_reconciliation(self.root)

        output = self.root / "reconciliation"

        manifest = load_json(
            output
            / "reconciliation-manifest.json"
        )

        self.assertEqual(
            manifest["consensus_count"], 2
        )

        self.assertEqual(
            manifest["disagreement_count"], 2
        )

        self.assertEqual(
            manifest["resolved_disagreements"], 0
        )

        self.assertFalse(
            manifest["ground_truth_finalized"]
        )

        with (output / "resolutions.csv").open(
            encoding="utf-8-sig",
            newline=""
        ) as file:

            rows = list(csv.DictReader(file))

        self.assertEqual(len(rows), 2)

        for row in rows:

            self.assertEqual(
                row["resolved_label"], ""
            )

            self.assertEqual(
                row["resolution_reason"], ""
            )

        checksums = load_json(
            output / "SHA256SUMS.json"
        )

        self.assertEqual(len(checksums), 4)

        for name, expected in checksums.items():

            self.assertEqual(
                sha256(output / name),
                expected
            )

    def test_07_agreement_tampering_rejected(self):

        self.create_agreement()

        path = self.root / "agreement.json"

        report = load_json(path)

        report["metrics"]["exact_matches"] = 4

        path.unlink()

        write_json(path, report)

        with self.assertRaises(ValueError):

            recon.prepare_reconciliation(
                self.root
            )

    def test_08_reconciliation_overwrite_rejected(self):

        self.create_agreement()

        recon.prepare_reconciliation(self.root)

        with self.assertRaises(ValueError):

            recon.prepare_reconciliation(
                self.root
            )


if __name__ == "__main__":

    unittest.main(verbosity=2)