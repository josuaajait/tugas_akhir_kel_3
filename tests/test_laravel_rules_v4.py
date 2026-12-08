"""laravel-12-v4: detector for the frozen rubric v4 (docs/rancangan-detektor-laravel-12-v4.md)."""
import re
import shutil
import unittest

import test_laravel_rules as base
from test_laravel_rules import FIXTURE, SPEC, MUTATIONS, SHOW, IGNORE

EDIT = ('    /**\n     * Display the specified resource.',
        "    public function edit(string $id)\n    {\n        return response()->json([], 200);\n    }\n\n"
        "    /**\n     * Display the specified resource.")
FIND_UPDATE = ("$product = Product::findOrFail($id);\n        $validated",
               "$product = Product::find($id);\n        if (! $product) {\n"
               "            return response()->json([], 404);\n        }\n        $validated")
CLEAN = {'status': 'PASSED_STYLE', 'image_id': 'sha256:'+'c'*64, 'fixers': [], 'diff': ''}
DIRTY = {'status': 'FAILED_STYLE', 'image_id': 'sha256:'+'c'*64, 'fixers': ['single_quote'], 'diff': '-"x"\n+\'x\''}


def analyze(code):
    from critic_agent.laravel_profile import ANALYZERS
    return ANALYZERS['laravel-12-v4'](code, SPEC)


def without_writes(code):
    return re.sub(r'\n    public function (store|update)\(.*?\n    }\n', '\n', code, flags=re.S)


def checks(result):
    return [(f['check'], f['status']) for f in result['findings']]


