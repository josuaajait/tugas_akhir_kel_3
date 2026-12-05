
from collections import Counter
import base64
import json
import unittest

from verify_reference_pint import (
    ROOT,
    IMPORTED,
    LINT_EVIDENCE,
    PINT_EVIDENCE,
    EXPECTED_IMAGE_ID,
    EXPECTED_LINT_SHA256,
    EXPECTED_PINT_VERSION,
    PINT_ARGUMENTS,
    classify_pint,
    parse_batch_results,
    load_reference_inputs,
    get_expected_filenames,
    load_json,
    sha256
)


EXPECTED_EVIDENCE_SHA256 = (
    "52cb15db0c8b0e922b17f99995ddb3b7a"
    "b2d8a8247b16c1c90c74470632ae1ea"
)

EXPECTED_FILENAME = "ProductController.php"


def encode_output(value):

    return base64.b64encode(
        value.encode("utf-8")
    ).decode("ascii")


def make_version(version="Pint 1.32.3"):

    return (
        "T3_PINT_VERSION|"
        + encode_output(version)
    )


def make_batch_entry(
    case_id,
    exit_code=0,
    stdout='{"files":[]}',
    stderr=""
):

    return "|".join([
        "T3_PINT_RESULT",
        case_id,
        str(exit_code),
        encode_output(stdout),
        encode_output(stderr)
    ])


def make_failed_report(
    filename=EXPECTED_FILENAME,
    fixers=None
):

    if fixers is None:

        fixers = ["ordered_imports"]

    return json.dumps({
        "files": [
            {
                "name": filename,
                "appliedFixers": fixers,
                "diff": "Example formatting diff"
            }
        ]
    })


