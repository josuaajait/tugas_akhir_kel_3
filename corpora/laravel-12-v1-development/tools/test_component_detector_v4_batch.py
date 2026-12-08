import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import compare_component_detectors_v3_v4 as comparison
import component_detector_adapter_v4 as adapter
import evaluate_component_detector_v4 as evaluator
import run_component_detector_v4 as batch
from component_evaluator_v4 import RULE_IDS
from validate_annotations import sha256

from critic_agent.laravel_policy_v4 import mandatory_status, new_rule_results


def detector_fixture():
    checks = new_rule_results()
    checks["LV-S01"]["status"] = "COMPLIANT"
    checks["LV-V03"]["status"] = "NOT_APPLICABLE"
    checks["LV-I01"].update(status="VIOLATED", findings=[{"check": "LV-I01"}])
    checks["LV-G01"].update(status="ERROR", reason="Pint unavailable.")
    return {
        "target_profile": adapter.PROFILE, "dynamic_tests": "not_run", "rule_results": checks,
        "mandatory_status": mandatory_status(checks),
    }


class BatchTests(unittest.TestCase):
    def test_adapter_keeps_internal_not_applicable_and_errors(self):
        rows = {row["rule_id"]: row for row in adapter.prediction_rows("CASE-1", detector_fixture(), {})}
        self.assertEqual(set(rows), RULE_IDS)
        self.assertEqual(rows["LV-V03"]["status"], "NOT_EVALUATED")
        self.assertEqual(rows["LV-V03"]["detector_status"], "NOT_APPLICABLE")
        self.assertEqual(rows["LV-S01"]["status"], "COMPLIANT")
        self.assertEqual(rows["LV-S02"]["status"], "NOT_EVALUATED")
        self.assertEqual(rows["LV-I01"]["status"], "VIOLATED")
        self.assertEqual(rows["LV-G01"]["status"], "ERROR")

    def test_adapter_rejects_incomplete_scope_or_unsupported_compliance(self):
        result = detector_fixture()
        del result["rule_results"]["LV-G05"]
        with self.assertRaisesRegex(ValueError, "Incomplete rule coverage"):
            adapter.prediction_rows("CASE-1", result, {})
        result = detector_fixture()
        result["rule_results"]["LV-I01"]["status"] = "COMPLIANT"
        with self.assertRaisesRegex(ValueError, "Invalid findings"):
            adapter.prediction_rows("CASE-1", result, {})

    def test_source_binding_checked_before_analyzer(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "candidate.php"
            path.write_bytes(b"<?php")
            with patch.dict(adapter.ANALYZERS, {adapter.PROFILE: self.fail}):
                with self.assertRaisesRegex(ValueError, "Source binding"):
                    adapter.run_detector(
                        {"controller_sha256": "bad", "spec_sha256": sha256(path)},
                        path, path, php="php", pint_runner=None,
                    )

    def test_output_pathed_outside_corpus_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            outer = Path(temp)
            root = outer / "sources"
            root.mkdir()
            (outer / "candidate.php").touch()
            with self.assertRaisesRegex(ValueError, "Invalid source path"):
                batch.source_path(root, "../candidate.php")

    def test_batch_cannot_overwrite_existing_directory(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(batch, "preflight") as preflight:
            with self.assertRaisesRegex(ValueError, "Output already exists"):
                batch.run_batch(Path(temp), "php")
            preflight.assert_not_called()

    def test_failed_batch_keeps_incomplete_receipt(self):
        environment = {"php_executable": "php"}
        payload = {"cases": [{"case_id": "SAMPLE-1", "controller": "source.php", "spec": "spec.json"}]}
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "run"
            with (
                patch.object(batch, "preflight", return_value=(payload, environment)),
                patch.object(batch, "source_path"),
                patch.object(batch, "run_detector", side_effect=RuntimeError("test incident")),
            ):
                with self.assertRaisesRegex(RuntimeError, "test incident"):
                    batch.run_batch(target, "php")
            receipt = json.loads((target / "run-failure.json").read_text(encoding="utf-8"))
            self.assertEqual(receipt["completed_pairs"], 0)
            self.assertEqual(receipt["status"], "INCOMPLETE")
            self.assertFalse((target / "run-manifest.json").exists())


class EvaluationTests(unittest.TestCase):
    def test_not_applicable_and_error_are_uncovered_instead_of_tn(self):
        keys = [("CASE-1", rule) for rule in ("LV-S01", "LV-V03", "LV-G01", "LV-E01")]
        data = {
            "cases": {"CASE-1": {"origin": "unit"}},
            "rules": {key[1] for key in keys},
            "references": {key: {"label": ref} for key, ref in zip(keys, ["COMPLIANT", "VIOLATED", "VIOLATED", "NOT_APPLICABLE"])},
            "predictions": {key: {"status": adapter.STATUS_MAPPING[status], "detector_status": status}
                            for key, status in zip(keys, ["COMPLIANT", "NOT_APPLICABLE", "ERROR", "VIOLATED"])},
        }
        result = evaluator.evaluate(data)
        metric = result["rule_level"]["overall"]
        self.assertEqual(metric["confusion_matrix"], {"TP": 0, "FP": 0, "TN": 1, "FN": 0})
        self.assertEqual(metric["full_reference_recall"], {"numerator": 0, "denominator": 2, "value": 0.0})
        self.assertEqual(metric["uncovered_violations"], {"NOT_EVALUATED": 1, "ERROR": 1})
        self.assertEqual(result["pair_count"], 4)
        self.assertEqual(result["status"], batch.STATUS)
        self.assertFalse(result["p11_approved"])

    def test_evaluator_cannot_overwrite(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(evaluator, "verify_inputs") as verify:
            with self.assertRaisesRegex(ValueError, "Output already exists"):
                evaluator.run_evaluation(Path("unused"), Path(temp))
            verify.assert_not_called()

    def test_environment_fingerprint_is_order_independent_and_bound_to_values(self):
        self.assertEqual(batch.object_sha256({"a": 1, "b": False}), batch.object_sha256({"b": False, "a": 1}))
        self.assertNotEqual(batch.object_sha256({"php": "8.3.37"}), batch.object_sha256({"php": "8.3.36"}))


class ComparisonTests(unittest.TestCase):
    def row(self, case, reference, prediction):
        return {"case_id": case, "rule_id": "LV-V01", "reference": reference, "prediction": prediction,
                "category": comparison.baseline.classify(reference, prediction), "origin": "unit"}

    def test_common_scored_and_coverage_change_have_distinct_denominators(self):
        examples = [
            ("A", "VIOLATED", "COMPLIANT", "VIOLATED"),
            ("B", "COMPLIANT", "VIOLATED", "COMPLIANT"),
            ("C", "VIOLATED", "NOT_EVALUATED", "COMPLIANT"),
            ("D", "COMPLIANT", "COMPLIANT", "ERROR"),
            ("E", "NOT_APPLICABLE", "ERROR", "VIOLATED"),
            ("F", "COMPLIANT", "NOT_EVALUATED", "VIOLATED"),
        ]
        result = comparison.compare_group([
            (self.row(case, ref, old), self.row(case, ref, new)) for case, ref, old, new in examples
        ])
        self.assertEqual(result["common_scored"]["count"], 2)
        self.assertAlmostEqual(result["common_scored"]["rates"]["accuracy"]["delta_percentage_points"], 100)
        self.assertAlmostEqual(result["complete_case"]["rates"]["accuracy"]["delta_percentage_points"], 100 / 6)
        self.assertEqual(result["complete_case"]["rates"]["prediction_coverage"]["v3"]["numerator"], 3)
        self.assertEqual(result["complete_case"]["rates"]["prediction_coverage"]["v4"]["numerator"], 4)
        expected = {"corrected_fp": 1, "corrected_fn": 1, "new_fp": 1, "new_fn": 1, "newly_evaluated": 3,
                    "newly_unevaluated": 1, "newly_scored": 2, "newly_unscored": 1}
        for event, count in expected.items():
            self.assertEqual(result["event_counts"][event], count)
        self.assertEqual(sum(row["count"] for row in result["prediction_status_transitions"]), 6)

    def test_undefined_rates_and_disappearing_error(self):
        result = comparison.compare_group([
            (self.row("A", "VIOLATED", "COMPLIANT"), self.row("A", "VIOLATED", "NOT_EVALUATED")),
        ])
        self.assertEqual(result["event_counts"]["corrected_fn"], 0)
        self.assertEqual(result["event_counts"]["fn_to_unscored"], 1)
        self.assertEqual(result["common_scored"]["count"], 0)
        self.assertIsNone(result["common_scored"]["rates"]["recall"]["delta_percentage_points"])
        self.assertIsNone(result["complete_case"]["rates"]["recall"]["delta_percentage_points"])

    def test_align_rejects_changed_reference_or_duplicates(self):
        old = self.row("A", "COMPLIANT", "ERROR")
        new = self.row("A", "VIOLATED", "ERROR")
        with self.assertRaisesRegex(ValueError, "reference or origin"):
            comparison.align([old], [new], ("case_id", "rule_id"))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            comparison.align([old, old], [old], ("case_id", "rule_id"))

    def test_comparison_cannot_overwrite(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(comparison, "comparison_inputs") as verify:
            with self.assertRaisesRegex(ValueError, "Output already exists"):
                comparison.run_comparison(Path("unused"), Path("unused"), Path(temp))
            verify.assert_not_called()
