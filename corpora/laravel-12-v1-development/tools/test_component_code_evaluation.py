
import json
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch, Mock

import component_evaluator_v4 as evaluator
import component_detector_adapter_v3 as adapter


C = "COMPLIANT"
V = "VIOLATED"
NA = "NOT_APPLICABLE"
U = "UNDETERMINED"
NE = "NOT_EVALUATED"
ERROR = "ERROR"


class ComponentCodeEvaluationTests(unittest.TestCase):

    def static_result(
        self,
        findings=(),
        structure_ok=True
    ):

        return {
            "ruleset": adapter.PROFILE,
            "structure_ok": structure_ok,
            "status": (
                "STATIC_FAIL"
                if not structure_ok
                else "RULES_FAIL"
                if findings
                else "RULES_PASSED"
            ),
            "findings": [
                {"check": rule}
                for rule in findings
            ]
        }

    def test_01_invalid_syntax_coverage(self):

        result = self.static_result(
            ["LV-S01"],
            structure_ok=False
        )

        self.assertEqual(
            adapter.infer_checked_rules(result),
            {"LV-S01"}
        )

    def test_02_invalid_class_coverage(self):

        result = self.static_result(
            ["LV-S03"],
            structure_ok=False
        )

        self.assertEqual(
            adapter.infer_checked_rules(result),
            {
                "LV-S01",
                "LV-S02",
                "LV-S03"
            }
        )

    def test_03_missing_action_coverage(self):

        result = self.static_result(
            ["LV-S04"],
            structure_ok=False
        )

        checked = adapter.infer_checked_rules(
            result
        )

        self.assertIn("LV-S04", checked)
        self.assertIn("LV-S06", checked)

        self.assertNotIn("LV-S05", checked)
        self.assertNotIn("LV-S07", checked)

        self.assertFalse(
            checked & adapter.BODY_RULES
        )

    def test_04_valid_structure_coverage(self):

        checked = adapter.infer_checked_rules(
            self.static_result()
        )

        self.assertEqual(
            checked,
            adapter.STRUCTURE_RULES
            | adapter.BODY_RULES
        )

        self.assertFalse(
            checked & adapter.CONDITIONAL_RULES
        )

    def test_05_reference_aggregation(self):

        scenarios = [
            ([C, C, NA], C),
            ([C, V, U], V),
            ([C, U, NA], U),
            ([NA, NA], NA)
        ]

        for labels, expected in scenarios:

            with self.subTest(labels=labels):

                self.assertEqual(
                    evaluator.aggregate_reference(
                        labels
                    ),
                    expected
                )

    def test_06_prediction_aggregation(self):

        scenarios = [
            ([C, C], C),
            ([C, V, ERROR], V),
            ([C, ERROR, NE], ERROR),
            ([C, NE], NE)
        ]

        for statuses, expected in scenarios:

            with self.subTest(statuses=statuses):

                self.assertEqual(
                    evaluator.aggregate_prediction(
                        statuses
                    ),
                    expected
                )

    def test_07_invalid_aggregation_rejected(self):

        for labels in (
            [],
            ["UNKNOWN"],
            [ERROR]
        ):

            with self.assertRaises(ValueError):

                evaluator.aggregate_reference(
                    labels
                )

        with self.assertRaises(ValueError):

            evaluator.aggregate_prediction(
                [NA]
            )

    def test_08_code_matrix_integration(self):

        rules = ["LV-S01", "LV-R01"]

        scenarios = {
            "A": ([V, V], [V, C]),
            "B": ([C, C], [C, V]),
            "C": ([C, NA], [C, C]),
            "D": ([C, V], [C, C]),
            "E": ([C, U], [C, C]),
            "F": ([C, C], [C, NE])
        }

        references = []
        predictions = []

        for case_id, values in scenarios.items():

            labels, statuses = values

            for rule, label, status in zip(
                rules, labels, statuses
            ):

                references.append({
                    "case_id": case_id,
                    "rule_id": rule,
                    "label": label
                })

                predictions.append({
                    "case_id": case_id,
                    "rule_id": rule,
                    "status": status,
                    "reason": "Synthetic fixture"
                })

        result = evaluator.evaluate_code_matrix(
            references,
            predictions,
            case_origins={
                case_id: "synthetic"
                for case_id in scenarios
            },
            rule_ids=rules,
            reference_profile=adapter.PROFILE,
            prediction_profile=adapter.PROFILE
        )

        overall = result["overall"]

        self.assertEqual(
            result["case_count"], 6
        )

        self.assertEqual(
            overall["confusion_matrix"],
            {
                "TP": 1,
                "FP": 1,
                "TN": 1,
                "FN": 1
            }
        )

        self.assertEqual(
            overall["reference_binary_count"], 5
        )

        self.assertEqual(
            overall["prediction_coverage"]["value"],
            0.8
        )

        first = result["cases"][0]

        self.assertEqual(
            first["matched_violations"],
            ["LV-S01"]
        )

        self.assertEqual(
            first[
                "unmatched_reference_violations"
            ],
            ["LV-R01"]
        )

        self.assertFalse(
            result["summative_evaluation"]
        )

    def test_09_reference_not_used_in_prediction(self):

        result = evaluator.evaluate_code_matrix(
            [
                {
                    "case_id": "A",
                    "rule_id": "LV-S01",
                    "label": C
                },
                {
                    "case_id": "A",
                    "rule_id": "LV-R01",
                    "label": NA
                }
            ],
            [
                {
                    "case_id": "A",
                    "rule_id": "LV-S01",
                    "status": C,
                    "reason": "Fixture"
                },
                {
                    "case_id": "A",
                    "rule_id": "LV-R01",
                    "status": NE,
                    "reason": "Fixture"
                }
            ],
            case_origins={"A": "synthetic"},
            rule_ids=["LV-S01", "LV-R01"],
            reference_profile=adapter.PROFILE,
            prediction_profile=adapter.PROFILE
        )

        case = result["cases"][0]

        self.assertEqual(
            case["reference_status"], C
        )

        self.assertEqual(
            case["prediction_status"], NE
        )

    def test_10_adapter_integration(self):

        with tempfile.TemporaryDirectory() as tmp:

            root = Path(tmp)

            controller = root / "WidgetController.php"
            spec = root / "spec.json"

            controller.write_bytes(
                b"<?php class WidgetController {}"
            )

            spec.write_text(
                json.dumps({
                    "controller": "WidgetController"
                }),
                encoding="utf-8"
            )

            runner = Mock()

            runner.check.return_value = {
                "status": "PASSED_STYLE",
                "fixers": []
            }

            static = self.static_result(
                ["LV-S04"],
                structure_ok=False
            )

            analyzer = Mock(return_value=static)

            with patch.dict(
                adapter.ANALYZERS,
                {adapter.PROFILE: analyzer}
            ):

                result = adapter.run_detector(
                    "TEST-001",
                    controller,
                    spec,
                    pint_runner=runner
                )

            rows = {
                row["rule_id"]: row["status"]
                for row in result["predictions"]
            }

            self.assertEqual(len(rows), 22)
            self.assertEqual(rows["LV-S04"], V)
            self.assertEqual(rows["LV-G01"], C)
            self.assertEqual(rows["LV-V01"], NE)

            self.assertFalse(
                result["reference_labels_used"]
            )

            runner.check.assert_called_once_with(
                controller,
                "WidgetController"
            )

            analyzer.assert_called_once()

    def test_11_pint_skipped_for_invalid_syntax(self):

        with tempfile.TemporaryDirectory() as tmp:

            root = Path(tmp)

            controller = root / "WidgetController.php"
            spec = root / "spec.json"

            controller.write_bytes(
                b"<?php class {"
            )

            spec.write_text(
                '{"controller": "WidgetController"}',
                encoding="utf-8"
            )

            runner = Mock()

            static = self.static_result(
                ["LV-S01"],
                structure_ok=False
            )

            with patch.dict(
                adapter.ANALYZERS,
                {
                    adapter.PROFILE:
                        Mock(return_value=static)
                }
            ):

                result = adapter.run_detector(
                    "TEST-002",
                    controller,
                    spec,
                    pint_runner=runner
                )

            runner.check.assert_not_called()

            rows = {
                row["rule_id"]: row["status"]
                for row in result["predictions"]
            }

            self.assertEqual(rows["LV-S01"], V)
            self.assertEqual(rows["LV-G01"], NE)

    def test_12_adapter_environment_error(self):

        with tempfile.TemporaryDirectory() as tmp:

            root = Path(tmp)

            controller = root / "WidgetController.php"
            spec = root / "spec.json"

            controller.write_bytes(b"<?php")

            spec.write_text(
                '{"controller": "WidgetController"}',
                encoding="utf-8"
            )

            analyzer = Mock(
                side_effect=adapter.StaticEnvironmentError(
                    "PHP unavailable"
                )
            )

            runner = Mock()

            with patch.dict(
                adapter.ANALYZERS,
                {adapter.PROFILE: analyzer}
            ):

                result = adapter.run_detector(
                    "TEST-003",
                    controller,
                    spec,
                    pint_runner=runner
                )

            rows = {
                row["rule_id"]: row["status"]
                for row in result["predictions"]
            }

            self.assertEqual(
                rows["LV-S01"], ERROR
            )

            self.assertEqual(
                rows["LV-G01"], NE
            )

            runner.check.assert_not_called()


if __name__ == "__main__":

    unittest.main(verbosity=2)