
from copy import deepcopy
import unittest

from feedback_v2 import (
    normalize_findings,
    classify_category,
    parameterized_dynamic_pattern,
    group_findings,
    expand_groups,
    validate_grouping,
    grouping_statistics,
    serialized_size
)

from audit_feedback_baseline import (
    EVIDENCE,
    load_events,
    sha256
)


def make_finding(
    finding_id="F-01",
    source="laravel",
    check="LV-E01",
    location=None,
    explanation="Use findOrFail().",
    evidence="No findOrFail() call.",
    documentation="https://example.com/rule"
):

    return {
        "id": finding_id,
        "source": source,
        "check": check,
        "location": (
            location
            if location is not None
            else {"method": "show", "line": 20}
        ),
        "explanation": explanation,
        "evidence": evidence,
        "documentation": documentation
    }


def make_dynamic(
    finding_id,
    dataset,
    method="update",
    test="test_required_field_rejection",
    body="Expected response status code [422] but received 200."
):

    header = (
        f"Tests\\Feature\\ResourceContractTest::{test}"
        f' with data set "{dataset}"'
    )

    return make_finding(
        finding_id=finding_id,
        source="dynamic",
        check=None,
        location={"method": method},
        explanation=(
            f'{test} failed with data set "{dataset}".'
        ),
        evidence=header + "\n" + body,
        documentation=None
    )


def make_pint(
    finding_id,
    fixer,
    diff="--- original\n+++ formatted\n",
    controller="ProductController"
):

    return make_finding(
        finding_id=finding_id,
        source="laravel",
        check="LV-G01",
        location={
            "class": controller,
            "pint_rule": fixer
        },
        explanation=f"Apply Pint fixer: {fixer}",
        evidence=diff,
        documentation="https://laravel.com/docs/12.x/pint#presets"
    )


def index_findings(findings):

    return {
        row["id"]: row
        for row in findings
    }