class ReferencePintTests(unittest.TestCase):

    def test_01_valid_batch(self):

        output = "\n".join([
            make_version(),
            make_batch_entry("SYN-001"),
            make_batch_entry(
                "SYN-002",
                1,
                make_failed_report()
            )
        ])

        results, version = parse_batch_results(
            output,
            {"SYN-001", "SYN-002"}
        )

        self.assertEqual(
            version,
            "Pint 1.32.3"
        )

        self.assertEqual(
            len(results),
            2
        )

        self.assertEqual(
            results["SYN-001"]["exit_code"],
            0
        )

        self.assertEqual(
            results["SYN-002"]["exit_code"],
            1
        )

    def test_02_missing_case(self):

        output = "\n".join([
            make_version(),
            make_batch_entry("SYN-001")
        ])

        with self.assertRaises(ValueError):

            parse_batch_results(
                output,
                {"SYN-001", "SYN-002"}
            )

    def test_03_duplicate_case(self):

        output = "\n".join([
            make_version(),
            make_batch_entry("SYN-001"),
            make_batch_entry("SYN-001")
        ])

        with self.assertRaises(ValueError):

            parse_batch_results(
                output,
                {"SYN-001"}
            )

    def test_04_unexpected_case(self):

        output = "\n".join([
            make_version(),
            make_batch_entry("UNKNOWN-001")
        ])

        with self.assertRaises(ValueError):

            parse_batch_results(
                output,
                {"SYN-001"}
            )

    def test_05_invalid_batch_marker(self):

        scenarios = [
            "T3_PINT_RESULT|SYN-001|0",
            "T3_PINT_RESULT|SYN-001|invalid|e30=|",
            "T3_PINT_RESULT|SYN-001|0|%%%|",
            "Unexpected Docker output"
        ]

        for marker in scenarios:

            with self.subTest(marker=marker):

                output = "\n".join([
                    make_version(),
                    marker
                ])

                with self.assertRaises(ValueError):

                    parse_batch_results(
                        output,
                        {"SYN-001"}
                    )

    def test_06_invalid_pint_version(self):

        scenarios = [
            [
                make_batch_entry("SYN-001")
            ],
            [
                make_version("Pint 1.31.0"),
                make_batch_entry("SYN-001")
            ],
            [
                make_version(),
                make_version(),
                make_batch_entry("SYN-001")
            ]
        ]

        for lines in scenarios:

            with self.subTest(lines=lines):

                with self.assertRaises(ValueError):

                    parse_batch_results(
                        "\n".join(lines),
                        {"SYN-001"}
                    )

    def test_07_compliant_classification(self):

        result = classify_pint(
            0,
            '{"files":[]}',
            EXPECTED_FILENAME
        )

        self.assertEqual(
            result["proposed_label"],
            "COMPLIANT"
        )

        self.assertEqual(
            result["reference_status"],
            "PASSED_STYLE"
        )

        self.assertEqual(
            result["fixers"],
            []
        )

    def test_08_violated_classification(self):

        report = make_failed_report(
            filename=(
                "/input/SYN-001/"
                + EXPECTED_FILENAME
            ),
            fixers=[
                "ordered_imports",
                "single_quote",
                "ordered_imports"
            ]
        )

        result = classify_pint(
            1,
            report,
            EXPECTED_FILENAME
        )

        self.assertEqual(
            result["proposed_label"],
            "VIOLATED"
        )

        self.assertEqual(
            result["reference_status"],
            "FAILED_STYLE"
        )

        self.assertEqual(
            result["fixers"],
            [
                "ordered_imports",
                "single_quote"
            ]
        )

    def test_09_tool_error_classification(self):

        scenarios = [
            (125, ""),
            (126, ""),
            (127, ""),
            (255, ""),
            (0, "Not valid JSON"),
            (0, "[]"),
            (0, "{}"),
            (1, '{"files":[]}'),
            (0, make_failed_report()),
            (
                0,
                '{"files":[],"errors":["Failure"]}'
            ),
            (
                1,
                make_failed_report(
                    filename="WrongController.php"
                )
            ),
            (
                1,
                make_failed_report(fixers=[])
            ),
            (
                1,
                make_failed_report(
                    fixers=["invalid fixer!"]
                )
            )
        ]

        for exit_code, report in scenarios:

            with self.subTest(
                exit_code=exit_code,
                report=report
            ):

                result = classify_pint(
                    exit_code,
                    report,
                    EXPECTED_FILENAME
                )

                self.assertEqual(
                    result["proposed_label"],
                    "UNDETERMINED"
                )

                self.assertEqual(
                    result["reference_status"],
                    "ERROR"
                )

    def test_10_reference_input_integrity(self):

        corpus, labels, lint_rows, eligible = (
            load_reference_inputs()
        )

        self.assertEqual(
            len(corpus["cases"]),
            45
        )

        self.assertEqual(
            len(labels),
            45
        )

        self.assertEqual(
            len(lint_rows),
            45
        )

        self.assertEqual(
            len(eligible),
            44
        )

        eligible_ids = {
            case["case_id"]
            for case in eligible
        }

        self.assertNotIn(
            "SYN-023",
            eligible_ids
        )

        self.assertEqual(
            labels["SYN-023"]["label"],
            "UNDETERMINED"
        )

        self.assertEqual(
            lint_rows["SYN-023"]["proposed_label"],
            "VIOLATED"
        )

        filenames = get_expected_filenames(
            corpus,
            labels
        )

        self.assertEqual(
            len(filenames),
            45
        )

        for filename in filenames.values():

            self.assertTrue(
                filename.endswith("Controller.php")
            )

    def test_11_actual_evidence_metadata(self):

        self.assertTrue(
            PINT_EVIDENCE.is_file()
        )

        self.assertEqual(
            sha256(PINT_EVIDENCE),
            EXPECTED_EVIDENCE_SHA256
        )

        self.assertEqual(
            sha256(LINT_EVIDENCE),
            EXPECTED_LINT_SHA256
        )

        evidence = load_json(PINT_EVIDENCE)

        self.assertEqual(
            evidence["source_corpus_sha256"],
            sha256(ROOT / "corpus.json")
        )

        self.assertEqual(
            evidence["source_annotation_sha256"],
            sha256(
                IMPORTED / "ai-audited-labels.json"
            )
        )

        self.assertEqual(
            evidence["source_lint_evidence_sha256"],
            EXPECTED_LINT_SHA256
        )

        self.assertEqual(
            evidence["docker_image_id"],
            EXPECTED_IMAGE_ID
        )

        self.assertEqual(
            evidence["pint_version"],
            f"Pint {EXPECTED_PINT_VERSION}"
        )

        self.assertEqual(
            evidence["arguments"],
            PINT_ARGUMENTS
        )

        self.assertEqual(
            evidence["preset"],
            "laravel"
        )

        self.assertEqual(
            evidence["rule_id"],
            "LV-G01"
        )

        self.assertEqual(
            evidence["status"],
            "REFERENCE_VERIFICATION_COMPLETED"
        )

        self.assertEqual(
            evidence["reference_execution_mode"],
            "single_container_batch"
        )

        expected_values = {
            "case_count": 45,
            "controllers_checked": 44,
            "skipped_invalid_syntax": 1,
            "changed_labels": 31,
            "tool_errors": 0
        }

        for field, expected in expected_values.items():

            self.assertEqual(
                evidence[field],
                expected,
                field
            )

        self.assertEqual(
            evidence["label_counts"],
            {
                "COMPLIANT": 25,
                "VIOLATED": 19,
                "UNDETERMINED": 1
            }
        )

        for field in (
            "candidate_execution",
            "candidate_modified",
            "critic_predictions_used",
            "human_review_attested",
            "independent_accuracy_evidence",
            "ground_truth_finalized",
            "corpus_frozen"
        ):

            self.assertIs(
                evidence[field],
                False,
                field
            )

    def test_12_actual_evidence_results(self):

        corpus, labels, lint_rows, eligible = (
            load_reference_inputs()
        )

        filenames = get_expected_filenames(
            corpus,
            labels
        )

        evidence = load_json(PINT_EVIDENCE)

        cases = {
            case["case_id"]: case
            for case in corpus["cases"]
        }

        results = evidence["results"]

        self.assertEqual(
            len(results),
            45
        )

        self.assertEqual(
            {row["case_id"] for row in results},
            set(cases)
        )

        counts = Counter()
        fixer_counts = Counter()
        origin_counts = Counter()

        changed = 0
        checked = 0
        skipped = 0

        for row in results:

            case_id = row["case_id"]
            case = cases[case_id]
            previous = labels[case_id]

            self.assertEqual(
                row["rule_id"],
                "LV-G01"
            )

            self.assertEqual(
                row["review_id"],
                previous["review_id"]
            )

            self.assertEqual(
                row["origin"],
                case["origin"]
            )

            self.assertEqual(
                row["expected_filename"],
                filenames[case_id]
            )

            self.assertEqual(
                row["previous_label"],
                previous["label"]
            )

            self.assertEqual(
                row["controller_sha256"],
                sha256(ROOT / case["controller"])
            )

            self.assertEqual(
                row["spec_sha256"],
                sha256(ROOT / case["spec"])
            )

            self.assertEqual(
                row["php_lint_label"],
                lint_rows[case_id]["proposed_label"]
            )

            label_changed = (
                row["previous_label"]
                != row["proposed_label"]
            )

            self.assertIs(
                row["label_changed"],
                label_changed
            )

            changed += int(label_changed)

            counts[row["proposed_label"]] += 1

            origin_counts[
                (
                    row["origin"],
                    row["proposed_label"]
                )
            ] += 1

            if (
                row["reference_status"]
                == "SKIPPED_INVALID_SYNTAX"
            ):

                skipped += 1

                self.assertEqual(
                    case_id,
                    "SYN-023"
                )

                self.assertEqual(
                    row["php_lint_label"],
                    "VIOLATED"
                )

                self.assertEqual(
                    row["proposed_label"],
                    "UNDETERMINED"
                )

                self.assertIsNone(
                    row["exit_code"]
                )

                self.assertEqual(
                    row["fixers"],
                    []
                )

                continue

            checked += 1

            self.assertEqual(
                row["php_lint_label"],
                "COMPLIANT"
            )

            classification = classify_pint(
                row["exit_code"],
                row["stdout"],
                row["expected_filename"]
            )

            for field in (
                "proposed_label",
                "reference_status",
                "fixers",
                "diff"
            ):

                self.assertEqual(
                    row[field],
                    classification[field],
                    f"{case_id}: {field}"
                )

            if row["proposed_label"] == "VIOLATED":

                fixer_counts.update(
                    row["fixers"]
                )

        self.assertEqual(
            checked,
            44
        )

        self.assertEqual(
            skipped,
            1
        )

        self.assertEqual(
            changed,
            31
        )

        self.assertEqual(
            dict(counts),
            evidence["label_counts"]
        )

        self.assertEqual(
            dict(fixer_counts),
            evidence["fixer_counts"]
        )

        self.assertEqual(
            dict(fixer_counts),
            {
                "ordered_imports": 17,
                "blank_line_before_statement": 9,
                "fully_qualified_strict_types": 6,
                "not_operator_with_successor_space": 6,
                "single_blank_line_at_eof": 4,
                "no_whitespace_in_blank_line": 2,
                "single_quote": 1,
                "concat_space": 1
            }
        )

        self.assertEqual(
            sum(fixer_counts.values()),
            46
        )

        self.assertEqual(
            dict(origin_counts),
            {
                ("synthetic", "COMPLIANT"): 20,
                ("synthetic", "VIOLATED"): 4,
                ("synthetic", "UNDETERMINED"): 1,
                ("edge_case", "COMPLIANT"): 5,
                ("edge_case", "VIOLATED"): 3,
                ("qwen", "VIOLATED"): 12
            }
        )

        self.assertIs(
            corpus["frozen"],
            False
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
