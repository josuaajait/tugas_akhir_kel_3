import json
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

from critic_agent.laravel_rules import analyze_laravel, RULES, RULESET_ID
from test_foundation import SPEC, temporary_directory

FIXTURE = (Path(__file__).parent/'fixtures'/'laravel'/'ProductController.php').read_text(encoding='utf-8')
STORE = """        $validated = $request->validate([
            'name' => ['required', 'string', 'max:100'],
            'price' => ['required', 'integer', 'min:0'],
            'sku' => ['required', 'string', 'unique:products,sku'],
        ]);

        return response()->json(['data' => Product::create($validated)], 201);"""
SHOW = "        return response()->json(['data' => Product::findOrFail($id)], 200);"
IGNORE = "Rule::unique('products', 'sku')->ignore($product)"
DESTROY = "        Product::findOrFail($id)->delete();"
FIND_SHOW = ("        $product = Product::find($id);\n        if ($product === null) {\n"
             "            return response()->json([], 404);\n        }\n\n"
             "        return response()->json(['data' => $product], 200);")

# (rule, old text, replacement) — each mutation of the compliant fixture breaks exactly the named rule.
MUTATIONS = [
    ('LV-S01', 'public function index()', 'public function index('),
    ('LV-S02', 'namespace App\\Http\\Controllers;', 'namespace App\\Controllers;'),
    ('LV-S03', 'class ProductController', 'class ItemController'),
    ('LV-S04', 'public function index()', 'public function listing()'),
    ('LV-S05', 'public function show(', 'protected function show('),
    ('LV-S06', '    /**\n     * Display the specified resource.',
     "    public function edit(string $id)\n    {\n        return response()->json([], 200);\n    }\n\n"
     "    /**\n     * Display the specified resource."),
    ('LV-S07', 'show(string $id)', 'show($id)'),
    ('LV-S07', 'update(Request $request, string $id)', 'update(Request $request, int $id)'),
    ('LV-S07', 'use Illuminate\\Http\\Request;', 'use Other\\Request;'),
    ('LV-V01', STORE, "        if (! $request->has('name')) {\n            return response()->json([], 400);\n        }\n\n"
                      "        return response()->json(['data' => Product::create($request->only('name', 'price', 'sku'))], 201);"),
    ('LV-V01', STORE, "        $product = Product::create($request->all());\n"
                      "        $request->validate(['name' => ['required'], 'price' => ['required'], 'sku' => ['required']]);\n\n"
                      "        return response()->json(['data' => $product], 201);"),
    ('LV-V02', "            'price' => ['required', 'integer', 'min:0'],\n            'sku' => ['required', 'string', 'unique:products,sku'],",
     "            'sku' => ['required', 'string', 'unique:products,sku'],"),
    ('LV-V03', IGNORE, "Rule::unique('products', 'sku')->ignore($id)"),
    ('LV-V03', IGNORE, "Rule::unique('products', 'sku')->ignore($request->input('id'))"),
    ('LV-V03', IGNORE, "'unique:products,sku'"),
    ('LV-V04', STORE, "        try {\n" + STORE + "\n        } catch (\\Illuminate\\Validation\\ValidationException $e) {\n"
                      "            return response()->json(['errors' => $e->errors()], 422);\n        }"),
    ('LV-I01', 'Product::create($validated)', 'Product::create($request->all())'),
    ('LV-I01', '$product->update($validated);', '$product->update($request->only(\'name\', \'price\', \'sku\'));'),
    ('LV-I02', "        return response()->json(['data' => Product::create($validated)], 201);",
     "        $validated['name'] = $request->input('name');\n\n"
     "        return response()->json(['data' => Product::create($validated)], 201);"),
    ('LV-E01', SHOW, "        $product = Product::find($id);\n        if ($product === null) {\n"
                     "            return response()->json([], 404);\n        }\n\n"
                     "        return response()->json(['data' => $product], 200);"),
    ('LV-E01', DESTROY, "        abort_unless(Product::whereKey($id)->exists(), 404);\n        Product::findOrFail($id)->delete();"),
    ('LV-E02', "Product::all()", "\\Illuminate\\Support\\Facades\\DB::table('products')->get()"),
    ('LV-E02', "Product::all()", "Product::whereRaw('price > 0')->get()"),
    ('LV-E03', DESTROY, "        Product::findOrFail($id);\n        Product::where('id', $id)->delete();"),
    ('LV-R01', SHOW, "        echo json_encode(['data' => Product::findOrFail($id)]);"),
    ('LV-R01', SHOW, "        return Product::findOrFail($id);"),
    ('LV-R02', SHOW, "        dd(Product::findOrFail($id));\n" + SHOW),
    ('LV-R02', SHOW, "        $product = Product::findOrFail($id);\n        exit;"),
    ('LV-R03', SHOW, "        $limit = env('API_LIMIT');\n" + SHOW),
    ('LV-G05', "'name' => ['required', 'string', 'max:100'],\n            'price' => ['required', 'integer', 'min:0'],\n            'sku' => ['required', 'string', 'unique:products,sku'],",
     "'name' => 'required|string|max:100',\n            'price' => ['required', 'integer', 'min:0'],\n            'sku' => ['required', 'string', 'unique:products,sku'],"),
]


