
from collections import Counter
from copy import deepcopy
from unittest.mock import patch
import unittest

import reconcile_reference_annotations as recon


EXPECTED_CHECKSUMS = {
    "reconciled-labels.json":
        "002f3dc4207a824c6025110f64066b0870cf7773f1e806f976047881681c83ab",
    "label-changes.json":
        "7cecc0717993ca573ecdc566c4a39ceafdd3791873374c36776eb6b31afa29de",
    "pending-interpretations.json":
        "fbd67b71af8c0e761b9bf3afec027c0db173abd73df1a247c23c748120a62043",
    "unresolved-labels.json":
        "8a351421211c9fd02eb7e19598ae31a1be79c68017ed1e651da689b5abfa2730",
    "reconciliation-manifest.json":
        "60d29bba6e377e97da861077a113a147bb30b7aa53312136f58e1f39f4fc155d"
}


EXPECTED_COUNTS = {
    "COMPLIANT": 846,
    "VIOLATED": 68,
    "NOT_APPLICABLE": 53,
    "UNDETERMINED": 23
}


EXPECTED_ORIGIN_COUNTS = {
    "edge_case": {
        "COMPLIANT": 156,
        "VIOLATED": 11,
        "NOT_APPLICABLE": 8,
        "UNDETERMINED": 1
    },
    "qwen": {
        "COMPLIANT": 215,
        "VIOLATED": 29,
        "NOT_APPLICABLE": 20,
        "UNDETERMINED": 0
    },
    "synthetic": {
        "COMPLIANT": 475,
        "VIOLATED": 28,
        "NOT_APPLICABLE": 25,
        "UNDETERMINED": 22
    }
}


EXPECTED_PENDING = {
    ("SYN-020", "LV-R01"): "COMPLIANT",
    ("SYN-024", "LV-R01"): "COMPLIANT",
    ("EDGE-005", "LV-V04"): "VIOLATED"
}


def pair(row):

    return (
        row["case_id"],
        row["rule_id"]
    )


class ReferenceReconciliationTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.source_hashes = recon.get_source_hashes()

        (
            cls.corpus,
            pint_labels,
            cls.lint_rows,
            cls.eligible
        ) = recon.load_reference_inputs()

        cls.original_rows, cls.indexed = (
            recon.load_audited_labels(cls.corpus)
        )

        cls.filenames = recon.get_expected_filenames(
            cls.corpus,
            pint_labels
        )

        cls.references = recon.load_reference_results(
            cls.indexed,
            cls.filenames,
            cls.source_hashes
        )

        cls.reconciled = recon.load_json(
            recon.DESTINATION / "reconciled-labels.json"
        )

        cls.rows = cls.reconciled["labels"]

        cls.manifest = recon.load_json(
            recon.DESTINATION
            / "reconciliation-manifest.json"
        )

        cls.output_hashes = {
            path: recon.sha256(path)
            for path in recon.DESTINATION.iterdir()
            if path.is_file()
        }

    @classmethod
    def tearDownClass(cls):

        recon.validate_source_hashes(
            cls.source_hashes
        )

        for path, expected in cls.output_hashes.items():

            recon.require(
                recon.sha256(path) == expected,
                f"Output modified during tests: {path}"
            )

        recon.validate_sources()

    def test_01_actual_output_checksums(self):

        checksums = recon.load_json(
            recon.DESTINATION / "SHA256SUMS.json"
        )

        self.assertEqual(
            checksums,
            EXPECTED_CHECKSUMS
        )

        self.assertEqual(
            set(cls_path.name for cls_path in
                recon.DESTINATION.iterdir()),
            set(EXPECTED_CHECKSUMS)
            | {"SHA256SUMS.json"}
        )

        for filename, expected in checksums.items():

            with self.subTest(filename=filename):

                self.assertEqual(
                    recon.sha256(
                        recon.DESTINATION / filename
                    ),
                    expected
                )

    def test_02_complete_annotation_matrix(self):

        self.assertEqual(
            len(self.rows),
            990
        )

        self.assertEqual(
            self.reconciled["count"],
            990
        )

        self.assertEqual(
            len({pair(row) for row in self.rows}),
            990
        )

        self.assertEqual(
            {pair(row) for row in self.rows},
            set(self.indexed)
        )

        for row in self.rows:

            original = self.indexed[pair(row)]

            self.assertEqual(
                row["audit_annotation"],
                original
            )

            for field in (
                "case_id",
                "review_id",
                "origin",
                "rule_id",
                "controller_sha256",
                "spec_sha256"
            ):

                self.assertEqual(
                    row[field],
                    original[field]
                )

            self.assertIs(
                row["human_review_attested"],
                False
            )

            self.assertIsNone(row["reviewer_name"])
            self.assertIsNone(row["reviewed_at"])

    def test_03_reconciliation_reproducibility(self):

        expected_rows, expected_changes = (
            recon.reconcile_labels(
                self.original_rows,
                self.references
            )
        )

        actual_changes = recon.load_json(
            recon.DESTINATION / "label-changes.json"
        )

        self.assertEqual(
            self.rows,
            expected_rows
        )

        self.assertEqual(
            actual_changes["count"],
            75
        )

        self.assertEqual(
            actual_changes["changes"],
            expected_changes
        )

    def test_04_label_change_history(self):

        changes = recon.load_json(
            recon.DESTINATION / "label-changes.json"
        )["changes"]

        changed_pairs = {
            pair(row) for row in changes
        }

        self.assertEqual(
            len(changed_pairs),
            75
        )

        actual_changed_pairs = {
            pair(row)
            for row in self.rows
            if row["label"]
            != self.indexed[pair(row)]["label"]
        }

        self.assertEqual(
            actual_changed_pairs,
            changed_pairs
        )

        self.assertEqual(
            Counter(row["rule_id"] for row in changes),
            {
                "LV-S01": 44,
                "LV-G01": 31
            }
        )

        for row in changes:

            key = pair(row)

            self.assertEqual(
                row["old_label"],
                "UNDETERMINED"
            )

            self.assertEqual(
                row["old_label"],
                self.indexed[key]["label"]
            )

            self.assertIn(
                row["new_label"],
                {"COMPLIANT", "VIOLATED"}
            )

            self.assertEqual(
                row["new_label"],
                self.references[key]["label"]
            )

            self.assertEqual(
                row["reference_verification"],
                self.references[key]
            )

    def test_05_label_distribution(self):

        self.assertEqual(
            recon.distribution(self.rows),
            EXPECTED_COUNTS
        )

        self.assertEqual(
            recon.distribution_by_origin(self.rows),
            EXPECTED_ORIGIN_COUNTS
        )

        self.assertEqual(
            self.manifest["reconciled_label_counts"],
            EXPECTED_COUNTS
        )

        self.assertEqual(
            self.manifest["distribution_by_origin"],
            EXPECTED_ORIGIN_COUNTS
        )

        self.assertEqual(
            self.manifest["binary_label_count"],
            914
        )

        self.assertEqual(
            self.manifest["applicable_label_count"],
            937
        )

        self.assertAlmostEqual(
            self.manifest[
                "binary_label_coverage_percent"
            ],
            914 / 990 * 100,
            places=3
        )

        self.assertAlmostEqual(
            self.manifest[
                "applicable_binary_coverage_percent"
            ],
            914 / 937 * 100,
            places=3
        )

    def test_06_pending_interpretations(self):

        pending = recon.load_json(
            recon.DESTINATION
            / "pending-interpretations.json"
        )

        self.assertEqual(
            pending["status"],
            "PENDING_APPROVAL"
        )

        self.assertEqual(pending["count"], 3)
        self.assertEqual(pending["applied_count"], 0)

        proposals = pending["proposals"]

        self.assertEqual(
            len(proposals),
            3
        )

        self.assertEqual(
            {
                pair(row): row["proposed_label"]
                for row in proposals
            },
            EXPECTED_PENDING
        )

        indexed = {
            pair(row): row
            for row in self.rows
        }

        for proposal in proposals:

            key = pair(proposal)

            self.assertEqual(
                indexed[key]["label"],
                "UNDETERMINED"
            )

            self.assertEqual(
                proposal["approval_status"],
                "PENDING"
            )

            self.assertIs(
                proposal["applied"],
                False
            )

            self.assertIsNone(proposal["approved_by"])
            self.assertIsNone(proposal["approved_at"])

    def test_07_unresolved_label_integrity(self):

        unresolved = recon.load_json(
            recon.DESTINATION
            / "unresolved-labels.json"
        )

        self.assertEqual(
            unresolved["count"],
            23
        )

        rows = unresolved["labels"]

        self.assertEqual(
            rows,
            [
                row for row in self.rows
                if row["label"] == "UNDETERMINED"
            ]
        )

        invalid_syntax = [
            row for row in rows
            if row["case_id"] == "SYN-023"
        ]

        self.assertEqual(
            len(invalid_syntax),
            20
        )

        self.assertEqual(
            {
                pair(row)
                for row in rows
                if row["case_id"] != "SYN-023"
            },
            set(EXPECTED_PENDING)
        )

    def test_08_invalid_annotation_matrix(self):

        source = recon.load_json(
            recon.ANNOTATIONS
        )

        scenarios = {}

        missing = deepcopy(source)
        missing["labels"].pop()
        scenarios["missing_pair"] = missing

        duplicate = deepcopy(source)
        duplicate["labels"][1] = deepcopy(
            duplicate["labels"][0]
        )
        scenarios["duplicate_pair"] = duplicate

        invalid = deepcopy(source)
        invalid["labels"][0]["label"] = "INVALID"
        scenarios["invalid_label"] = invalid

        human = deepcopy(source)
        human["labels"][0][
            "human_review_attested"
        ] = True
        scenarios["human_attribution"] = human

        wrong_hash = deepcopy(source)
        wrong_hash["labels"][0][
            "controller_sha256"
        ] = "0" * 64
        scenarios["source_hash_mismatch"] = wrong_hash

        for name, payload in scenarios.items():

            with self.subTest(scenario=name):

                with patch.object(
                    recon,
                    "load_json",
                    return_value=payload
                ):

                    with self.assertRaises(ValueError):

                        recon.load_audited_labels(
                            self.corpus
                        )

    def test_09_invalid_reference_metadata(self):

        source = recon.load_json(
            recon.LINT_EVIDENCE
        )

        scenarios = {
            "wrong_rule": {
                "rule_id": "LV-R01"
            },
            "incomplete": {
                "status": "INCOMPLETE"
            },
            "tool_error": {
                "tool_errors": 1
            },
            "wrong_image": {
                "docker_image_id": "sha256:" + "0" * 64
            },
            "human_attribution": {
                "human_review_attested": True
            },
            "critic_exposure": {
                "critic_predictions_used": True
            },
            "frozen": {
                "corpus_frozen": True
            }
        }

        for name, updates in scenarios.items():

            with self.subTest(scenario=name):

                payload = deepcopy(source)

                payload.update(updates)

                with self.assertRaises(ValueError):

                    recon.validate_reference_metadata(
                        payload,
                        "LV-S01",
                        self.source_hashes
                    )

    def test_10_invalid_reference_results(self):

        source = recon.load_json(
            recon.LINT_EVIDENCE
        )

        scenarios = {}

        missing = deepcopy(source)
        missing["results"].pop()
        scenarios["missing_result"] = missing

        duplicate = deepcopy(source)
        duplicate["results"][1] = deepcopy(
            duplicate["results"][0]
        )
        scenarios["duplicate_result"] = duplicate

        incorrect = deepcopy(source)
        incorrect["results"][0][
            "proposed_label"
        ] = "VIOLATED"
        scenarios["incorrect_classification"] = incorrect

        previous = deepcopy(source)
        previous["results"][0][
            "previous_label"
        ] = "VIOLATED"
        scenarios["incorrect_previous_label"] = previous

        source_hash = deepcopy(source)
        source_hash["results"][0][
            "controller_sha256"
        ] = "0" * 64
        scenarios["incorrect_source_hash"] = source_hash

        for name, payload in scenarios.items():

            with self.subTest(scenario=name):

                with self.assertRaises(ValueError):

                    recon.validate_reference_results(
                        payload,
                        self.indexed,
                        self.filenames,
                        recon.EXPECTED_LINT_SHA256,
                        recon.LINT_EVIDENCE.name
                    )

    def test_11_reference_checksum_mismatch(self):

        for evidence_path in (
            recon.LINT_EVIDENCE,
            recon.PINT_EVIDENCE
        ):

            with self.subTest(
                evidence=evidence_path.name
            ):

                hashes = dict(self.source_hashes)

                hashes[evidence_path] = "0" * 64

                with self.assertRaises(ValueError):

                    recon.load_reference_results(
                        self.indexed,
                        self.filenames,
                        hashes
                    )

    def test_12_methodology_and_overwrite_protection(self):

        for payload in (
            self.reconciled,
            self.manifest
        ):

            self.assertEqual(
                payload["status"],
                "RECONCILED_EXPLORATORY_ONLY"
            )

            self.assertEqual(
                payload["methodology_approval"],
                "PENDING"
            )

            self.assertEqual(
                payload["interpretation_approval"],
                "PENDING"
            )

            self.assertEqual(
                payload["human_reviewed_pairs"],
                0
            )

            for field in (
                "human_review_attested",
                "independent_blind_annotation",
                "independent_accuracy_evidence",
                "protocol_compatible_as_final_ground_truth",
                "ground_truth_finalized",
                "frozen",
                "held_out",
                "candidate_execution",
                "critic_predictions_used"
            ):

                self.assertIs(
                    payload[field],
                    False,
                    field
                )

        self.assertEqual(
            self.manifest["reference_verified_pairs"],
            89
        )

        self.assertEqual(
            self.manifest["reference_excluded_pairs"],
            1
        )

        self.assertEqual(
            self.manifest["changed_labels"],
            75
        )

        self.assertEqual(
            self.manifest["unchanged_labels"],
            915
        )

        self.assertEqual(
            self.manifest["applied_interpretations"],
            0
        )

        self.assertIs(
            self.corpus["frozen"],
            False
        )

        with patch.object(
            recon,
            "get_source_hashes"
        ) as source_check:

            with self.assertRaisesRegex(
                ValueError,
                "already exist"
            ):

                recon.reconcile()

            source_check.assert_not_called()


if __name__ == "__main__":

    unittest.main(verbosity=2)
