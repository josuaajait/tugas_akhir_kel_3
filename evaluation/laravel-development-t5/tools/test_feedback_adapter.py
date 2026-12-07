
from collections import Counter
from copy import deepcopy
from unittest.mock import patch
import unittest

import feedback_adapter as adapter

from feedback_budget import (
    build_budget_feedback,
    payload_size
)

from feedback_v2 import normalize_findings

from test_feedback_v2 import (
    make_finding,
    make_dynamic,
    make_pint
)

from audit_feedback_baseline import (
    EVIDENCE,
    load_events,
    sha256
)


class FeedbackAdapterTests(unittest.TestCase):

    def test_01_valid_grouped_feedback(self):

        findings = [
            make_finding("F-01"),
            make_finding("F-02"),
            make_dynamic("F-03", "update_label"),
            make_pint("F-04", "ordered_imports")
        ]

        result = adapter.prepare_revision_feedback(
            findings,
            0
        )

        self.assertEqual(
            result["status"],
            "READY_FOR_PROMPT"
        )

        self.assertEqual(
            result["strategy"],
            "GROUPED"
        )

        self.assertFalse(
            result["fallback_used"]
        )

        self.assertEqual(
            result["assessment"]["included_findings"],
            4
        )

        self.assertEqual(
            result["assessment"]["omitted_findings"],
            0
        )

        self.assertTrue(
            result["assessment"]["valid"]
        )

    def test_02_baseline_fallback_recovery(self):

        findings = [
            make_finding("F-01")
        ]

        baseline = adapter.build_feedback_laravel(
            findings,
            0
        )

        budget = payload_size(baseline)

        grouped = build_budget_feedback(
            findings,
            0
        )

        self.assertGreater(
            payload_size(grouped["payload"]),
            budget
        )

        result = adapter.prepare_revision_feedback(
            findings,
            0,
            max_bytes=budget
        )

        self.assertEqual(
            result["status"],
            "READY_FOR_PROMPT"
        )

        self.assertEqual(
            result["strategy"],
            "BASELINE_FALLBACK"
        )

        self.assertTrue(
            result["fallback_used"]
        )

        self.assertEqual(
            result["payload"],
            baseline
        )

        self.assertLessEqual(
            result["assessment"]["payload_bytes"],
            budget
        )

    def test_03_fallback_reduces_limit(self):

        findings = [
            make_finding(
                "F-01",
                check="LV-E01"
            ),
            make_finding(
                "F-02",
                check="LV-V02",
                evidence="X" * 1000
            )
        ]

        normalized = normalize_findings(
            findings
        )

        baseline = adapter.build_feedback_laravel(
            findings,
            0,
            limit=1
        )

        budget = payload_size(baseline)

        payload, assessment, attempts = (
            adapter.build_baseline_fallback(
                findings,
                normalized,
                0,
                None,
                budget
            )
        )

        self.assertEqual(
            len(attempts),
            2
        )

        self.assertFalse(
            attempts[0]["valid"]
        )

        self.assertIn(
            "BYTE_BUDGET_EXCEEDED",
            attempts[0]["rejection_reasons"]
        )

        self.assertTrue(
            assessment["valid"]
        )

        self.assertEqual(
            assessment["fallback_limit"],
            1
        )

        self.assertEqual(payload, baseline)

        self.assertEqual(
            assessment["included_ids"],
            ["F-01"]
        )

    def test_04_critical_findings_protection(self):

        findings = [
            make_finding(
                "F-01",
                source="format",
                check=None,
                evidence="X" * 20000
            ),
            make_finding("F-02")
        ]

        result = adapter.prepare_revision_feedback(
            findings,
            0,
            max_bytes=2000
        )

        self.assertEqual(
            result["status"],
            "BLOCKED"
        )

        self.assertEqual(
            result["reason"],
            "NO_FEEDBACK_SATISFIES_CONSTRAINTS"
        )

        self.assertIsNone(
            result["payload"]
        )

        self.assertIn(
            "CRITICAL_FINDINGS_OMITTED",
            result["grouped_assessment"][
                "rejection_reasons"
            ]
        )

        self.assertEqual(
            result["grouped_assessment"][
                "omitted_critical_ids"
            ],
            ["F-01"]
        )

        self.assertTrue(
            all(
                not attempt["valid"]
                for attempt in result["fallback_attempts"]
            )
        )

    def test_05_critical_group_limit_conflict(self):

        findings = [
            make_finding(
                "F-01",
                source="format",
                check=None
            ),
            make_finding(
                "F-02",
                check="LV-S01"
            )
        ]

        result = adapter.prepare_revision_feedback(
            findings,
            0,
            max_groups=1
        )

        self.assertEqual(
            result["status"],
            "BLOCKED"
        )

        self.assertIsNone(
            result["payload"]
        )

        self.assertFalse(
            result["grouped_assessment"]["valid"]
        )

        self.assertIn(
            "CRITICAL_FINDINGS_OMITTED",
            result["grouped_assessment"][
                "rejection_reasons"
            ]
        )

    def test_06_insufficient_budget(self):

        findings = [
            make_finding("F-01")
        ]

        result = adapter.prepare_revision_feedback(
            findings,
            0,
            max_bytes=1
        )

        self.assertEqual(
            result["status"],
            "BLOCKED"
        )

        self.assertIsNone(
            result["payload"]
        )

        self.assertIn(
            "GROUPED_ENVELOPE_EXCEEDS_BUDGET",
            result["grouped_assessment"][
                "rejection_reasons"
            ]
        )

        self.assertFalse(
            result["fallback_used"]
        )

    def test_07_no_actionable_findings(self):

        result = adapter.prepare_revision_feedback(
            [],
            0
        )

        self.assertEqual(
            result["status"],
            "BLOCKED"
        )

        self.assertEqual(
            result["reason"],
            "NO_ACTIONABLE_FINDINGS"
        )

        self.assertIsNone(
            result["payload"]
        )

    def test_08_terminal_loop_statuses(self):

        findings = [
            make_finding("F-01")
        ]

        for status in (
            "LOLOS",
            "BELUM LOLOS",
            "ERROR"
        ):

            with self.subTest(status=status):

                with patch.object(
                    adapter,
                    "build_budget_feedback"
                ) as builder:

                    result = (
                        adapter.prepare_revision_feedback(
                            findings,
                            0,
                            loop_status=status
                        )
                    )

                    self.assertEqual(
                        result["status"],
                        "SKIPPED"
                    )

                    self.assertEqual(
                        result["reason"],
                        "TERMINAL_LOOP_STATUS"
                    )

                    self.assertIsNone(
                        result["payload"]
                    )

                    builder.assert_not_called()

    def test_09_maximum_revision_protection(self):

        findings = [
            make_finding("F-01")
        ]

        for limit in range(4):

            with self.subTest(limit=limit):

                with patch.object(
                    adapter,
                    "build_budget_feedback"
                ) as builder:

                    result = (
                        adapter.prepare_revision_feedback(
                            findings,
                            limit,
                            max_revisions=limit
                        )
                    )

                    self.assertEqual(
                        result["status"],
                        "SKIPPED"
                    )

                    self.assertEqual(
                        result["reason"],
                        "MAX_REVISIONS"
                    )

                    self.assertIsNone(
                        result["payload"]
                    )

                    builder.assert_not_called()

    def test_10_invalid_configuration(self):

        findings = [
            make_finding("F-01")
        ]

        scenarios = [
            {"max_revisions": -1},
            {"max_revisions": 4},
            {"max_revisions": True},
            {"max_revisions": 1.5},
            {"loop_status": "UNKNOWN"},
            {"max_groups": 0},
            {"max_groups": True},
            {"max_bytes": -1},
            {"max_bytes": "4096"}
        ]

        for options in scenarios:

            with self.subTest(options=options):

                with self.assertRaises(ValueError):

                    adapter.prepare_revision_feedback(
                        findings,
                        0,
                        **options
                    )

        for iteration in (-1, 4, True, "0"):

            with self.subTest(iteration=iteration):

                with self.assertRaises(ValueError):

                    adapter.prepare_revision_feedback(
                        findings,
                        iteration
                    )

    def test_11_invalid_finding_ids(self):

        findings = [
            make_finding("F-01"),
            make_finding("F-01")
        ]

        with self.assertRaisesRegex(
            ValueError,
            "Duplicate finding ID"
        ):

            adapter.prepare_revision_feedback(
                findings,
                0
            )

    def test_12_determinism_and_input_integrity(self):

        findings = [
            make_finding("F-01"),
            make_finding("F-02"),
            make_dynamic("F-03", "update_stock"),
            make_pint("F-04", "ordered_imports")
        ]

        original = deepcopy(findings)

        first = adapter.prepare_revision_feedback(
            findings,
            1,
            max_groups=5,
            max_bytes=6144
        )

        second = adapter.prepare_revision_feedback(
            findings,
            1,
            max_groups=5,
            max_bytes=6144
        )

        self.assertEqual(first, second)

        self.assertEqual(findings, original)

        self.assertEqual(
            first["status"],
            "READY_FOR_PROMPT"
        )

        first["payload"]["findings"][0][
            "members"
        ][0]["location"]["method"] = "modified"

        self.assertEqual(findings, original)

        self.assertNotEqual(first, second)

    def test_13_actual_t1_adapter_replay(self):

        original_hashes = {
            path: sha256(path)
            for path in EVIDENCE.rglob("*")
            if path.is_file()
        }

        events = load_events()

        self.assertEqual(
            len(events),
            10
        )

        strategies = {
            "G01": (5, None),
            "G02": (None, 4096),
            "G03": (None, 6144),
            "G04": (None, 8192),
            "G05": (None, "baseline"),
            "G06": (None, None)
        }

        # Included, omitted, total bytes,
        # maximum bytes, fallback count.
        expected = {
            "G01": (102, 6, 64022, 11050, 0),
            "G02": (51, 57, 30799, 4019, 0),
            "G03": (73, 35, 44458, 6124, 0),
            "G04": (80, 28, 53718, 7628, 0),
            "G05": (31, 77, 22145, 3789, 3),
            "G06": (108, 0, 66231, 13259, 0)
        }

        expected_fallback_events = {
            ("books", 1),
            ("books", 2),
            ("notes", 2)
        }

        evaluations = 0
        total_fallbacks = 0

        for strategy, options in strategies.items():

            max_groups, budget = options

            included = 0
            omitted = 0
            dynamic_included = 0

            sizes = []
            fallback_events = set()

            selected_mechanisms = Counter()

            for event in events:

                with self.subTest(
                    strategy=strategy,
                    resource=event["resource"],
                    iteration=event["iteration"]
                ):

                    max_bytes = (
                        payload_size(event["feedback"])
                        if budget == "baseline"
                        else budget
                    )

                    findings = event["findings"]

                    snapshot = deepcopy(findings)

                    result = (
                        adapter.prepare_revision_feedback(
                            findings,
                            event["iteration"],
                            max_groups=max_groups,
                            max_bytes=max_bytes
                        )
                    )

                    self.assertEqual(
                        result["status"],
                        "READY_FOR_PROMPT"
                    )

                    self.assertEqual(
                        findings,
                        snapshot
                    )

                    assessment = result["assessment"]

                    self.assertTrue(
                        assessment["valid"]
                    )

                    self.assertEqual(
                        assessment["omitted_critical_ids"],
                        []
                    )

                    self.assertEqual(
                        assessment["rejection_reasons"],
                        []
                    )

                    self.assertIs(
                        result["token_budget_verified"],
                        False
                    )

                    self.assertIs(
                        result["production_integration"],
                        False
                    )

                    self.assertEqual(
                        assessment["payload_bytes"],
                        payload_size(result["payload"])
                    )

                    actual_ids = (
                        adapter.selected_finding_ids(
                            result["payload"],
                            result["strategy"]
                        )
                    )

                    self.assertEqual(
                        actual_ids,
                        assessment["included_ids"]
                    )

                    included_ids = set(actual_ids)

                    omitted_ids = set(
                        assessment["omitted_ids"]
                    )

                    original_ids = {
                        finding["id"]
                        for finding in findings
                    }

                    self.assertEqual(
                        len(actual_ids),
                        len(included_ids)
                    )

                    self.assertFalse(
                        included_ids & omitted_ids
                    )

                    self.assertEqual(
                        included_ids | omitted_ids,
                        original_ids
                    )

                    if max_bytes is not None:

                        self.assertLessEqual(
                            assessment["payload_bytes"],
                            max_bytes
                        )

                    if max_groups is not None:

                        self.assertLessEqual(
                            assessment["feedback_units"],
                            max_groups
                        )

                    if result["fallback_used"]:

                        fallback_events.add((
                            event["resource"],
                            event["iteration"]
                        ))

                        self.assertEqual(
                            result["strategy"],
                            "BASELINE_FALLBACK"
                        )

                        self.assertEqual(
                            result["payload"],
                            event["feedback"]
                        )

                        self.assertFalse(
                            result["grouped_assessment"][
                                "valid"
                            ]
                        )

                        total_fallbacks += 1

                    else:

                        self.assertEqual(
                            result["strategy"],
                            "GROUPED"
                        )

                    selected_mechanisms[
                        result["strategy"]
                    ] += 1

                    included += assessment[
                        "included_findings"
                    ]

                    omitted += assessment[
                        "omitted_findings"
                    ]

                    dynamic_included += sum(
                        finding["source"] == "dynamic"
                        and finding["id"] in included_ids
                        for finding in findings
                    )

                    sizes.append(
                        assessment["payload_bytes"]
                    )

                    evaluations += 1

            actual = (
                included,
                omitted,
                sum(sizes),
                max(sizes),
                len(fallback_events)
            )

            self.assertEqual(
                actual,
                expected[strategy],
                strategy
            )

            self.assertEqual(
                included + omitted,
                108
            )

            self.assertEqual(
                dynamic_included,
                14
            )

            if strategy == "G05":

                self.assertEqual(
                    fallback_events,
                    expected_fallback_events
                )

                self.assertEqual(
                    dict(selected_mechanisms),
                    {
                        "GROUPED": 7,
                        "BASELINE_FALLBACK": 3
                    }
                )

            else:

                self.assertEqual(
                    fallback_events,
                    set()
                )

                self.assertEqual(
                    dict(selected_mechanisms),
                    {"GROUPED": 10}
                )

        self.assertEqual(
            evaluations,
            60
        )

        self.assertEqual(
            total_fallbacks,
            3
        )

        current_hashes = {
            path: sha256(path)
            for path in EVIDENCE.rglob("*")
            if path.is_file()
        }

        self.assertEqual(
            current_hashes,
            original_hashes
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
