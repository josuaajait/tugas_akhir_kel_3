
from collections import Counter
from copy import deepcopy
import json
import unittest

from feedback_budget import (
    prioritize_groups,
    payload_size,
    make_payload,
    build_budget_feedback
)

from feedback_v2 import (
    group_findings,
    normalize_findings
)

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


class FeedbackBudgetTests(unittest.TestCase):

    def test_01_payload_serialization(self):

        payload = {
            "message": "Validasi café",
            "findings": []
        }

        expected = len(
            json.dumps(
                payload,
                ensure_ascii=False,
                indent=2
            ).encode("utf-8")
        )

        self.assertEqual(
            payload_size(payload),
            expected
        )

    def test_02_priority_order(self):

        findings = [
            make_pint("F-01", "ordered_imports"),
            make_finding("F-02"),
            make_dynamic("F-03", "update_label"),
            make_finding(
                "F-04",
                check="LV-S02"
            ),
            make_finding(
                "F-05",
                check="LV-S01"
            ),
            make_finding(
                "F-06",
                source="format",
                check=None
            )
        ]

        groups = group_findings(findings)

        ordered = prioritize_groups(groups)

        self.assertEqual(
            [
                group["category"]
                for group in ordered
            ],
            [
                "format",
                "syntax",
                "structure",
                "dynamic",
                "laravel",
                "pint"
            ]
        )

    def test_03_category_representation(self):

        findings = [
            make_finding("F-01", check="LV-E01"),
            make_finding("F-02", check="LV-V02"),
            make_pint("F-03", "ordered_imports")
        ]

        result = build_budget_feedback(
            findings,
            0,
            max_groups=2
        )

        audit = result["audit"]

        self.assertEqual(
            audit["included_ids"],
            ["F-01", "F-03"]
        )

        self.assertEqual(
            audit["omitted_ids"],
            ["F-02"]
        )

        self.assertEqual(
            audit["omission_reasons"],
            {"GROUP_LIMIT": 1}
        )

    def test_04_group_limit(self):

        findings = [
            make_finding("F-01"),
            make_finding("F-02"),
            make_dynamic("F-03", "update_label")
        ]

        result = build_budget_feedback(
            findings,
            0,
            max_groups=1
        )

        audit = result["audit"]

        self.assertEqual(
            audit["included_groups"],
            1
        )

        self.assertEqual(
            audit["included_ids"],
            ["F-03"]
        )

        self.assertEqual(
            set(audit["omitted_ids"]),
            {"F-01", "F-02"}
        )

        self.assertTrue(
            audit["group_limit_compliant"]
        )

    def test_05_exact_byte_budget(self):

        findings = [
            make_finding("F-01")
        ]

        unlimited = build_budget_feedback(
            findings,
            0
        )

        exact_size = payload_size(
            unlimited["payload"]
        )

        result = build_budget_feedback(
            findings,
            0,
            max_bytes=exact_size
        )

        self.assertEqual(
            result["audit"]["payload_bytes"],
            exact_size
        )

        self.assertEqual(
            result["audit"]["included_findings"],
            1
        )

        smaller = build_budget_feedback(
            findings,
            0,
            max_bytes=exact_size - 1
        )

        self.assertEqual(
            smaller["audit"]["included_findings"],
            0
        )

        self.assertFalse(
            smaller["audit"]["model_ready"]
        )

    def test_06_atomic_grouping(self):

        findings = [
            make_finding(
                "F-01",
                evidence="A" * 1000
            ),
            make_finding(
                "F-02",
                evidence="B" * 1000
            )
        ]

        groups = group_findings(findings)

        self.assertEqual(len(groups), 1)

        result = build_budget_feedback(
            findings,
            0,
            max_bytes=1200
        )

        audit = result["audit"]

        self.assertEqual(
            audit["included_findings"],
            0
        )

        self.assertEqual(
            set(audit["omitted_ids"]),
            {"F-01", "F-02"}
        )

        self.assertEqual(
            audit["omitted_groups"],
            1
        )

        self.assertEqual(
            audit["omission_reasons"],
            {"BYTE_BUDGET": 1}
        )

    def test_07_budget_smaller_than_envelope(self):

        findings = [
            make_finding("F-01")
        ]

        with self.assertRaisesRegex(
            ValueError,
            "smaller than the feedback envelope"
        ):

            build_budget_feedback(
                findings,
                0,
                max_bytes=1
            )

    def test_08_invalid_configuration(self):

        findings = [
            make_finding("F-01")
        ]

        for field in ("max_groups", "max_bytes"):

            for value in (
                0,
                -1,
                True,
                False,
                1.5,
                "4096"
            ):

                with self.subTest(
                    field=field,
                    value=value
                ):

                    with self.assertRaises(ValueError):

                        build_budget_feedback(
                            findings,
                            0,
                            **{field: value}
                        )

        for iteration in (
            -1,
            True,
            0.5,
            "0"
        ):

            with self.subTest(iteration=iteration):

                with self.assertRaises(ValueError):

                    build_budget_feedback(
                        findings,
                        iteration
                    )

    def test_09_critical_omission_tracking(self):

        findings = [
            make_finding(
                "F-01",
                source="format",
                check=None,
                evidence="X" * 20000
            ),
            make_finding("F-02")
        ]

        result = build_budget_feedback(
            findings,
            0,
            max_bytes=2000
        )

        audit = result["audit"]

        self.assertEqual(
            audit["included_ids"],
            ["F-02"]
        )

        self.assertEqual(
            audit["omitted_critical_ids"],
            ["F-01"]
        )

        self.assertFalse(
            audit["all_critical_findings_included"]
        )

        self.assertEqual(
            audit["omission_reasons"],
            {"BYTE_BUDGET": 1}
        )

    def test_10_empty_input_and_empty_failure(self):

        empty = build_budget_feedback(
            [],
            0,
            max_bytes=4096
        )

        self.assertEqual(
            empty["payload"]["status"],
            "PASS"
        )

        self.assertEqual(
            empty["audit"]["included_findings"],
            0
        )

        self.assertTrue(
            empty["audit"]["model_ready"]
        )

        findings = [
            make_finding(
                "F-01",
                evidence="X" * 10000
            )
        ]

        failed = build_budget_feedback(
            findings,
            0,
            max_bytes=1000
        )

        self.assertEqual(
            failed["payload"]["status"],
            "FAIL"
        )

        self.assertEqual(
            failed["payload"]["findings"],
            []
        )

        self.assertFalse(
            failed["audit"]["model_ready"]
        )

    def test_11_determinism_and_input_integrity(self):

        findings = [
            make_finding("F-01"),
            make_finding("F-02"),
            make_pint("F-03", "ordered_imports"),
            make_dynamic("F-04", "update_stock")
        ]

        snapshot = deepcopy(findings)

        first = build_budget_feedback(
            findings,
            1,
            max_groups=3,
            max_bytes=6144
        )

        second = build_budget_feedback(
            findings,
            1,
            max_groups=3,
            max_bytes=6144
        )

        self.assertEqual(first, second)
        self.assertEqual(findings, snapshot)

        first["payload"]["findings"][0][
            "members"
        ][0]["location"]["method"] = "modified"

        self.assertEqual(findings, snapshot)
        self.assertNotEqual(first, second)

    def test_12_payload_traceability(self):

        findings = [
            make_finding("F-01"),
            make_finding("F-02"),
            make_dynamic("F-03", "update_label"),
            make_dynamic("F-04", "update_stock"),
            make_pint("F-05", "ordered_imports"),
            make_pint("F-06", "single_quote")
        ]

        result = build_budget_feedback(
            findings,
            0
        )

        self.assert_payload_members(
            findings,
            result
        )

        self.assertEqual(
            result["audit"]["included_findings"],
            6
        )

        self.assertEqual(
            result["audit"]["omitted_findings"],
            0
        )

    def assert_payload_members(
        self,
        findings,
        result
    ):

        originals = {
            row["id"]: row
            for row in normalize_findings(findings)
        }

        audit = result["audit"]
        payload = result["payload"]

        observed_ids = []

        for group in payload["findings"]:

            for member in group["members"]:

                finding_id = member["id"]
                original = originals[finding_id]

                observed_ids.append(finding_id)

                self.assertEqual(
                    group["source"],
                    original["source"]
                )

                self.assertEqual(
                    group.get("check"),
                    original["check"]
                )

                self.assertEqual(
                    group["category"],
                    original["category"]
                )

                self.assertEqual(
                    member["location"],
                    original["location"]
                )

                self.assertEqual(
                    group["instructions"][
                        member["instruction_id"]
                    ],
                    original["explanation"]
                )

                recovered_evidence = "".join(
                    group["evidence"][evidence_id]
                    for evidence_id
                    in member["evidence_ids"]
                )

                self.assertEqual(
                    recovered_evidence,
                    original["evidence"]
                )

                doc_id = member.get(
                    "documentation_id"
                )

                documentation = (
                    group["documentation"][doc_id]
                    if doc_id is not None
                    else None
                )

                self.assertEqual(
                    documentation,
                    original["documentation"]
                )

        self.assertEqual(
            observed_ids,
            audit["included_ids"]
        )

        self.assertEqual(
            len(observed_ids),
            len(set(observed_ids))
        )

        self.assertFalse(
            set(observed_ids).intersection(
                audit["omitted_ids"]
            )
        )

        self.assertEqual(
            set(observed_ids)
            | set(audit["omitted_ids"]),
            set(originals)
        )

        self.assertEqual(
            payload["included_findings"],
            len(observed_ids)
        )

        self.assertEqual(
            payload["omitted_findings"],
            len(audit["omitted_ids"])
        )

    def test_13_actual_t1_strategy_replay(self):

        original_hashes = {
            path: sha256(path)
            for path in EVIDENCE.rglob("*")
            if path.is_file()
        }

        events = load_events()

        self.assertEqual(len(events), 10)

        strategies = {
            "G01": (5, None),
            "G02": (None, 4096),
            "G03": (None, 6144),
            "G04": (None, 8192),
            "G05": (None, "baseline"),
            "G06": (None, None)
        }

        expected = {
            "G01": (102, 30, 64022, 11050, 0),
            "G02": (51, 18, 30799, 4019, 0),
            "G03": (73, 24, 44458, 6124, 0),
            "G04": (80, 26, 53718, 7628, 0),
            "G05": (25, 10, 16767, 3789, 3),
            "G06": (108, 31, 66231, 13259, 0)
        }

        evaluations = 0

        for strategy, options in strategies.items():

            max_groups, budget = options

            included = 0
            omitted = 0
            groups = 0
            dynamic = 0
            empty_failures = 0

            sizes = []
            reasons = Counter()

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

                    result = build_budget_feedback(
                        findings,
                        event["iteration"],
                        max_groups=max_groups,
                        max_bytes=max_bytes
                    )

                    audit = result["audit"]

                    self.assertEqual(
                        findings,
                        snapshot
                    )

                    self.assertTrue(
                        audit["byte_budget_compliant"]
                    )

                    self.assertTrue(
                        audit["group_limit_compliant"]
                    )

                    self.assertTrue(
                        audit[
                            "all_critical_findings_included"
                        ]
                    )

                    self.assertEqual(
                        audit["payload_bytes"],
                        payload_size(result["payload"])
                    )

                    if max_bytes is not None:

                        self.assertLessEqual(
                            audit["payload_bytes"],
                            max_bytes
                        )

                    if max_groups is not None:

                        self.assertLessEqual(
                            audit["included_groups"],
                            max_groups
                        )

                    self.assert_payload_members(
                        findings,
                        result
                    )

                    included += audit[
                        "included_findings"
                    ]

                    omitted += audit[
                        "omitted_findings"
                    ]

                    groups += audit[
                        "included_groups"
                    ]

                    dynamic += audit[
                        "category_coverage"
                    ].get(
                        "dynamic",
                        {"included": 0}
                    )["included"]

                    empty_failures += int(
                        not audit["model_ready"]
                    )

                    sizes.append(
                        audit["payload_bytes"]
                    )

                    reasons.update(
                        audit["omission_reasons"]
                    )

                    evaluations += 1

            actual = (
                included,
                groups,
                sum(sizes),
                max(sizes),
                empty_failures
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

            self.assertEqual(dynamic, 14)

            self.assertEqual(
                sum(reasons.values()),
                31 - groups
            )

        self.assertEqual(evaluations, 60)

        current_hashes = {
            path: sha256(path)
            for path in EVIDENCE.rglob("*")
            if path.is_file()
        }

        self.assertEqual(
            original_hashes,
            current_hashes
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
