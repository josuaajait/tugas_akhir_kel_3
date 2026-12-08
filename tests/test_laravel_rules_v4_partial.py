
import unittest

from critic_agent.laravel_rules_v4 import (
    analyze_laravel_v4_partial,
    IMPLEMENTED_RULES
)

from critic_agent.laravel_policy_v4 import (
    RULE_IDS,
    MANDATORY_RULES,
    ADVISORY_RULES,
    MIXED_RULES,
    new_rule_results,
    mandatory_status
)


SPEC = {
    "spec_id": "widgets_smoke",
    "spec_version": "1.0",
    "resource": "widgets",
    "model": "Widget",
    "controller": "WidgetController",
    "fields": [
        {
            "name": "name",
            "type": "string",
            "rules": [
                "required",
                "string",
                "max:100"
            ]
        }
    ],
    "operations": {
        "index": {
            "success_status": 200
        },
        "store": {
            "success_status": 201,
            "validation_error_status": 422
        },
        "show": {
            "success_status": 200,
            "not_found_status": 404
        },
        "update": {
            "success_status": 200,
            "validation_error_status": 422,
            "not_found_status": 404
        },
        "destroy": {
            "success_status": 204,
            "not_found_status": 404
        }
    }
}


BASE = r"""<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;

class WidgetController
{
    public function index()
    {
        return response()->json([], 200);
    }

    public function store(Request $request)
    {
        return response()->json([], 201);
    }

    public function show(string $id)
    {
        return response()->json([], 200);
    }

    public function update(
        Request $request,
        string $id
    ) {
        return response()->json([], 200);
    }

    public function destroy(string $id)
    {
        return response()->noContent();
    }
}
"""