@unittest.skipUnless(shutil.which('php'), 'PHP not available')
class LaravelRuleTests(unittest.TestCase):
    def test_compliant_fixture_passes_every_rule(self):
        result = analyze_laravel(FIXTURE, SPEC)
        self.assertEqual(result['findings'], [])
        self.assertEqual((result['status'], result['ruleset'], result['structure_ok']),
                         ('RULES_PASSED', RULESET_ID, True))

    def test_each_mutation_is_detected_with_rule_metadata(self):
        for rule, old, new in MUTATIONS:
            with self.subTest(rule=rule, new=new[:60]):
                self.assertEqual(FIXTURE.count(old), 1, old)
                result = analyze_laravel(FIXTURE.replace(old, new), SPEC)
                checks = {f['check'] for f in result['findings']}
                self.assertIn(rule, checks, result['findings'])
                for finding in result['findings']:
                    self.assertEqual(finding['source'], 'laravel')
                    self.assertEqual(finding['explanation'], RULES[finding['check']][0])
                    self.assertTrue(finding['evidence'])
                    if RULES[finding['check']][1]:
                        self.assertTrue(finding['documentation'].startswith('https://laravel.com/docs/12.x/'))

    def test_every_documented_rule_has_a_detecting_mutation(self):
        covered = {rule for rule, _, _ in MUTATIONS}
        self.assertEqual(set(RULES) - covered, {'LV-V05'})  # dormant: spec v1 makes every field required

    def test_structure_failure_skips_laravel_rules(self):
        result = analyze_laravel(FIXTURE.replace('show(string $id)', 'show($id)').replace(
            "Product::all()", "DB::table('products')->get()"), SPEC)
        self.assertEqual(result['status'], 'STATIC_FAIL')
        self.assertFalse(result['structure_ok'])
        self.assertEqual({f['check'] for f in result['findings']}, {'LV-S07'})

    def test_documented_alternatives_are_accepted(self):
        alternatives = [
            # Validator::make(...)->validate() is the documented automatic-redirection form.
            ("$validated = $request->validate([", "$validated = \\Illuminate\\Support\\Facades\\Validator::make($request->all(), ["),
            # Ignoring the key of the loaded model is documented as well.
            (IGNORE, "Rule::unique('products', 'sku')->ignore($product->id)"),
            # Import aliases resolve to the same classes.
            ("use Illuminate\\Http\\Request;", "use Illuminate\\Http\\Request as HttpRequest;"),
        ]
        for old, new in alternatives:
            with self.subTest(new=new):
                code = FIXTURE.replace(old, new, 1)
                if 'Validator::make' in new:
                    code = code.replace("        ]);\n\n        return response()->json(['data' => Product::create",
                                        "        ])->validate();\n\n        return response()->json(['data' => Product::create", 1)
                if 'HttpRequest' in new:
                    code = code.replace('(Request $request', '(HttpRequest $request')
                self.assertEqual(analyze_laravel(code, SPEC)['findings'], [])

    def test_text_in_comments_and_strings_is_not_code(self):
        code = FIXTURE.replace("     * Display a listing of the resource.",
                               "     * Display a listing of the resource. DB::raw() dd() env() echo")
        code = code.replace("'max:100'", "'max:100', 'regex:/dd\\(|env/'")
        self.assertEqual(analyze_laravel(code, SPEC)['findings'], [])

    def test_candidate_is_tokenized_not_executed(self):
        with temporary_directory() as folder:
            marker = Path(folder)/'executed'
            code = FIXTURE + f"\nfile_put_contents({json.dumps(str(marker))}, 'x');\n"
            analyze_laravel(code, SPEC)
            self.assertFalse(marker.exists())