@unittest.skipUnless(shutil.which('php'), 'PHP not available')
class LaravelRulesetV4Tests(unittest.TestCase):
    def test_compliant_fixture_passes(self):
        result = analyze(FIXTURE)
        self.assertEqual((result['status'], result['findings'], result['mandatory_findings']), ('RULES_PASSED', [], 0))
        self.assertEqual({r: s for r, s in result['rule_status'].items() if s != 'COMPLIANT'},
                         {'LV-V05': 'NOT_APPLICABLE'})  # SPEC has no nullable field

    def test_every_v1_mutation_is_still_detected_with_rubric_status(self):
        from critic_agent.laravel_rules_v4 import WAJIB
        for rule, old, new in MUTATIONS:
            with self.subTest(rule=rule, new=new[:60]):
                result = analyze(FIXTURE.replace(old, new, 1))
                self.assertIn(rule, [f['check'] for f in result['findings']])
                self.assertEqual(result['rule_status'].get(rule, 'VIOLATED'), 'VIOLATED')
                for f in result['findings']:
                    wajib = f['check'] in WAJIB or f.get('part') == 'public'
                    self.assertEqual(f['status'], 'wajib' if wajib else 'saran', f)
                self.assertEqual(result['mandatory_findings'], sum(f['status'] == 'wajib' for f in result['findings']))

    def test_saran_structure_no_longer_hides_wajib_rules(self):  # D2
        result = analyze(FIXTURE.replace(*EDIT).replace(IGNORE, "Rule::unique('products', 'sku')->ignore($id)"))
        self.assertTrue(result['structure_ok'])
        self.assertEqual(checks(result), [('LV-S06', 'saran'), ('LV-V03', 'wajib')])

    def test_public_part_blocks_static_part_does_not(self):  # LV-S05
        hidden = analyze(FIXTURE.replace('public function show(', 'protected function show('))
        self.assertEqual((hidden['structure_ok'], checks(hidden)), (False, [('LV-S05', 'wajib')]))
        self.assertEqual(hidden['findings'][0]['part'], 'public')
        self.assertEqual(hidden['rule_status']['LV-E01'], 'NOT_EVALUATED')
        static = analyze(FIXTURE.replace('public function show(', 'public static function show('))
        self.assertEqual((static['structure_ok'], checks(static)), (True, [('LV-S05', 'saran')]))
        self.assertEqual(static['findings'][0]['part'], 'non-static')

    def test_missing_action_counts_only_at_s04(self):  # K-3
        result = analyze(FIXTURE.replace('public function show(string $id)', 'public function display(string $id)'))
        self.assertTrue(result['structure_ok'])
        self.assertEqual(checks(result), [('LV-S04', 'saran')])

    def test_mandatory_status_needs_every_wajib_check(self):  # rubric v4.1: unfinished wajib is not a pass
        self.assertEqual(analyze(FIXTURE)['mandatory_status'], 'MANDATORY_RULES_PASSED')
        self.assertEqual(analyze(FIXTURE.replace(SHOW, "        $limit = env('X');\n"+SHOW))['mandatory_status'],
                         'MANDATORY_RULES_FAILED')
        result = analyze(without_writes(FIXTURE))
        self.assertEqual((checks(result), result['mandatory_status']), ([('LV-S04', 'saran')] * 2, 'MANDATORY_CHECKS_INCOMPLETE'))

    def test_validator_that_never_runs_is_v01_inti(self):  # K-4
        code = FIXTURE.replace("$validated = $request->validate([",
                               "$validator = \\Illuminate\\Support\\Facades\\Validator::make($request->all(), [", 1)
        code = code.replace("Product::create($validated)", "Product::create($validator->getData())", 1)
        v01 = [f for f in analyze(code)['findings'] if f['check'] == 'LV-V01']
        self.assertEqual([(f['location']['method'], f['part'], f['evidence']) for f in v01],
                         [('store', 'inti', 'Validator::make(...) is created but never run.')])
        self.assertNotIn('LV-V04', [f['check'] for f in analyze(code)['findings']])

    def test_manual_check_next_to_running_validation_is_not_v01(self):  # T3.2
        code = FIXTURE.replace("        return response()->json(['data' => Product::create",
                               "        if ($request->has('debug')) {\n            $validated['name'] = 'x';\n        }\n\n"
                               "        return response()->json(['data' => Product::create", 1)
        self.assertEqual(checks(analyze(code)), [('LV-I02', 'saran')])

    def test_v03_follows_laravel_docs(self):  # P-1, rubric v4.1
        self.assertEqual(FIXTURE.count(FIND_UPDATE[0]), 1)
        find_key = FIXTURE.replace(*FIND_UPDATE).replace(IGNORE, "Rule::unique('products', 'sku')->ignore($product->id)")
        self.assertEqual(checks(analyze(find_key)), [('LV-E01', 'saran')])
        self.assertEqual(analyze(find_key)['mandatory_findings'], 0)
        for bad in ("Rule::unique('products', 'sku')->ignore($id)", "'unique:products,sku'",
                    "Rule::unique('products', 'sku')->ignore($request->input('id'))",
                    "Rule::unique('products', 'sku')->ignore($other)"):
            with self.subTest(bad=bad):
                self.assertIn(('LV-V03', 'wajib'), checks(analyze(FIXTURE.replace(IGNORE, bad))))

    def test_v03_names_the_missing_rule_import(self):  # pilot v4: Qwen forgot the import in 5 of 6 loops
        from critic_agent.laravel_rules_v4 import MISSING_RULE_IMPORT
        code = FIXTURE.replace('use Illuminate\\Validation\\Rule;\n', '')
        self.assertNotEqual(code, FIXTURE)
        v03 = [f for f in analyze(code)['findings'] if f['check'] == 'LV-V03']
        self.assertEqual(len(v03), 1)
        self.assertTrue(v03[0]['evidence'].startswith(MISSING_RULE_IMPORT))
        self.assertIn('use Illuminate\\Validation\\Rule;', v03[0]['explanation'])
        imported = [f for f in analyze(FIXTURE.replace(IGNORE, "Rule::unique('products', 'sku')->ignore($id)"))['findings']
                    if f['check'] == 'LV-V03']
        self.assertFalse(imported[0]['evidence'].startswith(MISSING_RULE_IMPORT))

    def test_v03_not_applicable_without_unique_field(self):
        import copy
        from critic_agent.laravel_profile import ANALYZERS
        spec = copy.deepcopy(SPEC)
        spec['fields'][2]['rules'] = ['required', 'string']
        code = FIXTURE.replace(IGNORE, "'string'").replace("'unique:products,sku'", "'string'")
        self.assertEqual(ANALYZERS['laravel-12-v4'](code, spec)['rule_status']['LV-V03'], 'NOT_APPLICABLE')

    def test_one_defect_one_rule_across_groups(self):  # K-1
        code = FIXTURE.replace(SHOW, "        $product = Product::findOrFail($id);\n        abort_if($product->price < 0, 422);\n" + SHOW)
        result = analyze(code)
        self.assertEqual(checks(result), [('LV-V04', 'saran')])

    def test_ruleset_hash_is_new_and_older_ones_unchanged(self):
        from critic_agent import laravel_rules, laravel_rules_v2, laravel_rules_v3, laravel_rules_v4
        self.assertEqual(laravel_rules.ruleset_sha256(),
                         'be315ead2a87c3991d170683e91043bc28e5daff1f3e9c19ede415b8bb07fc44')
        self.assertEqual(len({m.ruleset_sha256() for m in (laravel_rules, laravel_rules_v2, laravel_rules_v3,
                                                             laravel_rules_v4)}), 4)


