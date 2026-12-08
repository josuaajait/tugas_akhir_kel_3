
import unittest
import tempfile

from pathlib import Path
from unittest.mock import patch

import evaluate_component_baseline_v3 as evaluator


C = "COMPLIANT"
V = "VIOLATED"
NA = "NOT_APPLICABLE"
U = "UNDETERMINED"
NE = "NOT_EVALUATED"
ERROR = "ERROR"


class BaselineEvaluatorTests(unittest.TestCase):

    def make_data(self):

        cases = {
            "TEST-001": {"origin": "synthetic"},
            "TEST-002": {"origin": "edge"},
            "TEST-003": {"origin": "qwen"},
        }

        rules = {
            "LV-S01",
            "LV-R01",
        }

        pairs = {
            ("TEST-001", "LV-S01"): (C, C),
            ("TEST-001", "LV-R01"): (V, V),

            ("TEST-002", "LV-S01"): (C, V),
            ("TEST-002", "LV-R01"): (V, C),

            ("TEST-003", "LV-S01"): (C, NE),
            ("TEST-003", "LV-R01"): (NA, NE),
        }

        return {
            "cases": cases,
            "rules": rules,

            "references": {
                key: {"label": reference}
                for key, (reference, prediction)
                in pairs.items()
            },

            "predictions": {
                key: {"status": prediction}
                for key, (reference, prediction)
                in pairs.items()
            },

            "fingerprints": {
                "reference_sha256": "fixture",
                "predictions_sha256": "fixture",
            },

            "baseline_environment": {
                "git_commit": "fixture",
            },
        }

    def test_binary_classification(self):

        expected = {
            (V, V): "TP",
            (C, V): "FP",
            (C, C): "TN",
            (V, C): "FN",
        }

        for pair, category in expected.items():

            with self.subTest(pair=pair):

                self.assertEqual(
                    evaluator.classify(*pair),
                    category,
                )

    def test_reference_exclusions(self):

        for prediction in (C, V, NE, ERROR):

            self.assertEqual(
                evaluator.classify(NA, prediction),
                "REFERENCE_NOT_APPLICABLE",
            )

            self.assertEqual(
                evaluator.classify(U, prediction),
                "REFERENCE_UNDETERMINED",
            )

    def test_prediction_exclusions(self):

        for reference in (C, V):

            self.assertEqual(
                evaluator.classify(reference, NE),
                "NOT_EVALUATED",
            )

            self.assertEqual(
                evaluator.classify(reference, ERROR),
                "ERROR",
            )

    def test_known_confusion_matrix(self):

        metrics = evaluator.summarize([
            (V, V),
            (V, V),
            (C, V),
            (C, C),
            (C, C),
            (C, C),
            (V, C),
        ])

        self.assertEqual(
            metrics["confusion_matrix"],
            {
                "TP": 2,
                "FP": 1,
                "TN": 3,
                "FN": 1,
            },
        )

        self.assertEqual(
            metrics["scored_pairs"], 7
        )

    def test_known_metrics(self):

        metrics = evaluator.summarize([
            (V, V),
            (V, V),
            (C, V),
            (C, C),
            (C, C),
            (C, C),
            (V, C),
        ])

        expected = {
            "precision": 2 / 3,
            "recall": 2 / 3,
            "fpr": 1 / 4,
            "f1": 2 / 3,
            "accuracy": 5 / 7,
            "prediction_coverage": 1.0,
        }

        for field, value in expected.items():

            with self.subTest(field=field):

                self.assertAlmostEqual(
                    metrics[field]["value"],
                    value,
                )

    def test_full_reference_recall(self):

        metrics = evaluator.summarize([
            (V, V),
            (V, C),
            (V, NE),
            (V, ERROR),
        ])

        self.assertAlmostEqual(
            metrics["recall"]["value"],
            0.5,
        )

        self.assertAlmostEqual(
            metrics["full_reference_recall"]["value"],
            0.25,
        )

        self.assertEqual(
            metrics["uncovered_violations"],
            {
                "NOT_EVALUATED": 1,
                "ERROR": 1,
            },
        )

        self.assertEqual(
            metrics["total_reference_violations"],
            4,
        )

    def test_coverage_and_exclusions(self):

        metrics = evaluator.summarize([
            (C, C),
            (V, V),
            (C, NE),
            (V, ERROR),
            (NA, V),
            (U, C),
        ])

        self.assertEqual(
            metrics["pair_count"], 6
        )

        self.assertEqual(
            metrics["reference_binary_count"], 4
        )

        self.assertEqual(
            metrics["scored_pairs"], 2
        )

        self.assertAlmostEqual(
            metrics["prediction_coverage"]["value"],
            0.5,
        )

        self.assertAlmostEqual(
            metrics["overall_scored_coverage"]["value"],
            2 / 6,
        )

        self.assertEqual(
            metrics["excluded_pairs"],
            {
                "reference_not_applicable": 1,
                "reference_undetermined": 1,
                "binary_reference_not_evaluated": 1,
                "binary_reference_error": 1,
            },
        )

    def test_undefined_metrics(self):

        metrics = evaluator.summarize([
            (NA, NE),
            (U, ERROR),
        ])

        for field in (
            "precision",
            "recall",
            "full_reference_recall",
            "fpr",
            "f1",
            "accuracy",
            "prediction_coverage",
        ):

            self.assertIsNone(
                metrics[field]["value"]
            )

    def test_rule_level_evaluation(self):

        result = evaluator.evaluate(
            self.make_data()
        )

        self.assertEqual(
            result["pair_count"], 6
        )

        self.assertEqual(
            result["rule_level"]["overall"]
            ["confusion_matrix"],
            {
                "TP": 1,
                "FP": 1,
                "TN": 1,
                "FN": 1,
            },
        )

        self.assertEqual(
            len(result["rule_level"]["by_rule"]),
            2,
        )

        self.assertEqual(
            len(result["rule_level"]["by_origin"]),
            3,
        )

        self.assertEqual(
            len(result["disagreements"]),
            3,
        )

    def test_code_level_evaluation(self):

        result = evaluator.evaluate(
            self.make_data()
        )

        code = result["code_level"]

        self.assertEqual(
            len(code["cases"]), 3
        )

        self.assertEqual(
            code["overall"]["confusion_matrix"],
            {
                "TP": 2,
                "FP": 0,
                "TN": 0,
                "FN": 0,
            },
        )

        self.assertEqual(
            code["overall"]["scored_pairs"], 2
        )

        self.assertFalse(
            code["code_level_policy_approved"]
        )

        self.assertFalse(
            code["dynamic_behavior_included"]
        )

    def test_reference_does_not_change_prediction(self):

        data = self.make_data()

        before = evaluator.evaluate(data)

        for row in data["references"].values():
            row["label"] = NA

        after = evaluator.evaluate(data)

        before_predictions = {
            row["case_id"]: row["prediction"]
            for row in before["code_level"]["cases"]
        }

        after_predictions = {
            row["case_id"]: row["prediction"]
            for row in after["code_level"]["cases"]
        }

        self.assertEqual(
            before_predictions,
            after_predictions,
        )

    def test_excluded_predicted_violations(self):

        data = self.make_data()

        data["references"][
            ("TEST-002", "LV-S01")
        ]["label"] = NA

        result = evaluator.evaluate(data)

        excluded = result[
            "excluded_predicted_violations"
        ]

        self.assertEqual(len(excluded), 1)

        self.assertEqual(
            excluded[0]["case_id"],
            "TEST-002",
        )

        self.assertEqual(
            excluded[0]["category"],
            "REFERENCE_NOT_APPLICABLE",
        )

    def test_research_status(self):

        result = evaluator.evaluate(
            self.make_data()
        )

        self.assertEqual(
            result["status"],
            "EXPLORATORY_EVALUATION_ONLY",
        )

        self.assertEqual(
            result["detector_profile"],
            "laravel-12-v3",
        )

        self.assertEqual(
            result["reference_rubric"],
            "laravel-12-v4",
        )

        self.assertFalse(
            result["ground_truth_finalized"]
        )

        self.assertFalse(
            result["independent_review_completed"]
        )

        self.assertFalse(
            result["summative_evaluation"]
        )

        self.assertFalse(
            result["held_out"]
        )

    def test_prevents_output_overwrite(self):

        with tempfile.TemporaryDirectory() as folder:

            output = Path(folder)

            sentinel = output / "existing.txt"

            sentinel.write_bytes(b"preserve")

            with patch.object(
                evaluator,
                "OUTPUT_DIR",
                output,
            ):

                with self.assertRaisesRegex(
                    ValueError,
                    "Evaluation output already exists",
                ):

                    evaluator.run_evaluation()

            self.assertEqual(
                sentinel.read_bytes(),
                b"preserve",
            )


if __name__ == "__main__":
    unittest.main()