class LaravelProfileTests(unittest.TestCase):
    def test_initial_prompt_is_user_like_and_uses_stub_signatures(self):
        from critic_agent.laravel_profile import build_prompt_laravel
        from critic_agent.prompts import build_prompt
        prompt = build_prompt_laravel(SPEC)
        self.assertIn('show(string $id), update(Request $request, string $id), destroy(string $id)', prompt)
        self.assertNotIn('show($id)', prompt)
        for word in ('standard', 'best practice', 'Pint', 'PSR', 'standar'):
            self.assertNotIn(word.lower(), prompt.lower())
        self.assertIn('show($id)', build_prompt(SPEC))  # spec-v1 prompt is unchanged

    def test_feedback_orders_structure_behaviour_rules_then_pint(self):
        from critic_agent.laravel_profile import combine_findings, build_feedback_laravel
        static = [{'source': 'laravel', 'check': 'LV-R03', 'location': {'method': 'show'}, 'explanation': 'r',
                   'evidence': 'env'}]
        dynamic = {'summary': {'cases': [{'name': 'test_show_returns_record', 'outcome': 'failure',
                                          'evidence': 'Expected 200'}]}}
        style = [{'source': 'laravel', 'check': 'LV-G01', 'location': {'pint_rule': 'single_quote'},
                  'explanation': 'p', 'evidence': 'diff'}]
        combined = combine_findings(static, dynamic, style)
        self.assertEqual([f.get('check', f['source']) for f in combined], ['dynamic', 'LV-R03', 'LV-G01'])
        feedback = build_feedback_laravel(combined, 1, limit=2)
        self.assertEqual((feedback['total_findings'], len(feedback['findings'])), (3, 2))