class FeedbackV2Tests(unittest.TestCase):

    def test_01_normalization(self):

        finding = make_finding()

        normalized = normalize_findings(
            [finding]
        )

        self.assertEqual(len(normalized), 1)

        self.assertEqual(
            normalized[0]["id"],
            "F-01"
        )

        self.assertEqual(
            normalized[0]["category"],
            "laravel"
        )

        self.assertEqual(
            normalized[0]["location"],
            finding["location"]
        )

        self.assertIsNot(
            normalized[0]["location"],
            finding["location"]
        )

    def test_02_invalid_input_rejection(self):

        scenarios = [
            None,
            {},
            [None],
            [make_finding(finding_id="")],
            [make_finding(source="")],
            [make_finding(check=123)],
            [make_finding(explanation="")],
            [make_finding(evidence=123)],
            [make_finding(location="invalid")],
            [make_finding(documentation=123)]
        ]

        missing_id = make_finding()

        missing_id.pop("id")

        scenarios.append([missing_id])

        for payload in scenarios:

            with self.subTest(payload=payload):

                with self.assertRaises(ValueError):

                    normalize_findings(payload)

    def test_03_duplicate_finding_ids(self):

        findings = [
            make_finding("F-01"),
            make_finding("F-01")
        ]

        with self.assertRaisesRegex(
            ValueError,
            "Duplicate finding ID"
        ):

            group_findings(findings)

    def test_04_category_classification(self):

        scenarios = [
            ("format", None, "format"),
            ("static", "syntax", "syntax"),
            ("laravel", "LV-S01", "syntax"),
            ("laravel", "LV-S02", "structure"),
            ("laravel", "LV-S07", "structure"),
            ("static", "unknown", "structure"),
            ("dynamic", None, "dynamic"),
            ("laravel", "LV-E01", "laravel"),
            ("laravel", "LV-G05", "laravel"),
            ("laravel", "LV-G01", "pint"),
            ("unknown", None, "other"),
            ("laravel", "LV-UNKNOWN", "other")
        ]

        for source, check, expected in scenarios:

            with self.subTest(
                source=source,
                check=check
            ):

                finding = make_finding(
                    source=source,
                    check=check
                )

                self.assertEqual(
                    classify_category(finding),
                    expected
                )

    def test_05_laravel_rule_grouping(self):

        findings = [
            make_finding(
                "F-01",
                location={
                    "method": "show",
                    "line": 20
                }
            ),
            make_finding(
                "F-02",
                location={
                    "method": "update",
                    "line": 40
                }
            ),
            make_finding(
                "F-03",
                location={
                    "method": "destroy",
                    "line": 60
                }
            )
        ]

        groups = group_findings(findings)

        self.assertEqual(len(groups), 1)

        group = groups[0]

        self.assertEqual(
            group["grouping_type"],
            "laravel_rule"
        )

        self.assertEqual(
            group["source_ids"],
            ["F-01", "F-02", "F-03"]
        )

        self.assertEqual(
            group["finding_count"],
            3
        )

        self.assertEqual(
            len(group["instructions"]),
            1
        )

        self.assertEqual(
            len(group["evidence"]),
            1
        )

        self.assertEqual(
            len(group["members"]),
            3
        )

    def test_06_distinct_laravel_rules(self):

        findings = [
            make_finding("F-01"),
            make_finding(
                "F-02",
                check="LV-E02"
            ),
            make_finding(
                "F-03",
                explanation="Different repair instruction."
            ),
            make_finding(
                "F-04",
                documentation="https://example.com/other"
            )
        ]

        groups = group_findings(findings)

        self.assertEqual(len(groups), 4)

    def test_07_parameterized_dynamic_grouping(self):

        findings = [
            make_dynamic("F-01", "update_label"),
            make_dynamic("F-02", "update_stock"),
            make_dynamic("F-03", "update_warehouse_code"),
            make_dynamic("F-04", "update_reorder_level")
        ]

        normalized = normalize_findings(findings)

        pattern = parameterized_dynamic_pattern(
            normalized[0]
        )

        self.assertEqual(
            pattern["dataset"],
            "update_label"
        )

        groups = group_findings(findings)

        self.assertEqual(len(groups), 1)

        group = groups[0]

        self.assertEqual(
            group["grouping_type"],
            "dynamic_parameterized"
        )

        self.assertEqual(
            group["finding_count"],
            4
        )

        self.assertEqual(
            len(group["evidence"]),
            5
        )

        self.assertEqual(
            len(group["instructions"]),
            4
        )

        self.assertEqual(
            index_findings(expand_groups(groups)),
            index_findings(normalized)
        )

    def test_08_distinct_dynamic_failures(self):

        findings = [
            make_dynamic(
                "F-01",
                "update_label"
            ),
            make_dynamic(
                "F-02",
                "update_stock",
                body="Expected 422 but received 500."
            ),
            make_dynamic(
                "F-03",
                "store_label",
                method="store"
            ),
            make_dynamic(
                "F-04",
                "update_stock",
                test="test_update_changes_only_target"
            ),
            make_finding(
                "F-05",
                source="dynamic",
                check=None,
                evidence="Non-parameterized test failure."
            )
        ]

        groups = group_findings(findings)

        self.assertEqual(
            len(groups),
            5
        )

    def test_09_pint_shared_diff(self):

        findings = [
            make_pint(
                "F-01",
                "ordered_imports"
            ),
            make_pint(
                "F-02",
                "single_quote"
            ),
            make_pint(
                "F-03",
                "single_blank_line_at_eof"
            )
        ]

        groups = group_findings(findings)

        self.assertEqual(len(groups), 1)

        group = groups[0]

        self.assertEqual(
            group["grouping_type"],
            "pint_shared_diff"
        )

        self.assertEqual(
            group["finding_count"],
            3
        )

        self.assertEqual(
            len(group["evidence"]),
            1
        )

        self.assertEqual(
            len(group["instructions"]),
            3
        )

        fixers = {
            member["location"]["pint_rule"]
            for member in group["members"]
        }

        self.assertEqual(
            fixers,
            {
                "ordered_imports",
                "single_quote",
                "single_blank_line_at_eof"
            }
        )

    def test_10_distinct_pint_diffs(self):

        findings = [
            make_pint(
                "F-01",
                "ordered_imports"
            ),
            make_pint(
                "F-02",
                "single_quote",
                diff="Different diff."
            ),
            make_pint(
                "F-03",
                "single_quote",
                controller="BookController"
            )
        ]

        groups = group_findings(findings)

        self.assertEqual(
            len(groups),
            3
        )

    def test_11_individual_critical_findings(self):

        findings = []

        categories = [
            ("format", None),
            ("laravel", "LV-S01"),
            ("laravel", "LV-S02"),
            ("unknown", None)
        ]

        for index, (source, check) in enumerate(
            categories
        ):

            findings.extend([
                make_finding(
                    f"F-{index}-A",
                    source=source,
                    check=check
                ),
                make_finding(
                    f"F-{index}-B",
                    source=source,
                    check=check
                )
            ])

        groups = group_findings(findings)

        self.assertEqual(
            len(groups),
            len(findings)
        )

        self.assertTrue(
            all(
                group["grouping_type"]
                == "individual"
                for group in groups
            )
        )

    def test_12_lossless_reconstruction(self):

        findings = [
            make_finding("F-01"),
            make_finding(
                "F-02",
                location={
                    "method": "update",
                    "line": 50
                }
            ),
            make_dynamic(
                "F-03",
                "update_label"
            ),
            make_dynamic(
                "F-04",
                "update_stock"
            ),
            make_pint(
                "F-05",
                "ordered_imports"
            ),
            make_pint(
                "F-06",
                "single_quote"
            )
        ]

        normalized = normalize_findings(findings)

        groups = group_findings(findings)

        reconstructed = expand_groups(groups)

        self.assertEqual(
            index_findings(reconstructed),
            index_findings(normalized)
        )

        damaged = deepcopy(groups)

        damaged[0]["evidence"][0]["text"] = (
            "Modified evidence."
        )

        with self.assertRaisesRegex(
            ValueError,
            "cannot be reconstructed"
        ):

            validate_grouping(
                normalized,
                damaged
            )

    def test_13_determinism_and_input_integrity(self):

        findings = [
            make_finding("F-01"),
            make_finding("F-02"),
            make_pint(
                "F-03",
                "ordered_imports"
            )
        ]

        original = deepcopy(findings)

        first = group_findings(findings)

        second = group_findings(findings)

        self.assertEqual(
            first,
            second
        )

        self.assertEqual(
            findings,
            original
        )

        first[0]["members"][0]["location"][
            "line"
        ] = 999

        self.assertEqual(
            findings,
            original
        )

        self.assertNotEqual(
            first,
            second
        )

    def test_14_empty_findings_and_utf8(self):

        groups = group_findings([])

        self.assertEqual(
            groups,
            []
        )

        stats = grouping_statistics(
            [],
            groups
        )

        self.assertEqual(
            stats["finding_count"],
            0
        )

        self.assertEqual(
            stats["group_count"],
            0
        )

        self.assertEqual(
            stats["group_reduction_percent"],
            0.0
        )

        self.assertEqual(
            stats["evidence_reduction_percent"],
            0.0
        )

        self.assertEqual(
            serialized_size("é"),
            4
        )

    def test_15_actual_t1_replay(self):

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

        expected_group_counts = {
            ("products", 0): 4,
            ("products", 1): 5,
            ("products", 2): 4,
            ("books", 0): 3,
            ("books", 1): 1,
            ("books", 2): 1,
            ("inventory_items", 0): 6,
            ("notes", 0): 4,
            ("notes", 1): 2,
            ("notes", 2): 1
        }

        total_findings = 0
        total_groups = 0
        total_represented = 0

        original_evidence_bytes = 0
        grouped_evidence_bytes = 0

        seen_events = set()

        for event in events:

            event_key = (
                event["resource"],
                event["iteration"]
            )

            self.assertNotIn(
                event_key,
                seen_events
            )

            seen_events.add(event_key)

            with self.subTest(event=event_key):

                findings = event["findings"]

                snapshot = deepcopy(findings)

                groups = group_findings(findings)

                stats = grouping_statistics(
                    findings,
                    groups
                )

                self.assertEqual(
                    len(groups),
                    expected_group_counts[event_key]
                )

                self.assertEqual(
                    stats["represented_findings"],
                    len(findings)
                )

                self.assertEqual(
                    groups,
                    group_findings(findings)
                )

                self.assertEqual(
                    findings,
                    snapshot
                )

                self.assertEqual(
                    index_findings(
                        expand_groups(groups)
                    ),
                    index_findings(
                        normalize_findings(findings)
                    )
                )

                total_findings += (
                    stats["finding_count"]
                )

                total_groups += (
                    stats["group_count"]
                )

                total_represented += (
                    stats["represented_findings"]
                )

                original_evidence_bytes += (
                    stats["original_evidence_bytes"]
                )

                grouped_evidence_bytes += (
                    stats["grouped_evidence_bytes"]
                )

        self.assertEqual(
            seen_events,
            set(expected_group_counts)
        )

        self.assertEqual(
            total_findings,
            108
        )

        self.assertEqual(
            total_groups,
            31
        )

        self.assertEqual(
            total_represented,
            108
        )

        self.assertEqual(
            original_evidence_bytes,
            36668
        )

        self.assertEqual(
            grouped_evidence_bytes,
            13063
        )

        self.assertEqual(
            original_evidence_bytes
            - grouped_evidence_bytes,
            23605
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
