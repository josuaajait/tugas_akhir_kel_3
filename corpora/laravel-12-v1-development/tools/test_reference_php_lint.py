
from collections import Counter
import subprocess
import unittest

from verify_reference_php_lint import (
    ROOT,
    IMPORTED,
    OUTPUT,
    EXPECTED_IMAGE_ID,
    classify_lint,
    parse_batch_results,
    load_json,
    sha256
)


EVIDENCE = OUTPUT / "php-lint-evidence.json"

EXPECTED_EVIDENCE_SHA256 = (
    "83ba4ff747eca031f674f74815127d8ad"
    "1bd84fc3a8f32a263ddefe575dc4c51"
)


def make_result(exit_code, stdout="", stderr=""):

    return subprocess.CompletedProcess(
        args=["php", "-n", "-l", "candidate.php"],
        returncode=exit_code,
        stdout=stdout,
        stderr=stderr
    )


def make_batch_entry(case_id, exit_code=0, output=""):

    return "\n".join([
        f"T3_LINT_BEGIN|{case_id}",
        output,
        f"T3_LINT_END|{case_id}|{exit_code}"
    ])


class ReferencePhpLintTests(unittest.TestCase):

    def test_01_valid_batch(self):

        output = "\n".join([
            make_batch_entry(
                "SYN-001",
                0,
                "No syntax errors detected"
            ),
            make_batch_entry(
                "SYN-023",
                255,
                "Parse error\nErrors parsing"
            )
        ])

        results = parse_batch_results(
            output,
            {"SYN-001", "SYN-023"}
        )

        self.assertEqual(len(results), 2)

        self.assertEqual(
            results["SYN-001"].returncode,
            0
        )

        self.assertEqual(
            results["SYN-023"].returncode,
            255
        )

    def test_02_missing_case(self):

        output = make_batch_entry("SYN-001")

        with self.assertRaises(ValueError):

            parse_batch_results(
                output,
                {"SYN-001", "SYN-002"}
            )

    def test_03_duplicate_case(self):

        output = "\n".join([
            make_batch_entry("SYN-001"),
            make_batch_entry("SYN-001")
        ])

        with self.assertRaises(ValueError):

            parse_batch_results(
                output,
                {"SYN-001"}
            )

    def test_04_unexpected_case(self):

        output = make_batch_entry("UNKNOWN-001")

        with self.assertRaises(ValueError):

            parse_batch_results(
                output,
                {"SYN-001"}
            )

    def test_05_mismatched_case_marker(self):

        output = "\n".join([
            "T3_LINT_BEGIN|SYN-001",
            "No syntax errors detected",
            "T3_LINT_END|SYN-002|0"
        ])

        with self.assertRaises(ValueError):

            parse_batch_results(
                output,
                {"SYN-001", "SYN-002"}
            )

    def test_06_unclosed_batch_result(self):

        output = "\n".join([
            "T3_LINT_BEGIN|SYN-001",
            "No syntax errors detected"
        ])

        with self.assertRaises(ValueError):

            parse_batch_results(
                output,
                {"SYN-001"}
            )

    def test_07_invalid_result_marker(self):

        output = "\n".join([
            "T3_LINT_BEGIN|SYN-001",
            "T3_LINT_END|SYN-001"
        ])

        with self.assertRaises(ValueError):

            parse_batch_results(
                output,
                {"SYN-001"}
            )

    def test_08_lint_classification(self):

        scenarios = [
            (
                make_result(
                    0,
                    "No syntax errors detected"
                ),
                ("COMPLIANT", "PASS")
            ),
            (
                make_result(
                    255,
                    "Parse error\nErrors parsing"
                ),
                ("VIOLATED", "SYNTAX_ERROR")
            ),
            (
                make_result(
                    255,
                    "Fatal error\nErrors parsing"
                ),
                ("VIOLATED", "SYNTAX_ERROR")
            )
        ]

        for result, expected in scenarios:

            with self.subTest(expected=expected):

                self.assertEqual(
                    classify_lint(result),
                    expected
                )

    def test_09_tool_error_classification(self):

        scenarios = [
            make_result(
                125,
                stderr="Docker daemon unavailable"
            ),
            make_result(
                126,
                stderr="Permission denied"
            ),
            make_result(
                127,
                stderr="Command not found"
            ),
            make_result(
                255,
                stderr="Could not open input file"
            ),
            make_result(0, ""),
            make_result(
                1,
                "No syntax errors detected"
            )
        ]

        for result in scenarios:

            with self.subTest(
                exit_code=result.returncode,
                stdout=result.stdout,
                stderr=result.stderr
            ):

                self.assertEqual(
                    classify_lint(result),
                    ("UNDETERMINED", "ERROR")
                )

    def test_10_actual_evidence_integrity(self):

        self.assertTrue(EVIDENCE.is_file())

        self.assertEqual(
            sha256(EVIDENCE),
            EXPECTED_EVIDENCE_SHA256
        )

        evidence = load_json(EVIDENCE)

        corpus = load_json(
            ROOT / "corpus.json"
        )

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
            evidence["docker_image_id"],
            EXPECTED_IMAGE_ID
        )

        self.assertEqual(
            evidence["status"],
            "REFERENCE_VERIFICATION_COMPLETED"
        )

        self.assertEqual(
            evidence["reference_execution_mode"],
            "single_container_batch"
        )

        self.assertEqual(
            evidence["case_count"],
            45
        )

        self.assertEqual(
            evidence["changed_labels"],
            44
        )

        self.assertEqual(
            evidence["tool_errors"],
            0
        )

        self.assertEqual(
            evidence["label_counts"],
            {
                "COMPLIANT": 44,
                "VIOLATED": 1,
                "UNDETERMINED": 0
            }
        )

        for field in [
            "candidate_execution",
            "critic_predictions_used",
            "human_review_attested",
            "independent_accuracy_evidence",
            "ground_truth_finalized",
            "corpus_frozen"
        ]:

            self.assertIs(
                evidence[field],
                False,
                field
            )

        results = evidence["results"]

        cases = {
            case["case_id"]: case
            for case in corpus["cases"]
        }

        self.assertEqual(len(results), 45)

        self.assertEqual(
            {row["case_id"] for row in results},
            set(cases)
        )

        counts = Counter(
            row["proposed_label"]
            for row in results
        )

        self.assertEqual(
            counts["COMPLIANT"],
            44
        )

        self.assertEqual(
            counts["VIOLATED"],
            1
        )

        for row in results:

            case = cases[row["case_id"]]

            self.assertEqual(
                row["rule_id"],
                "LV-S01"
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
                classify_lint(
                    make_result(
                        row["exit_code"],
                        row["stdout"],
                        row["stderr"]
                    )
                ),
                (
                    row["proposed_label"],
                    row["reference_status"]
                )
            )

        violated = [
            row for row in results
            if row["proposed_label"] == "VIOLATED"
        ]

        self.assertEqual(len(violated), 1)

        self.assertEqual(
            violated[0]["case_id"],
            "SYN-023"
        )

        self.assertEqual(
            violated[0]["exit_code"],
            255
        )

        self.assertIs(
            corpus["frozen"],
            False
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
