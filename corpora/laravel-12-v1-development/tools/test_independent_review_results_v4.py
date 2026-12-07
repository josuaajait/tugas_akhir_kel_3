
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

import independent_review_results_v4 as review

from prepare_independent_review_v4 import (
    create_reviewer_form,
    FIELDS
)


class IndependentReviewResultsTests(unittest.TestCase):

    def setUp(self):

        self.name = "TEST REVIEWER"
        self.digest = "a" * 64

        self.reviewer = create_reviewer_form()

        self.reviewer.update({
            "reviewer_name": self.name,
            "review_started_at": "2026-12-07",
            "review_completed_at": "2026-12-07",
            "packet_sha256": self.digest
        })

        for field in (
            self.reviewer["previous_exposure"]
        ):

            if field != "details":

                self.reviewer[
                    "previous_exposure"
                ][field] = False

        for field in self.reviewer["attestations"]:

            self.reviewer[
                "attestations"
            ][field] = True

        self.rows = []

        for rule in (
            "LV-S01", "LV-S05",
            "LV-V01", "LV-R01"
        ):

            row = {
                field: "" for field in FIELDS
            }

            row.update({
                "case_id": "TEST-001",
                "rule_id": rule,
                "label": "COMPLIANT",
                "reason": "Synthetic test fixture",
                "reference": "Test rubric",
                "reviewer_name": self.name,
                "reviewed_at": "2026-12-07"
            })

            self.rows.append(row)

        self.pairs = {
            review.pair(row)
            for row in self.rows
        }

    def validate(self, rows=None, reviewer=None):

        return review.validate_review(
            self.rows if rows is None else rows,
            self.reviewer
            if reviewer is None else reviewer,
            self.pairs,
            self.name,
            self.digest
        )

    def test_01_valid_review(self):

        self.assertEqual(
            len(self.validate()), 4
        )

    def test_02_missing_or_duplicate_pair(self):

        for rows in (
            self.rows[:-1],
            self.rows + [self.rows[0]]
        ):

            with self.assertRaises(ValueError):

                self.validate(rows=rows)

    def test_03_invalid_label_and_mixed_part(self):

        rows = deepcopy(self.rows)
        rows[0]["label"] = "NOT_EVALUATED"

        with self.assertRaises(ValueError):

            self.validate(rows=rows)

        rows = deepcopy(self.rows)
        rows[1]["label"] = "VIOLATED"
        rows[1]["violated_part"] = "invalid"

        with self.assertRaises(ValueError):

            self.validate(rows=rows)

        rows[1]["violated_part"] = "public"

        self.assertEqual(
            len(self.validate(rows=rows)), 4
        )

    def test_04_exposed_reviewer_rejected(self):

        for value in (True, None):

            reviewer = deepcopy(
                self.reviewer
            )

            reviewer["previous_exposure"][
                "seen_ai_labels"
            ] = value

            with self.assertRaises(ValueError):

                self.validate(
                    reviewer=reviewer
                )

    def test_05_attestation_and_binding(self):

        reviewer = deepcopy(self.reviewer)

        reviewer["attestations"][
            "did_not_use_critic_predictions"
        ] = False

        with self.assertRaises(ValueError):

            self.validate(reviewer=reviewer)

        reviewer = deepcopy(self.reviewer)
        reviewer["packet_sha256"] = "wrong"

        with self.assertRaises(ValueError):

            self.validate(reviewer=reviewer)

    def test_06_identity_and_date_validation(self):

        rows = deepcopy(self.rows)
        rows[0]["reviewer_name"] = "OTHER"

        with self.assertRaises(ValueError):

            self.validate(rows=rows)

        rows = deepcopy(self.rows)
        rows[0]["reviewed_at"] = "2026-12-06"

        with self.assertRaises(ValueError):

            self.validate(rows=rows)

    def test_07_known_kappa(self):

        first = self.validate()

        keys = sorted(first)

        first[keys[2]]["label"] = "VIOLATED"
        first[keys[3]]["label"] = "VIOLATED"

        second = deepcopy(first)

        second[keys[1]]["label"] = "VIOLATED"

        result = review.calculate_agreement(
            first, second
        )

        self.assertEqual(
            result["label_matches"], 3
        )

        self.assertAlmostEqual(
            result["label_agreement_percent"],
            75.0
        )

        self.assertAlmostEqual(
            result["cohens_kappa"], 0.5
        )

    def test_08_undefined_kappa(self):

        first = self.validate()

        result = review.calculate_agreement(
            first, deepcopy(first)
        )

        self.assertEqual(
            result["label_agreement_percent"],
            100.0
        )

        self.assertIsNone(
            result["cohens_kappa"]
        )

    def test_09_mixed_part_disagreement(self):

        rows = deepcopy(self.rows)

        rows[1]["label"] = "VIOLATED"
        rows[1]["violated_part"] = "public"

        first = self.validate(rows=rows)

        rows[1]["violated_part"] = "non-static"

        second = self.validate(rows=rows)

        result = review.agreement_summary(
            first, second
        )

        self.assertEqual(
            result["label_agreement_percent"],
            100.0
        )

        self.assertEqual(
            result["exact_agreement_percent"],
            75.0
        )

        self.assertEqual(
            result["disagreement_count"], 1
        )

        self.assertEqual(
            result["breakdown"][
                "LV-S05"
            ]["exact_agreement_percent"],
            0.0
        )

    def test_10_missing_authorization_blocked(self):

        with tempfile.TemporaryDirectory() as tmp:

            with self.assertRaisesRegex(
                ValueError,
                "authorization unavailable"
            ):

                review.review_context(
                    Path(tmp)
                )


if __name__ == "__main__":

    unittest.main(verbosity=2)