class LaravelV4FeedbackOrderTests(unittest.TestCase):
    def test_saran_goes_after_wajib_and_status_reaches_feedback(self):
        from critic_agent.laravel_profile import combine_findings, build_feedback_laravel
        static = [{'source': 'laravel', 'check': 'LV-S06', 'status': 'saran', 'location': {'method': 'edit'},
                   'explanation': 's', 'evidence': 'edit'},
                  {'source': 'laravel', 'check': 'LV-E01', 'status': 'saran', 'location': {'method': 'show'},
                   'explanation': 'e', 'evidence': 'find'},
                  {'source': 'laravel', 'check': 'LV-R03', 'status': 'wajib', 'location': {'method': 'show'},
                   'explanation': 'r', 'evidence': 'env'}]
        combined = combine_findings(static, None, [])
        self.assertEqual([f['check'] for f in combined], ['LV-R03', 'LV-S06', 'LV-E01'])
        self.assertEqual(build_feedback_laravel(combined, 0)['findings'][0]['status'], 'wajib')


class LaravelV4GroupedFeedbackTests(unittest.TestCase):
    def test_one_slot_per_root_cause(self):
        from critic_agent.laravel_profile import build_feedback_laravel, combine_findings
        crash = ('Expected response status code [200] but received 500.\n\nThe following exception occurred during '
                 'the last request:\n\nError: Class "App\\Http\\Controllers\\Rule" not found in X.php:51\n')
        dynamic = {'summary': {'cases': [{'name': f'test_update_{n}', 'outcome': 'failure', 'evidence': crash}
                                         for n in ('a', 'b', 'c')]
                               + [{'name': 'test_index_lists', 'outcome': 'failure', 'evidence': 'Expected 200'}]}}
        g05 = [{'source': 'laravel', 'check': 'LV-G05', 'status': 'saran', 'location': {'method': 'store', 'line': n},
                'explanation': 'array', 'evidence': f'line {n}'} for n in (19, 20)]
        combined = combine_findings(g05, dynamic, [])
        grouped = build_feedback_laravel(combined, 0, group=True)
        self.assertEqual(grouped['total_findings'], 6)
        self.assertEqual([(f['id'], f.get('check', f['source']), f.get('occurrences', 1)) for f in grouped['findings']],
                         [('F-01', 'dynamic', 3), ('F-02', 'dynamic', 1), ('F-03', 'LV-G05', 2)])
        self.assertEqual(grouped['findings'][2]['locations'], [{'method': 'store', 'line': 19}, {'method': 'store', 'line': 20}])
        self.assertEqual(len(build_feedback_laravel(combined, 0)['findings']), 5)  # v1-v3: ungrouped, unchanged


@unittest.skipUnless(shutil.which('php'), 'PHP not available')
class LaravelV4LoopTests(unittest.TestCase):
    run_loop = base.LaravelLoopTests.run_loop

    def test_saran_and_pint_do_not_block_lolos(self):
        from critic_agent import laravel_rules_v4
        code = FIXTURE.replace("Product::all()", "Product::whereRaw('1 = 1')->get()")
        history, manifest, feedback, _ = self.run_loop([code], [DIRTY], max_revisions=0, profile='laravel-12-v4')
        self.assertEqual((history['status'], feedback), ('LOLOS', None))
        self.assertEqual({(f['check'], f['status']) for f in history['attempts'][0]['findings']},
                         {('LV-E02', 'saran'), ('LV-G01', 'saran')})
        self.assertEqual((manifest['ruleset'], manifest['ruleset_sha256']),
                         ('laravel-12-v4', laravel_rules_v4.ruleset_sha256()))
        self.assertEqual(manifest['feedback_grouping'], 'root_cause')

    def test_wajib_blocks_and_comes_first_in_feedback(self):
        code = FIXTURE.replace("Product::all()", "Product::whereRaw('1 = 1')->get()").replace(
            SHOW, "        $limit = env('X');\n" + SHOW)
        history, _, feedback, client = self.run_loop([code, FIXTURE], [DIRTY, CLEAN], profile='laravel-12-v4')
        self.assertEqual([(f['check'], f['status']) for f in feedback['findings']],
                         [('LV-R03', 'wajib'), ('LV-E02', 'saran'), ('LV-G01', 'saran')])
        self.assertEqual((history['status'], history['revision_count']), ('LOLOS', 1))

    def test_unfinished_wajib_check_blocks_lolos(self):
        history, _, _, _ = self.run_loop([without_writes(FIXTURE)], [CLEAN], max_revisions=0, profile='laravel-12-v4')
        self.assertEqual(history['status'], 'BELUM LOLOS')

    def test_v3_still_requires_every_rule_and_pint(self):
        history, _, _, _ = self.run_loop([FIXTURE], [DIRTY], max_revisions=0, profile='laravel-12-v3')
        self.assertEqual(history['status'], 'BELUM LOLOS')


if __name__ == '__main__':
    unittest.main()
