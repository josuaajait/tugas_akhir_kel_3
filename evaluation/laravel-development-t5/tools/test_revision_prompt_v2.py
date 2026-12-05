
from copy import deepcopy
from unittest.mock import patch
import json
import unittest

import revision_prompt_v2 as prompt_v2

from feedback_budget import payload_size

from audit_feedback_baseline import (
    load_events,
    sha256
)


class RevisionPromptV2Tests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.events = load_events()

        cls.inputs, cls.source_hashes = (
            prompt_v2.collect_prompt_inputs(
                cls.events
            )
        )

        cls.sample = cls.inputs[0]

    @classmethod
    def tearDownClass(cls):

        for path, expected in cls.source_hashes.items():

            if sha256(path) != expected:

                raise AssertionError(
                    f"Original evidence modified: {path}"
                )

    def prepare_sample(self, **options):

        sample = self.sample
        event = sample["event"]

        return prompt_v2.prepare_experimental_prompt(
            sample["spec"],
            sample["previous"],
            event["findings"],
            event["iteration"],
            **options
        )

    def test_01_historical_prompt_integrity(self):

        self.assertEqual(
            len(self.inputs),
            10
        )

        sizes = [
            item["baseline_prompt_bytes"]
            for item in self.inputs
        ]

        self.assertEqual(sum(sizes), 67903)
        self.assertEqual(max(sizes), 8712)

        for item in self.inputs:

            self.assertEqual(
                len(
                    item["baseline_prompt"].encode(
                        "utf-8"
                    )
                ),
                item["baseline_prompt_bytes"]
            )

    def test_02_valid_grouped_prompt(self):

        result = self.prepare_sample()

        self.assertEqual(
            result["status"],
            "READY_FOR_PROMPT"
        )

        self.assertEqual(
            result["strategy"],
            "GROUPED"
        )

        self.assertIsInstance(
            result["prompt"],
            str
        )

        self.assertIn(
            prompt_v2.GROUPED_GUIDANCE,
            result["prompt"]
        )

        self.assertEqual(
            result["prompt_sha256"],
            prompt_v2.text_sha256(
                result["prompt"]
            )
        )

        self.assertEqual(
            result["prompt_bytes"],
            len(result["prompt"].encode("utf-8"))
        )

    def test_03_payload_serialization(self):

        result = self.prepare_sample(
            max_bytes=6144
        )

        payload = result["feedback"]["payload"]

        serialized = json.dumps(
            payload,
            ensure_ascii=False,
            indent=2
        )

        suffix = (
            "\nFEEDBACK_JSON:\n"
            + serialized
        )

        self.assertTrue(
            result["prompt"].endswith(suffix)
        )

        self.assertEqual(
            result["payload_bytes"],
            len(serialized.encode("utf-8"))
        )

        self.assertLessEqual(
            result["payload_bytes"],
            6144
        )

        self.assertEqual(
            result["payload_bytes"],
            payload_size(payload)
        )

    def test_04_grouped_prompt_template(self):

        result = self.prepare_sample()

        payload = result["feedback"]["payload"]

        historical = (
            prompt_v2.revision_prompt_laravel(
                self.sample["spec"],
                self.sample["previous"],
                payload
            )
        )

        suffix = (
            "\nFEEDBACK_JSON:\n"
            + json.dumps(
                payload,
                ensure_ascii=False,
                indent=2
            )
        )

        self.assertTrue(
            historical.endswith(suffix)
        )

        expected = (
            historical[:-len(suffix)]
            + prompt_v2.GROUPED_GUIDANCE
            + suffix
        )

        self.assertEqual(
            result["prompt"],
            expected
        )

    def test_05_fallback_prompt_compatibility(self):

        expected_events = {
            ("books", 1),
            ("books", 2),
            ("notes", 2)
        }

        actual_events = set()

        for item in self.inputs:

            event = item["event"]

            budget = payload_size(
                event["feedback"]
            )

            result = (
                prompt_v2.prepare_experimental_prompt(
                    item["spec"],
                    item["previous"],
                    event["findings"],
                    event["iteration"],
                    max_bytes=budget
                )
            )

            if (
                result["strategy"]
                == "BASELINE_FALLBACK"
            ):

                actual_events.add((
                    event["resource"],
                    event["iteration"]
                ))

                self.assertEqual(
                    result["prompt"],
                    item["baseline_prompt"]
                )

                self.assertEqual(
                    result["feedback"]["payload"],
                    event["feedback"]
                )

                self.assertLessEqual(
                    result["payload_bytes"],
                    budget
                )

        self.assertEqual(
            actual_events,
            expected_events
        )

    def test_06_terminal_status_protection(self):

        for status in (
            "LOLOS",
            "BELUM LOLOS",
            "ERROR"
        ):

            with self.subTest(status=status):

                with patch.object(
                    prompt_v2,
                    "render_revision_prompt"
                ) as renderer:

                    result = self.prepare_sample(
                        loop_status=status
                    )

                    self.assertEqual(
                        result["status"],
                        "SKIPPED"
                    )

                    self.assertIsNone(
                        result["prompt"]
                    )

                    self.assertIsNone(
                        result["prompt_sha256"]
                    )

                    renderer.assert_not_called()

    def test_07_maximum_revision_protection(self):

        event = self.sample["event"]

        with patch.object(
            prompt_v2,
            "render_revision_prompt"
        ) as renderer:

            result = (
                prompt_v2.prepare_experimental_prompt(
                    self.sample["spec"],
                    self.sample["previous"],
                    event["findings"],
                    3,
                    max_revisions=3
                )
            )

            self.assertEqual(
                result["status"],
                "SKIPPED"
            )

            self.assertIsNone(
                result["prompt"]
            )

            renderer.assert_not_called()

    def test_08_blocked_prompt_protection(self):

        with patch.object(
            prompt_v2,
            "render_revision_prompt"
        ) as renderer:

            result = self.prepare_sample(
                max_bytes=1
            )

            self.assertEqual(
                result["status"],
                "BLOCKED"
            )

            self.assertIsNone(
                result["prompt"]
            )

            self.assertIsNone(
                result["prompt_bytes"]
            )

            self.assertIsNone(
                result["prompt_sha256"]
            )

            renderer.assert_not_called()

    def test_09_empty_findings_protection(self):

        result = (
            prompt_v2.prepare_experimental_prompt(
                self.sample["spec"],
                self.sample["previous"],
                [],
                0
            )
        )

        self.assertEqual(
            result["status"],
            "BLOCKED"
        )

        self.assertIsNone(
            result["prompt"]
        )

        self.assertEqual(
            result["feedback"]["reason"],
            "NO_ACTIONABLE_FINDINGS"
        )

    def test_10_determinism_and_input_integrity(self):

        original = deepcopy(self.sample)

        first = self.prepare_sample(
            max_groups=5,
            max_bytes=8192
        )

        second = self.prepare_sample(
            max_groups=5,
            max_bytes=8192
        )

        self.assertEqual(first, second)

        self.assertEqual(
            self.sample,
            original
        )

        self.assertIs(
            first["model_called"],
            False
        )

        self.assertIs(
            first["token_budget_verified"],
            False
        )

        self.assertIs(
            first["production_integration"],
            False
        )

    def test_11_historical_template_change_detection(self):

        feedback = self.prepare_sample()[
            "feedback"
        ]

        with patch.object(
            prompt_v2,
            "revision_prompt_laravel",
            return_value="Modified historical template"
        ):

            with self.assertRaisesRegex(
                ValueError,
                "Historical prompt serialization changed"
            ):

                prompt_v2.render_revision_prompt(
                    self.sample["spec"],
                    self.sample["previous"],
                    feedback["payload"],
                    "GROUPED"
                )

    def test_12_actual_t1_strategy_replay(self):

        # Included findings, total prompt bytes,
        # maximum prompt bytes, fallback count.
        expected = {
            "G01": (102, 113336, 16447, 0),
            "G02": (51, 80113, 9186, 0),
            "G03": (73, 93772, 11291, 0),
            "G04": (80, 103032, 12762, 0),
            "G05": (31, 69281, 9186, 3),
            "G06": (108, 115545, 18656, 0)
        }

        evaluations = 0
        total_fallbacks = 0

        for strategy, options in (
            prompt_v2.STRATEGIES.items()
        ):

            max_groups, budget = options

            included = 0
            fallbacks = 0
            sizes = []

            for item in self.inputs:

                event = item["event"]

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

                    original = deepcopy(item)

                    result = (
                        prompt_v2.prepare_experimental_prompt(
                            item["spec"],
                            item["previous"],
                            event["findings"],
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
                        item,
                        original
                    )

                    feedback = result["feedback"]

                    assessment = feedback[
                        "assessment"
                    ]

                    self.assertTrue(
                        assessment["valid"]
                    )

                    self.assertEqual(
                        assessment["omitted_critical_ids"],
                        []
                    )

                    self.assertIs(
                        result["model_called"],
                        False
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
                        result["prompt_sha256"],
                        prompt_v2.text_sha256(
                            result["prompt"]
                        )
                    )

                    self.assertEqual(
                        result["prompt_bytes"],
                        len(
                            result["prompt"].encode(
                                "utf-8"
                            )
                        )
                    )

                    serialized = json.dumps(
                        feedback["payload"],
                        ensure_ascii=False,
                        indent=2
                    )

                    suffix = (
                        "\nFEEDBACK_JSON:\n"
                        + serialized
                    )

                    self.assertTrue(
                        result["prompt"].endswith(
                            suffix
                        )
                    )

                    self.assertEqual(
                        result["payload_bytes"],
                        len(serialized.encode("utf-8"))
                    )

                    if max_bytes is not None:

                        self.assertLessEqual(
                            result["payload_bytes"],
                            max_bytes
                        )

                    if max_groups is not None:

                        self.assertLessEqual(
                            assessment["feedback_units"],
                            max_groups
                        )

                    if feedback["fallback_used"]:

                        self.assertEqual(
                            result["prompt"],
                            item["baseline_prompt"]
                        )

                        fallbacks += 1
                        total_fallbacks += 1

                    else:

                        self.assertIn(
                            prompt_v2.GROUPED_GUIDANCE,
                            result["prompt"]
                        )

                    included += assessment[
                        "included_findings"
                    ]

                    sizes.append(
                        result["prompt_bytes"]
                    )

                    evaluations += 1

            actual = (
                included,
                sum(sizes),
                max(sizes),
                fallbacks
            )

            self.assertEqual(
                actual,
                expected[strategy],
                strategy
            )

        self.assertEqual(
            evaluations,
            60
        )

        self.assertEqual(
            total_fallbacks,
            3
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