class PintTests(unittest.TestCase):
    def test_parse_clean_and_failed_reports(self):
        from critic_agent.pint import parse_pint
        from critic_agent.sandbox import SandboxError
        self.assertEqual(parse_pint(0, b'{"files": []}', 'ProductController.php')['status'], 'PASSED_STYLE')
        report = {'files': [{'name': '/input/ProductController.php',
                             'appliedFixers': ['single_quote', 'blank_line_before_statement'], 'diff': '+x'}]}
        parsed = parse_pint(1, json.dumps(report).encode(), 'ProductController.php')
        self.assertEqual(parsed['fixers'], ['blank_line_before_statement', 'single_quote'])
        for code, body in [(1, b'{"files": []}'), (0, json.dumps(report).encode()), (2, b'{"files": []}'),
                           (1, b'not json'),
                           (1, json.dumps({'files': [{'name': '/input/Other.php', 'appliedFixers': ['x']}]}).encode())]:
            with self.subTest(code=code, body=body[:30]), self.assertRaises(SandboxError):
                parse_pint(code, body, 'ProductController.php')

    def test_findings_use_official_summary_and_configuration(self):
        from critic_agent.pint import pint_findings, explanation_table
        table = explanation_table()
        self.assertEqual(len(table['rules']), 135)
        self.assertEqual(table['pint_version'], '1.32.3')
        findings = pint_findings({'fixers': ['blank_line_before_statement'], 'diff': '@@ +return'}, 'ProductController')
        self.assertEqual(findings[0]['check'], 'LV-G01')
        self.assertIn('An empty line feed must precede any configured statement.', findings[0]['explanation'])
        self.assertIn('"return"', findings[0]['explanation'])
        self.assertEqual(findings[0]['evidence'], '@@ +return')

    def test_runner_isolates_container_and_uses_psr4_file_name(self):
        from critic_agent.pint import PintRunner
        calls = []

        def execute(command, **kwargs):
            calls.append(command)
            if command[:3] == ['docker', 'image', 'inspect']:
                return subprocess.CompletedProcess(command, 0, b'sha256:'+b'b'*64+b'\n', b'')
            if command[:2] == ['docker', 'run']:
                return subprocess.CompletedProcess(command, 0, b'{"files": []}', b'')
            return subprocess.CompletedProcess(command, 0, b'', b'')

        with temporary_directory() as folder, patch('critic_agent.pint.shutil.which', return_value='docker'):
            candidate = Path(folder)/'controller.php'
            candidate.write_text(FIXTURE, encoding='utf-8')
            result = PintRunner(output_root=Path(folder)/'pint', execute=execute).check(candidate, 'ProductController')
        self.assertEqual((result['status'], result['image_id']), ('PASSED_STYLE', 'sha256:'+'b'*64))
        run = next(c for c in calls if c[:2] == ['docker', 'run'])
        for flag in ('--network=none', '--read-only', '--cap-drop=ALL', '--user=10001:10001', '--pull=never'):
            self.assertIn(flag, run)
        self.assertTrue(any(part.endswith('dst=/input/ProductController.php,readonly') for part in run))
        self.assertEqual(run[-1], '/input/ProductController.php')
        self.assertIn('sha256:'+'b'*64, run)
        self.assertEqual(calls[-1][:3], ['docker', 'rm', '--force'])

    def test_unreadable_pint_result_is_environment_error(self):
        from critic_agent.pint import PintRunner

        def execute(command, **kwargs):
            if command[:3] == ['docker', 'image', 'inspect']:
                return subprocess.CompletedProcess(command, 0, b'sha256:'+b'b'*64, b'')
            return subprocess.CompletedProcess(command, 2 if command[:2] == ['docker', 'run'] else 0, b'crash', b'')

        with temporary_directory() as folder, patch('critic_agent.pint.shutil.which', return_value='docker'):
            candidate = Path(folder)/'controller.php'
            candidate.write_text(FIXTURE, encoding='utf-8')
            result = PintRunner(output_root=Path(folder)/'pint', execute=execute).check(candidate, 'ProductController')
        self.assertEqual(result['status'], 'ERROR')


@unittest.skipUnless(shutil.which('php'), 'PHP not available')
class LaravelRulesetV2Tests(unittest.TestCase):
    """laravel-12-v2: one LV-E01 finding per violation; everything else equals v1."""

    def v1_v2(self, code):
        from critic_agent.laravel_rules_v2 import analyze_laravel_v2
        return analyze_laravel(code, SPEC), analyze_laravel_v2(code, SPEC)

    @staticmethod
    def e01(result):
        return [f['evidence'] for f in result['findings'] if f['check'] == 'LV-E01']

    def test_find_with_manual_check_is_reported_once(self):
        v1, v2 = self.v1_v2(FIXTURE.replace(SHOW, FIND_SHOW))
        self.assertEqual(len(self.e01(v1)), 2)
        self.assertEqual(len(self.e01(v2)), 1)
        self.assertIn('Product :: find (', self.e01(v2)[0])
        self.assertEqual((v2['ruleset'], v2['status']), ('laravel-12-v2', 'RULES_FAIL'))

    def test_generic_finding_stays_when_nothing_specific_explains_it(self):
        code = FIXTURE.replace(SHOW, "        return response()->json(['data' => Product::whereKey($id)->get()], 200);")
        v1, v2 = self.v1_v2(code)
        self.assertEqual(self.e01(v2), ['No findOrFail()/firstOrFail() call.'])
        self.assertEqual(v1['findings'], v2['findings'])

    def test_specific_finding_without_generic_is_kept(self):
        v1, v2 = self.v1_v2(FIXTURE.replace(DESTROY, MUTATIONS[[m[1] for m in MUTATIONS].index(DESTROY)][2]))
        self.assertEqual(self.e01(v1), self.e01(v2))
        self.assertEqual(len(self.e01(v2)), 1)

    def test_dedup_is_per_method(self):
        code = FIXTURE.replace(SHOW, FIND_SHOW).replace(
            DESTROY, "        Product::whereKey($id)->first()?->delete();")
        _, v2 = self.v1_v2(code)
        methods = sorted(f['location']['method'] for f in v2['findings'] if f['check'] == 'LV-E01')
        self.assertEqual(methods, ['destroy', 'show'])

    def test_compliant_fixture_and_other_rules_unchanged(self):
        v1, v2 = self.v1_v2(FIXTURE)
        self.assertEqual((v2['status'], v2['findings']), ('RULES_PASSED', []))
        for rule, old, new in MUTATIONS:
            if rule != 'LV-E01':
                a, b = self.v1_v2(FIXTURE.replace(old, new, 1))
                self.assertEqual(a['findings'], b['findings'], rule)
                self.assertEqual(a['status'], b['status'], rule)

    def test_ruleset_hash_is_new_and_v1_unchanged(self):
        from critic_agent import laravel_rules, laravel_rules_v2
        self.assertEqual(laravel_rules.ruleset_sha256(),
                         'be315ead2a87c3991d170683e91043bc28e5daff1f3e9c19ede415b8bb07fc44')
        self.assertNotEqual(laravel_rules_v2.ruleset_sha256(), laravel_rules.ruleset_sha256())


