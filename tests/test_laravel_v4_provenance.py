import unittest

from critic_agent.laravel_rules_v4 import analyze_laravel_v4_development

from test_laravel_checks_v4 import BASE, VALIDATE
from test_laravel_rules_v4_partial import SPEC


class LaravelV4PrematureWriteProvenanceTests(unittest.TestCase):
    def rules(self, code):
        return analyze_laravel_v4_development(code, SPEC)["rule_results"]

    def test_premature_raw_write_has_independent_provenance_evidence(self):
        code = BASE.replace(VALIDATE, "Widget::create($request->all());\n" + VALIDATE, 1)
        result = self.rules(code)
        self.assertEqual(result["LV-V01"]["parts"]["core"]["status"], "VIOLATED")
        self.assertEqual(result["LV-I01"]["status"], "VIOLATED")
        self.assertEqual(result["LV-I01"]["findings"][0]["location"]["method"], "store")
        self.assertEqual(result["LV-I02"]["status"], "COMPLIANT")

    def test_get_data_from_unused_validator_is_unvalidated(self):
        setup = """$validator = Validator::make($request->all(), ['name' => ['required', 'string']]);
            $validated = $validator->getData();"""
        result = self.rules(BASE.replace(VALIDATE, setup, 1))
        self.assertEqual(result["LV-V01"]["parts"]["core"]["status"], "VIOLATED")
        self.assertEqual(result["LV-I01"]["status"], "VIOLATED")

    def test_premature_opaque_payload_remains_unresolved(self):
        code = BASE.replace(VALIDATE, "Widget::create(externalPayload());\n" + VALIDATE, 1)
        result = self.rules(code)
        self.assertEqual(result["LV-V01"]["parts"]["core"]["status"], "VIOLATED")
        self.assertEqual(result["LV-I01"]["status"], "NOT_EVALUATED")

    def test_validated_write_keeps_confirmed_provenance(self):
        self.assertEqual(self.rules(BASE)["LV-I01"]["status"], "COMPLIANT")