class LaravelV4PartialTests(unittest.TestCase):

    def analyze(self, code=BASE):

        return analyze_laravel_v4_partial(
            code, SPEC
        )

    def status(self, result, rule):

        return result["rule_results"][rule]["status"]

    def test_01_rule_policy(self):

        self.assertEqual(len(RULE_IDS), 22)

        self.assertEqual(
            len(MANDATORY_RULES), 8
        )

        self.assertEqual(
            len(ADVISORY_RULES), 12
        )

        self.assertEqual(
            len(MIXED_RULES), 2
        )

        self.assertFalse(
            MANDATORY_RULES & ADVISORY_RULES
        )

    def test_02_partial_baseline(self):

        result = self.analyze()

        self.assertEqual(
            len(result["rule_results"]), 22
        )

        self.assertEqual(
            len(IMPLEMENTED_RULES), 10
        )

        for rule in IMPLEMENTED_RULES:

            self.assertEqual(
                self.status(result, rule),
                "COMPLIANT",
                rule
            )

        for rule in RULE_IDS - IMPLEMENTED_RULES:

            self.assertEqual(
                self.status(result, rule),
                "NOT_EVALUATED",
                rule
            )

        self.assertFalse(
            result["production_ready"]
        )

    def test_03_invalid_syntax(self):

        result = self.analyze(
            "<?php class WidgetController {"
        )

        self.assertEqual(
            self.status(result, "LV-S01"),
            "VIOLATED"
        )

        for rule in RULE_IDS - {"LV-S01"}:

            self.assertEqual(
                self.status(result, rule),
                "NOT_EVALUATED"
            )

    def test_04_wrong_namespace(self):

        result = self.analyze(
            BASE.replace(
                "App\\Http\\Controllers",
                "App\\Controllers"
            )
        )

        self.assertEqual(
            self.status(result, "LV-S02"),
            "VIOLATED"
        )

    def test_05_wrong_class(self):

        result = self.analyze(
            BASE.replace(
                "class WidgetController",
                "class OtherController"
            )
        )

        self.assertEqual(
            self.status(result, "LV-S03"),
            "VIOLATED"
        )

        self.assertEqual(
            self.status(result, "LV-R01"),
            "NOT_EVALUATED"
        )

    def test_06_missing_action(self):

        result = self.analyze(
            BASE.replace(
                "function index()",
                "function listing()"
            )
        )

        self.assertEqual(
            self.status(result, "LV-S04"),
            "VIOLATED"
        )

        self.assertEqual(
            self.status(result, "LV-R01"),
            "COMPLIANT"
        )

        self.assertEqual(
            self.status(result, "LV-S07"),
            "COMPLIANT"
        )

    def test_07_static_advisory_part(self):

        result = self.analyze(
            BASE.replace(
                "public function index",
                "public static function index"
            )
        )

        parts = result["rule_results"][
            "LV-S05"
        ]["parts"]

        self.assertEqual(
            parts["public"]["status"],
            "COMPLIANT"
        )

        self.assertEqual(
            parts["non-static"]["status"],
            "VIOLATED"
        )

    def test_08_private_mandatory_part(self):

        result = self.analyze(
            BASE.replace(
                "public function show",
                "private function show"
            )
        )

        parts = result["rule_results"][
            "LV-S05"
        ]["parts"]

        self.assertEqual(
            parts["public"]["status"],
            "VIOLATED"
        )

        self.assertEqual(
            parts["non-static"]["status"],
            "COMPLIANT"
        )

        self.assertEqual(
            result["mandatory_status"],
            "MANDATORY_RULES_FAILED"
        )

    def test_09_html_method_and_return_type(self):

        code = BASE.replace(
            "public function index()",
            "public function index(): mixed"
        )

        code = code.rsplit("}", 1)[0] + """
    public function edit(string $id)
    {
        return response()->json([], 200);
    }
}
"""

        result = self.analyze(code)

        self.assertEqual(
            self.status(result, "LV-S06"),
            "VIOLATED"
        )

        self.assertEqual(
            self.status(result, "LV-S07"),
            "COMPLIANT"
        )

    def test_10_debug_and_response(self):

        result = self.analyze(
            BASE.replace(
                "return response()->json([], 200);",
                "dd('debug');\n"
                "return response()->json([], 200);",
                1
            )
        )

        self.assertEqual(
            self.status(result, "LV-R01"),
            "COMPLIANT"
        )

        self.assertEqual(
            self.status(result, "LV-R02"),
            "VIOLATED"
        )

    def test_11_wrong_response_and_env(self):

        result = self.analyze(
            BASE.replace(
                "return response()->json([], 200);",
                "$value = env('TEST');\n"
                "return response([], 200);",
                1
            )
        )

        self.assertEqual(
            self.status(result, "LV-R01"),
            "VIOLATED"
        )

        self.assertEqual(
            self.status(result, "LV-R03"),
            "VIOLATED"
        )

    def test_12_no_assessable_actions(self):

        result = self.analyze(
            r"""<?php
namespace App\Http\Controllers;
class WidgetController {}
"""
        )

        self.assertEqual(
            self.status(result, "LV-S04"),
            "VIOLATED"
        )

        self.assertEqual(
            self.status(result, "LV-R01"),
            "NOT_EVALUATED"
        )

        self.assertEqual(
            self.status(result, "LV-S05"),
            "NOT_EVALUATED"
        )

    def test_13_nested_return_not_assumed_pass(self):

        result = self.analyze(
            BASE.replace(
                "return response()->json([], 200);",
                "$callback = function () { "
                "return 123; };\n"
                "return response()->json([], 200);",
                1
            )
        )

        self.assertEqual(
            self.status(result, "LV-R01"),
            "NOT_EVALUATED"
        )

    def test_14_mandatory_policy(self):

        results = new_rule_results()

        for rule in MANDATORY_RULES:

            results[rule]["status"] = "COMPLIANT"

        results["LV-V05"]["status"] = "NOT_APPLICABLE"

        results["LV-S05"]["parts"][
            "public"
        ]["status"] = "COMPLIANT"

        results["LV-V01"]["parts"][
            "core"
        ]["status"] = "COMPLIANT"

        results["LV-S04"]["status"] = "VIOLATED"

        results["LV-S05"]["parts"][
            "non-static"
        ]["status"] = "VIOLATED"

        self.assertEqual(
            mandatory_status(results),
            "MANDATORY_RULES_PASSED"
        )

        results["LV-V01"]["parts"][
            "core"
        ]["status"] = "NOT_EVALUATED"

        self.assertEqual(
            mandatory_status(results),
            "MANDATORY_CHECKS_INCOMPLETE"
        )

        results["LV-V01"]["parts"][
            "core"
        ]["status"] = "VIOLATED"

        self.assertEqual(
            mandatory_status(results),
            "MANDATORY_RULES_FAILED"
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