@unittest.skipUnless(shutil.which('php'), 'PHP not available')
class LaravelRulesetV3Tests(unittest.TestCase):
    """laravel-12-v3: a return must be response()->json(...) or response()->noContent(...)."""

    def v2_v3(self, code):
        from critic_agent.laravel_rules_v2 import analyze_laravel_v2
        from critic_agent.laravel_rules_v3 import analyze_laravel_v3
        return analyze_laravel_v2(code, SPEC), analyze_laravel_v3(code, SPEC)

    @staticmethod
    def r01(result):
        return [f['location'] for f in result['findings'] if f['check'] == 'LV-R01']

    def test_plain_response_helper_is_now_a_violation(self):
        v2, v3 = self.v2_v3(FIXTURE.replace(SHOW, "        return response(['data' => Product::findOrFail($id)], 200);"))
        self.assertEqual((v2['status'], self.r01(v2)), ('RULES_PASSED', []))
        self.assertEqual(v3['status'], 'RULES_FAIL')
        self.assertEqual([loc['method'] for loc in self.r01(v3)], ['show'])
        self.assertEqual(v3['ruleset'], 'laravel-12-v3')

    def test_other_response_methods_are_violations(self):
        code = FIXTURE.replace("        return response()->noContent();",
                               "        return response()->make('', 204);")
        _, v3 = self.v2_v3(code)
        self.assertEqual([loc['method'] for loc in self.r01(v3)], ['destroy'])

    def test_fully_qualified_helper_with_json_passes(self):
        _, v3 = self.v2_v3(FIXTURE.replace("return response()->json(['data' => Product::all()], 200);",
                                           "return \\response()->json(['data' => Product::all()], 200);"))
        self.assertEqual((v3['status'], v3['findings']), ('RULES_PASSED', []))

    def test_v1_return_findings_are_not_reported_twice(self):
        v2, v3 = self.v2_v3(FIXTURE.replace(SHOW, "        return json_encode(['data' => Product::findOrFail($id)]);"))
        self.assertEqual(v2['findings'], v3['findings'])

    def test_compliant_fixture_and_every_mutation_match_v2(self):
        for rule, old, new in [(None, '', '')]+MUTATIONS:
            a, b = self.v2_v3(FIXTURE.replace(old, new, 1) if old else FIXTURE)
            self.assertEqual((a['status'], a['findings']), (b['status'], b['findings']), rule)

    def test_older_ruleset_hashes_unchanged(self):
        from critic_agent import laravel_rules, laravel_rules_v2, laravel_rules_v3
        self.assertEqual(laravel_rules.ruleset_sha256(),
                         'be315ead2a87c3991d170683e91043bc28e5daff1f3e9c19ede415b8bb07fc44')
        self.assertEqual(len({laravel_rules.ruleset_sha256(), laravel_rules_v2.ruleset_sha256(),
                              laravel_rules_v3.ruleset_sha256()}), 3)


