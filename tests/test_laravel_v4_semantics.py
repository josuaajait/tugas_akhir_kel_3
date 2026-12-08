import unittest
from copy import deepcopy

from critic_agent.laravel_rules_v4 import analyze_laravel_v4_development

from test_laravel_checks_v4 import BASE, VALIDATE
from test_laravel_rules_v4_partial import SPEC


class LaravelV4SemanticTests(unittest.TestCase):
    def rules(self, code=BASE, spec=SPEC):
        return analyze_laravel_v4_development(code, spec)["rule_results"]

    def store_validation(self, code):
        return BASE.replace(VALIDATE, code, 1)

    def unique_rule(self, unique):
        spec = deepcopy(SPEC)
        spec["fields"][0]["rules"].append("unique:widgets,name")
        code = BASE.replace(
            "'name' => ['required', 'string', 'max:100'],",
            f"'name' => ['required', 'string', 'max:100', {unique}],",
        )
        return code, spec

    def test_numeric_filter_is_not_a_validation_response(self):
        code = BASE.replace("response()->json([], 200)", "response()->json(Widget::where('name', 422)->get())")
        result = self.rules(code)
        self.assertEqual(result["LV-V04"]["status"], "COMPLIANT")

    def test_failure_guard_uses_status_argument_and_negated_passes(self):
        declaration = """$validator = Validator::make($request->all(), ['name' => ['required', 'string']]);
            if (!$validator->passes()) {
                return response()->json(['errors' => $validator->errors()], status: 422);
            }
            $validated = $validator->validated();"""
        guarded = self.rules(self.store_validation(declaration))
        self.assertEqual(guarded["LV-V01"]["status"], "COMPLIANT")
        self.assertEqual(guarded["LV-V04"]["status"], "VIOLATED")
        as_payload = BASE.replace("Widget::create($validated), 201", "422, 201")
        self.assertNotEqual(self.rules(as_payload)["LV-V04"]["status"], "VIOLATED")

    def test_ignored_validator_result_leaves_core_invalid(self):
        setup = """$validator = Validator::make($request->all(), ['name' => ['required', 'string']]);
            BODY
            $validated = $validator->getData();"""
        for body in ("$ignored = $validator->passes();", "if ($validator->fails()) {}"):
            with self.subTest(body=body):
                result = self.rules(self.store_validation(setup.replace("BODY", body)))
                self.assertEqual(result["LV-V01"]["parts"]["core"]["status"], "VIOLATED")
                self.assertEqual(result["LV-V04"]["status"], "COMPLIANT")

    def test_ignored_throwing_validation_return_still_validates(self):
        code = self.store_validation(VALIDATE.replace("$validated = ", ""))
        code = code.replace("Widget::create($validated)", "Widget::create($request->all())")
        result = self.rules(code)
        self.assertEqual(result["LV-V01"]["status"], "COMPLIANT")
        self.assertEqual(result["LV-I01"]["status"], "VIOLATED")
        self.assertEqual(result["LV-I02"]["status"], "COMPLIANT")

    def test_raw_write_before_validation_is_core_failure_without_duplicate(self):
        code = self.store_validation("Widget::create($request->all());\n" + VALIDATE)
        result = self.rules(code)
        self.assertEqual(result["LV-V01"]["parts"]["core"]["status"], "VIOLATED")
        self.assertEqual(result["LV-I02"]["status"], "COMPLIANT")

    def test_validator_alias_and_safe_container_provenance(self):
        code = self.store_validation("""$validator = Validator::make($request->all(), ['name' => ['required']]);
            $alias = $validator;
            $safe = $alias->safe();
            $validated = $safe->only(['name']);""")
        result = self.rules(code)
        self.assertEqual(result["LV-V01"]["parts"]["core"]["status"], "COMPLIANT")
        self.assertEqual(result["LV-V01"]["parts"]["method"]["status"], "VIOLATED")
        self.assertEqual(result["LV-I01"]["status"], "COMPLIANT")

    def test_validated_alias_survives_original_variable_reassignment(self):
        code = self.store_validation(VALIDATE + "\n$snapshot = $validated;\n$validated = ['name' => 'constant'];")
        aliased = code.replace("Widget::create($validated)", "Widget::create($snapshot)")
        self.assertEqual(self.rules(aliased)["LV-I01"]["status"], "COMPLIANT")
        self.assertEqual(self.rules(code)["LV-I01"]["status"], "VIOLATED")

    def test_offset_mutation_invalidates_the_validated_data_claim(self):
        code = self.store_validation(VALIDATE + "\n$validated['name'] = $request->name;")
        result = self.rules(code)
        self.assertNotEqual(result["LV-I01"]["status"], "COMPLIANT")
        self.assertEqual(result["LV-I02"]["status"], "VIOLATED")

    def test_reassignment_by_reference_is_not_assumed_safe(self):
        code = self.store_validation(VALIDATE + "\n$alias =& $validated; $alias = $request->all();")
        result = self.rules(code)
        self.assertEqual(result["LV-I01"]["status"], "NOT_EVALUATED")
        self.assertEqual(result["LV-V01"]["parts"]["core"]["status"], "NOT_EVALUATED")

    def test_request_parameter_and_raw_variable_aliases(self):
        code = self.store_validation("$alias = $input;\n" + VALIDATE.replace("$request", "$alias"))
        code = code.replace("store(Request $request)", "store(Request $input)")
        code = code.replace("return response()->json(\n            Widget::create($validated)",
                            "$raw = $input->only(['name']);\n        return response()->json(\n            Widget::create($raw)")
        result = self.rules(code)
        self.assertEqual(result["LV-I01"]["status"], "VIOLATED")
        self.assertEqual(result["LV-I02"]["status"], "VIOLATED")
        self.assertEqual(result["LV-S07"]["status"], "VIOLATED")

    def test_request_user_is_not_an_input_read(self):
        code = self.store_validation(VALIDATE + "\n$user = $request->user();")
        self.assertEqual(self.rules(code)["LV-I02"]["status"], "COMPLIANT")

    def test_instance_attributes_and_save_provenance(self):
        validated = BASE.replace("$widget->update($validated);", "$widget->name = $validated['name']; $widget->save();")
        self.assertEqual(self.rules(validated)["LV-I01"]["status"], "COMPLIANT")
        self.assertEqual(self.rules(validated)["LV-E03"]["status"], "COMPLIANT")
        raw = validated.replace("$widget->name = $validated['name'];", "$widget->name = $request->name;")
        self.assertEqual(self.rules(raw)["LV-I01"]["status"], "VIOLATED")

    def test_query_alias_and_model_reassignment(self):
        code = BASE.replace("Widget::findOrFail($id)->delete();", """
            $model = Widget::findOrFail($id);
            $replacement = Widget::whereKey($id);
            $model = $replacement;
            $model->delete();""")
        result = self.rules(code)
        self.assertEqual(result["LV-E01"]["status"], "COMPLIANT")
        self.assertEqual(result["LV-E03"]["status"], "VIOLATED")
        instance = code.replace("$model = $replacement;", "$alias = $model;").replace("$model->delete();", "$alias->delete();")
        self.assertEqual(self.rules(instance)["LV-E03"]["status"], "COMPLIANT")

    def test_first_or_fail_after_builder_alias_has_route_scope(self):
        code = BASE.replace("return response()->json(\n            Widget::findOrFail($id), 200",
                            "$query = Widget::query();\n        $scoped = $query->whereKey($id);\n"
                            "        return response()->json(\n            $scoped->firstOrFail(), 200")
        self.assertEqual(self.rules(code)["LV-E01"]["status"], "COMPLIANT")
        unscoped = code.replace("$scoped = $query->whereKey($id);", "$scoped = $query;")
        self.assertEqual(self.rules(unscoped)["LV-E01"]["status"], "NOT_EVALUATED")

    def test_unique_target_and_ignore_provenance(self):
        for table, field in (("widgets", "description"), ("users", "name")):
            with self.subTest(table=table, field=field):
                code, spec = self.unique_rule(f"Rule::unique('{table}', '{field}')->ignore($widget)")
                self.assertEqual(self.rules(code, spec)["LV-V03"]["status"], "VIOLATED")
        code, spec = self.unique_rule("Rule::unique('widgets', 'name')->ignore($key)")
        code = code.replace("$widget = Widget::findOrFail($id);", "$widget = Widget::findOrFail($id); $key = $widget->getKey();")
        self.assertEqual(self.rules(code, spec)["LV-V03"]["status"], "COMPLIANT")
        raw = code.replace("$key = $widget->getKey();", "$key = $request->input('id');")
        self.assertEqual(self.rules(raw, spec)["LV-V03"]["status"], "VIOLATED")

    def test_omitted_unique_field_is_applicable_but_attributed_to_field_coverage(self):
        code, spec = self.unique_rule("Rule::unique('widgets', 'name')->ignore($widget)")
        code = code.replace("'name' => ['required', 'string', 'max:100', Rule::unique('widgets', 'name')->ignore($widget)],", "")
        result = self.rules(code, spec)
        self.assertEqual(result["LV-V02"]["status"], "VIOLATED")
        self.assertEqual(result["LV-V03"]["status"], "NOT_EVALUATED")
        self.assertIn("LV-V02", result["LV-V03"]["reason"])

    def test_rules_local_array_alias_and_dynamic_key(self):
        local = "$rules = array('name' => array('required', 'string')); $alias = $rules; " \
                "$validated = $request->validate($alias);"
        result = self.rules(self.store_validation(local))
        self.assertEqual(result["LV-V02"]["status"], "COMPLIANT")
        self.assertEqual(result["LV-G05"]["status"], "COMPLIANT")
        dynamic = local.replace("'name' =>", "$field =>")
        self.assertEqual(self.rules(self.store_validation(dynamic))["LV-V02"]["status"], "VIOLATED")

    def test_unknown_flow_retains_explicit_coverage_and_line(self):
        code = self.store_validation("try { " + VALIDATE + r" } catch (\Throwable $error) {}")
        result = self.rules(code)
        core = result["LV-V01"]["parts"]["core"]
        self.assertEqual(core["status"], "NOT_EVALUATED")
        self.assertEqual(core["observations"][0]["method"], "store")
        self.assertIsInstance(core["observations"][0]["line"], int)

    def test_bracketed_namespace_keeps_type_and_database_aliases(self):
        code = BASE.replace(r"namespace App\Http\Controllers;", r"namespace App\Http\Controllers {")
        code = code.replace(r"use Illuminate\Http\Request;", r"use Illuminate\Http\Request as ApiRequest;")
        code = code.replace("Request $request", "ApiRequest $request") + "}\n"
        result = self.rules(code)
        self.assertEqual(result["LV-S02"]["status"], "COMPLIANT")
        self.assertEqual(result["LV-S07"]["status"], "COMPLIANT")
        self.assertEqual(result["LV-V01"]["parts"]["core"]["status"], "COMPLIANT")
        code = code.replace(r"use App\Models\Widget;", "use App\\Models\\Widget;\n"
                            "use Illuminate\\Support\\Facades\\DB as QueryDatabase;")
        code = code.replace("response()->json([], 200)", "response()->json(QueryDatabase::table('widgets')->get(), 200)")
        self.assertEqual(self.rules(code)["LV-E02"]["status"], "VIOLATED")

    def test_runtime_alias_and_indirect_call_reporting(self):
        code = BASE.replace(r"namespace App\Http\Controllers;",
                            "namespace App\\Http\\Controllers;\nuse function env as readConfig;")
        code = code.replace("return response()->json([], 200);", "readConfig('SETTING'); return response()->json([], 200);")
        self.assertEqual(self.rules(code)["LV-R03"]["status"], "VIOLATED")
        indirect = code.replace("readConfig('SETTING');", "$callback();")
        self.assertEqual(self.rules(indirect)["LV-R03"]["status"], "NOT_EVALUATED")


if __name__ == "__main__":
    unittest.main()
