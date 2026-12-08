
import json
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

import run_component_baseline_v3 as runner


class ComponentBaselineV3Tests(unittest.TestCase):

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)

        self.root = Path(temporary.name)
        self.corpus_path = self.root / "corpus.json"
        self.output = self.root / "output"

        self.rules = sorted(runner.RULE_IDS)

        specification = self.root / "spec.json"

        specification.write_bytes(
            b'{"controller": "ProductController"}'
        )

        self.cases = []

        for number in range(1, 46):

            case_id = f"TEST-{number:03d}"

            controller = (
                self.root / f"{case_id}.php"
            )

            controller.write_bytes(
                b"<?php class ProductController {}"
            )

            self.cases.append({
                "case_id": case_id,
                "origin": "synthetic",
                "controller": controller.name,
                "spec": specification.name,
                "controller_sha256":
                    runner.sha256(controller),
                "spec_sha256":
                    runner.sha256(specification),
            })

        self.corpus = {
            "corpus_id":
                "laravel-12-v1-development",
            "frozen": False,
            "held_out": False,
            "cases": self.cases,
            "rule_ids": self.rules,
        }

        self.save_corpus()

        for name, value in (
            ("ROOT", self.root),
            ("CORPUS", self.corpus_path),
            ("OUTPUT_ROOT", self.output),
        ):
            patcher = patch.object(
                runner, name, value
            )

            patcher.start()
            self.addCleanup(patcher.stop)

        self.profile = {
            "profile": runner.PROFILE,
            "ruleset": runner.PROFILE,
        }

    def save_corpus(self):
        self.corpus_path.write_text(
            json.dumps(self.corpus),
            encoding="utf-8",
        )

    def fake_preflight(self, php):
        return runner.validate_corpus(), {
            "git_commit": "test-fixture",
            "php_version": "PHP 8.3.37",
            "docker_version": "29.9.2",
            "pint_image_id":
                runner.EXPECTED_IMAGE_ID,
            "corpus_sha256":
                runner.sha256(self.corpus_path),
            "runner_sha256":
                runner.sha256(
                    Path(runner.__file__)
                ),
            "profile_manifest": self.profile,
        }

    def fake_detector(
        self,
        case_id,
        controller,
        specification,
        **kwargs,
    ):
        return {
            "case_id": case_id,
            "profile": runner.PROFILE,
            "profile_manifest": self.profile,
            "controller_sha256":
                runner.sha256(controller),
            "spec_sha256":
                runner.sha256(specification),
            "pint_result": {
                "status": "PASSED_STYLE",
                "image_id":
                    runner.EXPECTED_IMAGE_ID,
            },
            "predictions": [
                {
                    "case_id": case_id,
                    "rule_id": rule,
                    "status": "COMPLIANT",
                    "reason": "Synthetic fixture.",
                    "finding_count": 0,
                }
                for rule in self.rules
            ],
            "reference_labels_used": False,
            "candidate_execution": False,
            "dynamic_tests_executed": False,
        }

    def execute(self, detector=None):
        with (
            patch.object(
                runner,
                "preflight",
                side_effect=self.fake_preflight,
            ),
            patch.object(
                runner,
                "run_detector",
                side_effect=(
                    detector or self.fake_detector
                ),
            ) as mocked_detector,
            patch.object(runner, "PintRunner"),
            patch("builtins.print"),
        ):
            runner.run_baseline()

            return mocked_detector.call_count

    def read_output(self, filename):
        return json.loads(
            (self.output / filename).read_text(
                encoding="utf-8"
            )
        )

    def test_valid_corpus(self):
        result = runner.validate_corpus()

        self.assertEqual(
            len(result["cases"]), 45
        )

        self.assertEqual(
            len(result["rule_ids"]), 22
        )

    def test_rejects_modified_controller(self):
        controller = (
            self.root
            / self.cases[0]["controller"]
        )

        controller.write_bytes(b"<?php // changed")

        with self.assertRaisesRegex(
            ValueError,
            "Controller checksum mismatch",
        ):
            runner.validate_corpus()

    def test_rejects_modified_specification(self):
        specification = self.root / "spec.json"

        specification.write_bytes(b"{}")

        with self.assertRaisesRegex(
            ValueError,
            "Specification checksum mismatch",
        ):
            runner.validate_corpus()

    def test_rejects_duplicate_case(self):
        self.cases[1]["case_id"] = (
            self.cases[0]["case_id"]
        )

        self.save_corpus()

        with self.assertRaisesRegex(
            ValueError,
            "Duplicate case identifiers",
        ):
            runner.validate_corpus()

    def test_complete_prediction_matrix(self):
        calls = self.execute()

        self.assertEqual(calls, 45)

        payload = self.read_output(
            "predictions-v3.json"
        )

        predictions = payload["predictions"]

        self.assertEqual(
            len(predictions), 990
        )

        pairs = {
            (row["case_id"], row["rule_id"])
            for row in predictions
        }

        self.assertEqual(len(pairs), 990)

        self.assertEqual(
            len(list(
                (self.output / "cases").glob("*.json")
            )),
            45,
        )

        manifest = self.read_output(
            "run-manifest.json"
        )

        self.assertEqual(
            manifest["prediction_count"], 990
        )

        self.assertEqual(
            manifest["distribution"],
            {"COMPLIANT": 990},
        )

        self.assertEqual(
            manifest["predictions_sha256"],
            runner.sha256(
                self.output / "predictions-v3.json"
            ),
        )

        self.assertEqual(
            len(manifest["case_result_checksums"]),
            45,
        )

        for name, expected in (
            manifest["case_result_checksums"].items()
        ):
            self.assertEqual(
                runner.sha256(
                    self.output / "cases" / name
                ),
                expected,
            )

        self.assertFalse(
            manifest["reference_labels_used"]
        )

        self.assertFalse(
            manifest["ground_truth_finalized"]
        )

    def test_rejects_incomplete_predictions(self):

        def incomplete(*args, **kwargs):
            result = self.fake_detector(
                *args, **kwargs
            )

            result["predictions"].pop()

            return result

        with self.assertRaisesRegex(
            ValueError,
            "Incomplete prediction set",
        ):
            self.execute(incomplete)

        self.assertFalse(
            (self.output / "run-manifest.json").exists()
        )

    def test_rejects_duplicate_predictions(self):

        def duplicate(*args, **kwargs):
            result = self.fake_detector(
                *args, **kwargs
            )

            result["predictions"][-1] = dict(
                result["predictions"][0]
            )

            return result

        with self.assertRaisesRegex(
            ValueError,
            "Duplicate annotation pair",
        ):
            self.execute(duplicate)

    def test_rejects_reference_label_usage(self):

        def leaked(*args, **kwargs):
            result = self.fake_detector(
                *args, **kwargs
            )

            result["reference_labels_used"] = True

            return result

        with self.assertRaisesRegex(
            ValueError,
            "Unexpected evaluation behavior",
        ):
            self.execute(leaked)

    def test_rejects_changed_detector_profile(self):

        def changed(*args, **kwargs):
            result = self.fake_detector(
                *args, **kwargs
            )

            result["profile_manifest"] = {
                "profile": "unexpected-profile"
            }

            return result

        with self.assertRaisesRegex(
            ValueError,
            "Detector profile changed",
        ):
            self.execute(changed)

    def test_rejects_changed_pint_image(self):

        def changed(*args, **kwargs):
            result = self.fake_detector(
                *args, **kwargs
            )

            result["pint_result"]["image_id"] = (
                "unexpected-image"
            )

            return result

        with self.assertRaisesRegex(
            ValueError,
            "Pint image mismatch",
        ):
            self.execute(changed)

    def test_preserves_error_status(self):

        def detector_error(*args, **kwargs):
            result = self.fake_detector(
                *args, **kwargs
            )

            result["predictions"][0]["status"] = (
                "ERROR"
            )

            result["predictions"][0]["reason"] = (
                "Simulated detector error."
            )

            return result

        self.execute(detector_error)

        manifest = self.read_output(
            "run-manifest.json"
        )

        self.assertEqual(
            manifest["status"],
            "PREDICTIONS_GENERATED_WITH_ERRORS",
        )

        self.assertEqual(
            manifest["distribution"]["ERROR"],
            45,
        )

        self.assertEqual(
            manifest["distribution"]["COMPLIANT"],
            945,
        )

    def test_prevents_output_overwrite(self):
        self.output.mkdir()

        sentinel = self.output / "existing.txt"

        sentinel.write_bytes(b"preserve")

        with self.assertRaisesRegex(
            ValueError,
            "Output directory already exists",
        ):
            self.execute()

        self.assertEqual(
            sentinel.read_bytes(),
            b"preserve",
        )


if __name__ == "__main__":
    unittest.main()