@unittest.skipUnless(shutil.which('php'), 'PHP not available')
class LaravelLoopTests(unittest.TestCase):
    def run_loop(self, responses, style_results, dynamic_status='PASSED_INTERNAL', max_revisions=1, profile=None):
        from critic_agent.orchestrator import run_products
        from critic_agent.laravel_profile import LARAVEL_PROFILE
        profile = profile or LARAVEL_PROFILE

        class Client:
            model, base_url, timeout = 'qwen2.5:7b-instruct', 'http://localhost:11434', 300

            def __init__(self):
                self.options, self.prompts, self.items = {'temperature': 0.2, 'seed': 42}, [], iter(responses)

            def generate(self, prompt):
                self.prompts.append(prompt)
                return {'done': True, 'response': next(self.items)}

        class Runner:
            image = 'critic-laravel:dev'

            def check_candidate(self, candidate):
                passed = dynamic_status == 'PASSED_INTERNAL'
                return {'status': dynamic_status, 'image_id': 'sha256:'+'a'*64,
                        'summary': {'total': 14, 'passed': 14 if passed else 13, 'failure': 0 if passed else 1,
                                    'error': 0, 'skipped': 0,
                                    'cases': [] if passed else [{'name': 'test_store_creates_record',
                                                                 'outcome': 'failure', 'evidence': 'Expected 201'}]}}

        class Style:
            image = 'critic-pint:dev'

            def __init__(self):
                self.items = iter(style_results)

            def check(self, candidate, controller):
                return next(self.items)

        client = Client()
        with temporary_directory() as folder, patch('critic_agent.orchestrator.run_provenance', return_value={}):
            run = run_products(SPEC, Path(folder), client, Runner(), max_revisions=max_revisions,
                               profile=profile, style_runner=Style())
            history = json.loads((run/'history.json').read_text(encoding='utf-8'))
            manifest = json.loads((run/'run_manifest.json').read_text(encoding='utf-8'))
            feedback = (json.loads((run/'attempts'/'0'/'feedback.json').read_text(encoding='utf-8'))
                        if (run/'attempts'/'0'/'feedback.json').is_file() else None)
        return history, manifest, feedback, client

    def test_lolos_requires_tests_rules_and_pint(self):
        clean = {'status': 'PASSED_STYLE', 'image_id': 'sha256:'+'c'*64, 'fixers': [], 'diff': ''}
        history, manifest, _, client = self.run_loop([FIXTURE], [clean], max_revisions=0)
        self.assertEqual((history['status'], history['stop_reason']), ('LOLOS', 'all_checks_passed'))
        self.assertEqual((manifest['profile'], manifest['ruleset']), ('laravel-12-v3', 'laravel-12-v3'))
        self.assertEqual(manifest['pint_image_id'], 'sha256:'+'c'*64)
        self.assertIn('show(string $id)', client.prompts[0])

    def test_rule_or_pint_violation_with_passing_tests_is_revised(self):
        clean = {'status': 'PASSED_STYLE', 'image_id': 'sha256:'+'c'*64, 'fixers': [], 'diff': ''}
        dirty = {'status': 'FAILED_STYLE', 'image_id': 'sha256:'+'c'*64, 'fixers': ['single_quote'], 'diff': '-"x"\n+\'x\''}
        violating = FIXTURE.replace("Product::all()", "Product::whereRaw('1 = 1')->get()")
        history, _, feedback, client = self.run_loop([violating, FIXTURE], [dirty, clean])
        self.assertEqual(history['attempts'][0]['dynamic_status'], 'PASSED_INTERNAL')
        self.assertEqual({f['check'] for f in feedback['findings']}, {'LV-E02', 'LV-G01'})
        self.assertIn('LV-E02', client.prompts[1])
        self.assertEqual((history['status'], history['revision_count']), ('LOLOS', 1))

    def test_structure_failure_skips_dynamic_and_pint(self):
        history, _, feedback, _ = self.run_loop([FIXTURE.replace('show(string $id)', 'show($id)')], [], max_revisions=0)
        self.assertEqual(history['attempts'][0]['dynamic_status'], 'skipped')
        self.assertNotIn('style_status', history['attempts'][0])
        self.assertEqual(history['status'], 'BELUM LOLOS')

    def test_failed_behaviour_comes_first_in_feedback(self):
        clean = {'status': 'PASSED_STYLE', 'image_id': 'sha256:'+'c'*64, 'fixers': [], 'diff': ''}
        violating = FIXTURE.replace(SHOW, "        $limit = env('X');\n" + SHOW)
        _, _, feedback, _ = self.run_loop([violating, FIXTURE], [clean, clean], dynamic_status='FAILED_INTERNAL')
        self.assertEqual([f['source'] for f in feedback['findings']][:2], ['dynamic', 'laravel'])
        self.assertEqual(feedback['findings'][1]['check'], 'LV-R03')

    def test_pint_environment_error_is_error(self):
        history, _, _, _ = self.run_loop([FIXTURE], [{'status': 'ERROR', 'reason': 'timeout'}], max_revisions=0)
        self.assertEqual((history['status'], history['stop_reason']), ('ERROR', 'environment_error'))

    def test_v1_profile_is_still_selectable_and_recorded(self):
        from critic_agent import laravel_rules
        clean = {'status': 'PASSED_STYLE', 'image_id': 'sha256:'+'c'*64, 'fixers': [], 'diff': ''}
        history, manifest, _, _ = self.run_loop([FIXTURE], [clean], max_revisions=0, profile='laravel-12-v1')
        self.assertEqual(history['status'], 'LOLOS')
        self.assertEqual((manifest['profile'], manifest['ruleset'], manifest['ruleset_sha256']),
                         ('laravel-12-v1', 'laravel-12-v1', laravel_rules.ruleset_sha256()))

    def test_v2_feedback_counts_find_once(self):
        clean = {'status': 'PASSED_STYLE', 'image_id': 'sha256:'+'c'*64, 'fixers': [], 'diff': ''}
        _, _, feedback, _ = self.run_loop([FIXTURE.replace(SHOW, FIND_SHOW), FIXTURE], [clean, clean])
        self.assertEqual([f['check'] for f in feedback['findings']], ['LV-E01'])
        self.assertEqual(feedback['total_findings'], 1)

    def test_laravel_profile_requires_pint_runner(self):
        from critic_agent.orchestrator import run_products
        with self.assertRaises(ValueError):
            run_products(SPEC, Path('unused'), object(), object(), profile='laravel-12-v1')


