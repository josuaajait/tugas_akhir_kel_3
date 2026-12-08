
import hashlib
import unittest

from copy import deepcopy

from critic_agent.laravel_rules_v4 import (
    analyze_laravel_v4_development
)

from critic_agent.pint import ARGUMENTS

from test_laravel_rules_v4_partial import SPEC


BASE = r"""<?php

namespace App\Http\Controllers;

use App\Models\Widget;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rule;

class WidgetController
{
    public function index()
    {
        return response()->json([], 200);
    }

    public function store(Request $request)
    {
        $validated = $request->validate([
            'name' => ['required', 'string', 'max:100'],
        ]);

        return response()->json(
            Widget::create($validated), 201
        );
    }

    public function show(string $id)
    {
        return response()->json(
            Widget::findOrFail($id), 200
        );
    }

    public function update(Request $request, string $id)
    {
        $widget = Widget::findOrFail($id);

        $validated = $request->validate([
            'name' => ['required', 'string', 'max:100'],
        ]);

        $widget->update($validated);

        return response()->json($widget, 200);
    }

    public function destroy(string $id)
    {
        Widget::findOrFail($id)->delete();

        return response()->noContent();
    }
}
"""

VALIDATE = """$validated = $request->validate([
            'name' => ['required', 'string', 'max:100'],
        ]);"""


