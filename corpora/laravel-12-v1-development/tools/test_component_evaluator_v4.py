
from copy import deepcopy
import unittest

import component_evaluator_v4 as evaluator


C = "COMPLIANT"
V = "VIOLATED"
NA = "NOT_APPLICABLE"
U = "UNDETERMINED"
NE = "NOT_EVALUATED"
ERROR = "ERROR"

PROFILE = "laravel-12-v3"


class ComponentEvaluatorTests(unittest.TestCase):

    def static_result(
        self,
        findings=(),
        structure_ok=True
    ):

        status = (
            "STATIC_FAIL"
            if not structure_ok
            else "RULES_FAIL"
            if findings
            else "RULES_PASSED"
        )

        return {
            "ruleset": PROFILE,
            "status": status,
            "structure_ok": structure_ok,
            "findings": [
                {"check": rule}
                for rule in findings
            ]
        }

    def normalize(
        self,
        static,
        pint=None,
        checked=()
    ):

        rows = evaluator.normalize_predictions(
            "TEST-001",
            static,
            pint,
            expected_profile=PROFILE,
            checked_rules=checked
        )

        return {
            row["rule_id"]: row
            for row in rows
        }

    def test_01_confusion_matrix(self):

        result = evaluator.calculate_metrics([
            (V, V),
            (C, V),
            (C, C),
            (V, C)
        ])

        self.assertEqual(
            result["confusion_matrix"],
            {
                "TP": 1,
                "FP": 1,
                "TN": 1,
                "FN": 1
            }
        )

        for metric in (
            "precision", "recall",
            "fpr", "f1", "accuracy"
        ):

            self.assertAlmostEqual(
                result[metric]["value"],
                0.5
            )

    def test_02_known_metrics(self):

        pairs = (
            [(V, V)] * 30
            + [(C, V)] * 5
            + [(C, C)] * 55
            + [(V, C)] * 10
        )

        result = evaluator.calculate_metrics(
            pairs
        )

        self.assertAlmostEqual(
            result["precision"]["value"],
            30 / 35
        )

        self.assertAlmostEqual(
            result["recall"]["value"],
            30 / 40
        )

        self.assertAlmostEqual(
            result["fpr"]["value"],
            5 / 60
        )

        self.assertAlmostEqual(
            result["f1"]["value"],
            60 / 75
        )

    def test_03_exclusions_and_coverage(self):

        pairs = [
            (V, V),
            (C, V),
            (C, C),
            (V, C),
            (NA, C),
            (U, V),
            (V, NE),
            (C, ERROR)
        ]

        result = evaluator.calculate_metrics(
            pairs
        )

        self.assertEqual(
            result["pair_count"], 8
        )

        self.assertEqual(
            result["scored_pairs"], 4
        )

        self.assertEqual(
            result["reference_binary_count"], 6
        )

        self.assertEqual(
            sum(
                result["excluded_pairs"].values()
            ),
            4
        )

        self.assertAlmostEqual(
            result["prediction_coverage"]["value"],
            4 / 6
        )

        self.assertEqual(
            result["confusion_matrix"],
            {
                "TP": 1,
                "FP": 1,
                "TN": 1,
                "FN": 1
            }
        )

    def test_04_zero_denominator(self):

        result = evaluator.calculate_metrics([
            (NA, NE),
            (U, ERROR)
        ])

        self.assertEqual(
            result["scored_pairs"], 0
        )

        for metric in (
            "precision",
            "recall",
            "fpr",
            "f1",
            "accuracy",
            "prediction_coverage"
        ):

            self.assertIsNone(
                result[metric]["value"]
            )

    def test_05_observed_findings(self):

        rows = self.normalize(
            self.static_result([
                "LV-V01", "LV-V01"
            ]),
            checked={"LV-S01", "LV-V01"}
        )

        self.assertEqual(len(rows), 22)

        self.assertEqual(
            rows["LV-V01"]["status"], V
        )

        self.assertEqual(
            rows["LV-V01"]["finding_count"], 2
        )

        self.assertEqual(
            rows["LV-S01"]["status"], C
        )

        self.assertEqual(
            rows["LV-V02"]["status"], NE
        )

    def test_06_empty_findings_not_automatic_pass(self):

        rows = self.normalize(
            self.static_result()
        )

        self.assertTrue(
            all(
                row["status"] == NE
                for row in rows.values()
            )
        )

    def test_07_invalid_syntax(self):

        rows = self.normalize(
            self.static_result(
                ["LV-S01"],
                structure_ok=False
            ),
            checked={"LV-S01"}
        )

        self.assertEqual(
            rows["LV-S01"]["status"], V
        )

        self.assertTrue(
            all(
                row["status"] == NE
                for rule, row in rows.items()
                if rule != "LV-S01"
            )
        )

    def test_08_invalid_coverage_claim(self):

        with self.assertRaises(ValueError):

            self.normalize(
                self.static_result(
                    ["LV-S01"],
                    structure_ok=False
                ),
                checked={"LV-V01"}
            )

    def test_09_pint_status_mapping(self):

        scenarios = [
            (
                {
                    "status": "PASSED_STYLE",
                    "fixers": []
                },
                C
            ),
            (
                {
                    "status": "FAILED_STYLE",
                    "fixers": [
                        "ordered_imports"
                    ]
                },
                V
            ),
            (
                {
                    "status": "ERROR",
                    "reason": "timeout"
                },
                ERROR
            ),
            (None, NE)
        ]

        for pint, expected in scenarios:

            with self.subTest(pint=pint):

                rows = self.normalize(
                    self.static_result(),
                    pint
                )

                self.assertEqual(
                    rows["LV-G01"]["status"],
                    expected
                )

    def test_10_static_environment_error(self):

        rows = evaluator.normalize_predictions(
            "TEST-001",
            None,
            expected_profile=PROFILE,
            static_error="PHP unavailable"
        )

        for row in rows:

            expected = (
                NE
                if row["rule_id"] == "LV-G01"
                else ERROR
            )

            self.assertEqual(
                row["status"], expected
            )

    def test_11_invalid_detector_results(self):

        scenarios = [
            self.static_result(["UNKNOWN"]),
            {
                **self.static_result(),
                "ruleset": "wrong-profile"
            },
            {
                **self.static_result(),
                "status": "RULES_FAIL"
            }
        ]

        for static in scenarios:

            with self.subTest(static=static):

                with self.assertRaises(ValueError):

                    self.normalize(static)

        with self.assertRaises(ValueError):

            self.normalize(
                self.static_result(),
                {
                    "status": "FAILED_STYLE",
                    "fixers": []
                }
            )

    def make_matrix(self):

        origins = {
            "TEST-001": "synthetic",
            "TEST-002": "edge_case"
        }

        rules = {
            "LV-S01",
            "LV-V01",
            "LV-R01",
            "LV-G01"
        }

        references = []
        predictions = []

        first = self.normalize(
            self.static_result(
                ["LV-V01"]
            ),
            {
                "status": "PASSED_STYLE",
                "fixers": []
            },
            checked={
                "LV-S01",
                "LV-V01",
                "LV-R01"
            }
        )

        second = evaluator.normalize_predictions(
            "TEST-002",
            self.static_result(
                ["LV-S01"],
                structure_ok=False
            ),
            expected_profile=PROFILE,
            checked_rules={"LV-S01"}
        )

        second = {
            row["rule_id"]: row
            for row in second
        }

        actual_labels = {
            "TEST-001": {
                "LV-S01": C,
                "LV-V01": V,
                "LV-R01": V,
                "LV-G01": C
            },
            "TEST-002": {
                "LV-S01": V,
                "LV-V01": U,
                "LV-R01": U,
                "LV-G01": U
            }
        }

        for case_id in origins:

            for rule in sorted(rules):

                references.append({
                    "case_id": case_id,
                    "rule_id": rule,
                    "label":
                        actual_labels[case_id][rule]
                })

                source = (
                    first
                    if case_id == "TEST-001"
                    else second
                )

                predictions.append(
                    source[rule]
                )

        return (
            references,
            predictions,
            origins,
            rules
        )

    def evaluate(
        self,
        references,
        predictions,
        origins,
        rules,
        prediction_profile=PROFILE
    ):

        return evaluator.evaluate_rule_matrix(
            references,
            predictions,
            case_origins=origins,
            rule_ids=rules,
            reference_profile=PROFILE,
            prediction_profile=prediction_profile
        )

    def test_12_matrix_integration(self):

        data = self.make_matrix()

        result = self.evaluate(*data)

        overall = result["overall"]

        self.assertEqual(
            result["case_count"], 2
        )

        self.assertEqual(
            result["rule_count"], 4
        )

        self.assertEqual(
            overall["pair_count"], 8
        )

        self.assertEqual(
            overall["confusion_matrix"],
            {
                "TP": 2,
                "FP": 0,
                "TN": 2,
                "FN": 1
            }
        )

        self.assertEqual(
            overall["excluded_pairs"][
                "reference_undetermined"
            ],
            3
        )

        self.assertEqual(
            result["by_rule"]["LV-S01"][
                "scored_pairs"
            ],
            2
        )

        self.assertEqual(
            result["by_origin"]["edge_case"][
                "scored_pairs"
            ],
            1
        )

        self.assertFalse(
            result["summative_evaluation"]
        )

    def test_13_invalid_matrix_rejected(self):

        references, predictions, origins, rules = (
            self.make_matrix()
        )

        for invalid in (
            predictions[:-1],
            predictions + [predictions[0]]
        ):

            with self.assertRaises(ValueError):

                self.evaluate(
                    references,
                    invalid,
                    origins,
                    rules
                )

        invalid = deepcopy(predictions)

        invalid[0]["status"] = "UNKNOWN"

        with self.assertRaises(ValueError):

            self.evaluate(
                references,
                invalid,
                origins,
                rules
            )

    def test_14_profile_mismatch_rejected(self):

        data = self.make_matrix()

        with self.assertRaises(ValueError):

            self.evaluate(
                *data,
                prediction_profile="laravel-12-v4"
            )


if __name__ == "__main__":

    unittest.main(verbosity=2)