@unittest.skipUnless(shutil.which('php'), 'PHP not available')
class LocalPintCrossCheck(unittest.TestCase):
    """Optional: compliant fixtures must also be Pint-clean when a local pinned Pint is provided."""

    def test_fixture_is_pint_clean(self):
        import os
        pint = os.environ.get('CRITIC_LOCAL_PINT')
        if not pint:
            self.skipTest('Set CRITIC_LOCAL_PINT to a pinned vendor/bin/pint to run this cross-check.')
        with temporary_directory() as folder:
            path = Path(folder)/'ProductController.php'
            path.write_bytes(FIXTURE.encode('utf-8'))
            env = {k: v for k, v in os.environ.items() if k not in ('AI_AGENT', 'CLAUDECODE')}
            result = subprocess.run(['php', pint, '--test', '--no-config', '--preset=laravel', '--format=json', str(path)],
                                    capture_output=True, env=env)
            self.assertEqual(result.returncode, 0, result.stdout)


@unittest.skipUnless(shutil.which('php'), 'PHP not available')
class SometimesFieldTests(unittest.TestCase):
    def test_sometimes_field_is_not_reported_as_optional_without_nullable(self):
        import copy
        from critic_agent.laravel_profile import ANALYZERS
        spec = copy.deepcopy(SPEC)
        spec['fields'][1] = {'name': 'price', 'type': 'integer', 'rules': ['sometimes', 'integer', 'min:0'], 'default': 0}
        code = FIXTURE.replace("'price' => ['required', 'integer', 'min:0']", "'price' => ['sometimes', 'integer', 'min:0']")
        self.assertIn('LV-V05', [f['check'] for f in analyze_laravel(code, spec)['findings']])  # pinned rule alone
        for analyze in ANALYZERS.values():
            self.assertNotIn('LV-V05', [f['check'] for f in analyze(code, spec)['findings']])


if __name__ == '__main__':
    unittest.main()