class LaravelChecksV4Tests(unittest.TestCase):

    def analyze(self, code=BASE, spec=SPEC, **kwargs):

        return analyze_laravel_v4_development(
            code, spec, **kwargs
        )

    def status(self, result, rule):

        return result["rule_results"][rule]["status"]

    def part(self, result, rule, part):

        return result["rule_results"][rule]["parts"][part]["status"]

    def test_01_baseline(self):

        result = self.analyze()

        self.assertEqual(len(result["rule_results"]), 22)
        self.assertEqual(len(result["implemented_rules"]), 22)

        for rule in result["rule_results"]:

            expected = (
                "NOT_APPLICABLE"
                if rule in {"LV-V03", "LV-V05"}
                else "NOT_EVALUATED"
                if rule == "LV-G01"
                else "COMPLIANT"
            )

            self.assertEqual(
                self.status(result, rule),
                expected,
                rule
            )

        self.assertEqual(
            result["mandatory_status"],
            "MANDATORY_RULES_PASSED"
        )

        self.assertFalse(result["production_ready"])

    def test_02_ineffective_validator(self):

        code = BASE.replace(
            VALIDATE,
            """$validator = Validator::make(
                $request->all(),
                ['name' => ['required', 'string']]
            );
            $validated = $validator->getData();""",
            1
        )

        result = self.analyze(code)

        self.assertEqual(
            self.part(result, "LV-V01", "core"),
            "VIOLATED"
        )

        self.assertEqual(
            self.status(result, "LV-V04"),
            "COMPLIANT"
        )

    def test_03_effective_validator_chain(self):

        code = BASE.replace(
            VALIDATE,
            """$validated = Validator::make(
                $request->all(),
                ['name' => ['required', 'string']]
            )->validate();""",
            1
        )

        result = self.analyze(code)

        self.assertEqual(
            self.status(result, "LV-V01"),
            "COMPLIANT"
        )

        self.assertEqual(
            self.status(result, "LV-I01"),
            "COMPLIANT"
        )

    def test_04_effective_manual_failure(self):

        code = BASE.replace(
            VALIDATE,
            """$validator = Validator::make(
                $request->all(),
                ['name' => ['required', 'string']]
            );

            if ($validator->fails()) {
                return response()->json(
                    $validator->errors(), 422
                );
            }

            $validated = $validator->validated();""",
            1
        )

        result = self.analyze(code)

        self.assertEqual(
            self.part(result, "LV-V01", "core"),
            "COMPLIANT"
        )

        self.assertEqual(
            self.part(result, "LV-V01", "method"),
            "COMPLIANT"
        )

        self.assertEqual(
            self.status(result, "LV-V04"),
            "VIOLATED"
        )

    def test_05_persistence_before_validation(self):

        code = BASE.replace(
            VALIDATE,
            "Widget::create($request->all());\n"
            + VALIDATE,
            1
        )

        result = self.analyze(code)

        self.assertEqual(
            self.part(result, "LV-V01", "core"),
            "VIOLATED"
        )

    def test_06_missing_field(self):

        result = self.analyze(
            BASE.replace(
                "'name' => ['required', 'string', 'max:100'],",
                "",
                1
            )
        )

        self.assertEqual(
            self.status(result, "LV-V02"),
            "VIOLATED"
        )

    def test_07_raw_persistence(self):

        result = self.analyze(
            BASE.replace(
                "Widget::create($validated)",
                "Widget::create($request->all())"
            )
        )

        self.assertEqual(
            self.status(result, "LV-I01"),
            "VIOLATED"
        )

        self.assertNotEqual(
            self.status(result, "LV-I02"),
            "VIOLATED"
        )

    def test_08_raw_input_after_validation(self):

        code = BASE.replace(
            VALIDATE,
            VALIDATE + "\n$name = $request->input('name');",
            1
        )

        result = self.analyze(code)

        self.assertEqual(
            self.status(result, "LV-I02"),
            "VIOLATED"
        )

    def test_09_replaced_validated_data(self):

        code = BASE.replace(
            VALIDATE,
            VALIDATE + "\n$validated = ['name' => 'Test'];",
            1
        )

        result = self.analyze(code)

        self.assertEqual(
            self.status(result, "LV-I01"),
            "VIOLATED"
        )

    def test_10_nullable_applicability(self):

        spec = deepcopy(SPEC)

        spec["fields"][0]["rules"] = [
            "nullable", "string", "max:100"
        ]

        missing = self.analyze(BASE, spec)

        self.assertEqual(
            self.status(missing, "LV-V05"),
            "VIOLATED"
        )

        present = self.analyze(
            BASE.replace(
                "'required', 'string'",
                "'nullable', 'string'"
            ),
            spec
        )

        self.assertEqual(
            self.status(present, "LV-V05"),
            "COMPLIANT"
        )

    def test_11_ambiguous_default_contract(self):

        spec = deepcopy(SPEC)

        spec["fields"][0]["rules"] = [
            "nullable", "string", "max:100"
        ]

        spec["fields"][0]["default"] = "Default"

        result = self.analyze(BASE, spec)

        self.assertEqual(
            self.status(result, "LV-V05"),
            "NOT_EVALUATED"
        )

    def test_12_unique_ignore(self):

        spec = deepcopy(SPEC)

        spec["fields"][0]["rules"].append(
            "unique:widgets,name"
        )

        code = BASE.replace(
            "'name' => ['required', 'string', 'max:100'],",
            "'name' => ['required', 'string', 'max:100', "
            "Rule::unique('widgets', 'name')->ignore($widget)],"
        )

        result = self.analyze(code, spec)

        self.assertEqual(
            self.status(result, "LV-V03"),
            "COMPLIANT"
        )

        result = self.analyze(
            code.replace("ignore($widget)", "ignore($id)"),
            spec
        )

        self.assertEqual(
            self.status(result, "LV-V03"),
            "VIOLATED"
        )

    def test_13_pipe_validation_rules(self):

        code = BASE.replace(
            "['required', 'string', 'max:100']",
            "'required|string|max:100'",
            1
        )

        result = self.analyze(code)

        self.assertEqual(
            self.status(result, "LV-G05"),
            "VIOLATED"
        )

    def test_14_unsupported_control_flow(self):

        code = BASE.replace(
            VALIDATE,
            "if ($request->has('name')) {\n"
            + VALIDATE + "\n}",
            1
        )

        result = self.analyze(code)

        self.assertEqual(
            self.part(result, "LV-V01", "core"),
            "NOT_EVALUATED"
        )

    def test_15_eloquent_lookup(self):

        result = self.analyze(
            BASE.replace(
                "Widget::findOrFail($id), 200",
                "Widget::find($id), 200"
            )
        )

        self.assertEqual(
            self.status(result, "LV-E01"),
            "VIOLATED"
        )

    def test_16_raw_query(self):

        result = self.analyze(
            BASE.replace(
                "return response()->json([], 200);",
                "return response()->json("
                "\\Illuminate\\Support\\Facades\\DB::table("
                "'widgets')->get(), 200);",
                1
            )
        )

        self.assertEqual(
            self.status(result, "LV-E02"),
            "VIOLATED"
        )

    def test_17_mass_mutation(self):

        result = self.analyze(
            BASE.replace(
                "$widget->update($validated);",
                "Widget::where('id', $id)->update($validated);"
            )
        )

        self.assertEqual(
            self.status(result, "LV-E03"),
            "VIOLATED"
        )

    def test_18_pint_binding(self):

        image = "sha256:" + "a" * 64

        pint = {
            "status": "PASSED_STYLE",
            "image_id": image,
            "candidate_sha256": hashlib.sha256(
                BASE.encode("utf-8")
            ).hexdigest(),
            "command": [
                "docker", "run", image,
                *ARGUMENTS,
                "/input/WidgetController.php"
            ],
            "fixers": []
        }

        result = self.analyze(
            pint_result=pint,
            expected_pint_image_id=image
        )

        self.assertEqual(
            self.status(result, "LV-G01"),
            "COMPLIANT"
        )

        pint["status"] = "FAILED_STYLE"
        pint["fixers"] = ["ordered_imports"]

        result = self.analyze(
            pint_result=pint,
            expected_pint_image_id=image
        )

        self.assertEqual(
            self.status(result, "LV-G01"),
            "VIOLATED"
        )

        pint["candidate_sha256"] = "wrong"

        result = self.analyze(
            pint_result=pint,
            expected_pint_image_id=image
        )

        self.assertEqual(
            self.status(result, "LV-G01"),
            "ERROR"
        )

    def test_19_invalid_syntax_applicability(self):

        result = self.analyze(
            "<?php class WidgetController {"
        )

        self.assertEqual(
            self.status(result, "LV-S01"),
            "VIOLATED"
        )

        for rule in ("LV-V03", "LV-V05"):

            self.assertEqual(
                self.status(result, rule),
                "NOT_APPLICABLE"
            )

        self.assertEqual(
            self.status(result, "LV-G01"),
            "NOT_EVALUATED"
        )


    def unique_update(self, rule):
        spec = deepcopy(SPEC)
        spec["fields"][0]["rules"].append("unique:widgets,name")
        code = BASE.replace("'name' => ['required', 'string', 'max:100'],",
                            "'name' => ['required', 'string', 'max:100', " + rule + "],")
        return code, spec

    def test_20_not_found_guard_before_validation(self):
        code, spec = self.unique_update("Rule::unique('widgets', 'name')->ignore($widget)")
        guarded = code.replace("$widget = Widget::findOrFail($id);",
                               "$widget = Widget::find($id);\n\n        if (!$widget) {\n"
                               "            return response()->json(['error' => 'Not found'], 404);\n        }")
        result = self.analyze(guarded, spec)
        self.assertEqual(self.part(result, "LV-V01", "core"), "COMPLIANT")
        self.assertEqual(self.status(result, "LV-V03"), "COMPLIANT")
        # A guard that does not end the request is still unsupported flow.
        open_guard = guarded.replace("return response()->json(['error' => 'Not found'], 404);", "$widget = null;")
        self.assertEqual(self.part(self.analyze(open_guard, spec), "LV-V01", "core"), "NOT_EVALUATED")

    def test_21_unimported_rule(self):
        code, spec = self.unique_update("Rule::unique('widgets', 'name')->ignore($widget)")
        result = self.analyze(code.replace("use Illuminate\\Validation\\Rule;\n", ""), spec)
        self.assertEqual(self.status(result, "LV-V03"), "VIOLATED")
        self.assertIn("not imported", result["rule_results"]["LV-V03"]["reason"])

    def test_22_concatenated_string_unique(self):
        code, spec = self.unique_update("'unique:widgets,name,' . $widget->id")
        self.assertEqual(self.status(self.analyze(code, spec), "LV-V03"), "VIOLATED")


if __name__ == "__main__":

    unittest.main(verbosity=2)