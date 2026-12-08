import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

from critic_agent.laravel_profile import ANALYZERS, LARAVEL_PROFILE, LARAVEL_V4_PROFILE, profile_manifest
from critic_agent.laravel_profile_v4 import check_pint_for_v4
from critic_agent.orchestrator import run_products
from critic_agent.pint import ARGUMENTS
from critic_agent.pint_v4 import VerifiedPintRunner
from critic_agent.sandbox import SandboxError
from test_foundation import SPEC, temporary_directory
from test_laravel_rules import FIXTURE, STORE


IMAGE_ID = 'sha256:3f608763fb4d4eb12e7b13bdfe43ab5b8fa9d64512ed323347ea8f704c5fdd80'
LIVE_IMAGE = os.environ.get('CRITIC_TEST_V4_PINT_IMAGE')
IDENTITY = {'image_id': IMAGE_ID, 'pint_version': '1.32.3', 'pint_preset': 'laravel',
            'pint_version_output': 'Pint 1.32.3'}
ANALYZE = ANALYZERS[LARAVEL_V4_PROFILE]
STYLE_MUTATION = FIXTURE.replace("'data' => Product::all()", '"data" => Product::all()')
UNSUPPORTED_VALIDATION = FIXTURE.replace(STORE, '        if ($request->has("flag")) {\n'+STORE+'\n        }')
LATE_VALIDATION = FIXTURE.replace(STORE, "        Product::create($request->all());\n"+STORE)


def style_result(candidate, *, fixers=()):
    digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
    return dict(IDENTITY, status='FAILED_STYLE' if fixers else 'PASSED_STYLE', candidate_sha256=digest,
                command=['docker', 'run', IMAGE_ID, *ARGUMENTS, '/input/ProductController.php'],
                fixers=list(fixers), verification={'expected_identity': IDENTITY, 'preserved': True,
                                                   'source_sha256': digest})


class LaravelV4ProfileIntegrationTests(unittest.TestCase):
    def test_registry_preserves_default_and_historical_fingerprints(self):
        self.assertEqual(LARAVEL_PROFILE, 'laravel-12-v3')
        expected = {
            'laravel-12-v1': 'be315ead2a87c3991d170683e91043bc28e5daff1f3e9c19ede415b8bb07fc44',
            'laravel-12-v2': '4c6620573430d9d116d72c7f7326951b5280503ff3b0de09bd5b8b9b06c6de94',
            'laravel-12-v3': 'a8d7f9601aecb1c654ada29c99fa5a5a1527ef0c6ba3813c816175326aa567f2',
        }
        for profile, digest in expected.items():
            with self.subTest(profile=profile):
                self.assertIn(profile, ANALYZERS)
                self.assertEqual(profile_manifest(profile)['ruleset_sha256'], digest)
        v4 = profile_manifest(LARAVEL_V4_PROFILE)
        self.assertNotIn(v4['ruleset_sha256'], expected.values())
        self.assertTrue({'critic_agent/laravel_rules_v4.py', 'critic_agent/laravel_checks_v4.py',
                         'critic_agent/laravel_policy_v4.py', 'critic_agent/pint_v4.py', 'harness/pint/composer.lock'}
                        <= set(v4['detector_sources_sha256']))

    def test_cli_with_explicit_profile_lint_and_coverage(self):
        with temporary_directory() as folder:
            code, spec = Path(folder)/'candidate.php', Path(folder)/'spec.json'
            spec.write_text(json.dumps(SPEC), encoding='utf-8')
            argv = [sys.executable, '-m', 'critic_agent', 'analyze', str(spec), str(code),
                    '--profile', LARAVEL_V4_PROFILE, '--json']
            for source, extra, expected in (
                    (FIXTURE, [], (0, 'COMPLIANT', 'NOT_EXECUTED')),
                    ('<?php class ProductController {', ['--pint-image', 'unavailable:test'],
                     (1, 'VIOLATED', 'NOT_EXECUTED')),
                    (FIXTURE, ['--php', str(Path(folder)/'missing-php.exe')], (3, 'ERROR', 'NOT_EXECUTED'))):
                with self.subTest(expected=expected):
                    code.write_bytes(source.encode('utf-8'))
                    process = subprocess.run(argv+extra, capture_output=True, timeout=30, check=False)
                    result = json.loads(process.stdout)
                    self.assertEqual((process.returncode, result['rule_results']['LV-S01']['status'],
                                      result['style_status']), expected, process.stderr)
                    self.assertEqual(result['ruleset'], LARAVEL_V4_PROFILE)
                    self.assertEqual(len(result['rule_results']), 22)
                    self.assertFalse(result['production_ready'])
                    self.assertEqual(code.read_bytes(), source.encode('utf-8'))

    def test_pint_preflight_rejects_wrong_image_label_or_executable(self):
        cases = (
            (f'sha256:{"f"*64} 1.32.3 laravel', 'Pint 1.32.3', 'image'),
            (f'{IMAGE_ID} 1.32.3 psr12', 'Pint 1.32.3', 'preset'),
            (f'{IMAGE_ID} 1.32.3 laravel', 'Pint 1.33.0', 'executable'),
        )
        for metadata, version, reason in cases:
            with self.subTest(reason=reason):
                execute = Mock(side_effect=[subprocess.CompletedProcess([], 0, metadata.encode(), b''),
                                            subprocess.CompletedProcess([], 0, version.encode(), b'')])
                runner = VerifiedPintRunner(execute=execute, expected_image_id=IMAGE_ID)
                with self.assertRaisesRegex(SandboxError, reason):
                    runner.preflight()

    def test_style_receipt_checks_identity_preset_and_candidate(self):
        with temporary_directory() as folder:
            candidate = Path(folder)/'ProductController.php'
            candidate.write_bytes(FIXTURE.encode('utf-8'))
            valid = style_result(candidate)
            for overrides in ({'candidate_sha256': '0'*64}, {'pint_version': '1.2.3'},
                              {'pint_preset': 'psr12'}, {'command': ['docker', IMAGE_ID]},
                              {'command': valid['command'][:-1]+['/input/OtherController.php']}):
                with self.subTest(overrides=overrides):
                    result = ANALYZE(FIXTURE, SPEC, pint_result=dict(valid, **overrides),
                                     expected_pint_image_id=IMAGE_ID)
                    self.assertEqual(result['style_status'], 'ERROR')
                    self.assertEqual(result['rule_results']['LV-G01']['status'], 'ERROR')
                    self.assertEqual(result['mandatory_status'], 'MANDATORY_RULES_PASSED')


class LaravelV4LoopIntegrationTests(unittest.TestCase):
    def run_loop(self, responses, style, *, internal_status='PASSED_INTERNAL', max_revisions=1):
        client = Mock(model='qwen2.5:7b-instruct', base_url='http://localhost:11434', timeout=300,
                      options={'temperature': 0.2, 'seed': 42})
        client.generate.side_effect = [{'done': True, 'response': response} for response in responses]
        runner = Mock(image='critic-laravel:dev')
        passed = internal_status == 'PASSED_INTERNAL'
        runner.check_candidate.return_value = {
            'status': internal_status, 'image_id': 'sha256:'+'a'*64,
            'summary': {'total': 14, 'passed': 14 if passed else 13, 'failure': 0 if passed else 1,
                        'error': 0, 'skipped': 0,
                        'cases': [] if passed else [{'name': 'test_store_creates_record',
                                                    'outcome': 'failure', 'evidence': 'Expected 201.'}]},
        }
        with (temporary_directory() as folder,
              patch('critic_agent.orchestrator.run_provenance', return_value={}),
              patch('critic_agent.orchestrator.model_request', return_value={})):
            target = run_products(SPEC, Path(folder), client, runner, profile=LARAVEL_V4_PROFILE,
                                  style_runner=style, max_revisions=max_revisions)
            history = json.loads((target/'history.json').read_bytes())
            manifest = json.loads((target/'run_manifest.json').read_bytes())
            feedback_path = target/'attempts'/'0'/'feedback.json'
            feedback = json.loads(feedback_path.read_bytes()) if feedback_path.exists() else None
        return history, manifest, feedback, client, runner

    @staticmethod
    def style_runner(*, fixers=(), failure=None):
        style = Mock(image='critic-pint:dev')
        style.preflight.side_effect = failure
        style.preflight.return_value = IDENTITY
        style.check.side_effect = lambda candidate, _: style_result(candidate, fixers=fixers)
        return style

    def test_advisory_findings_do_not_trigger_revision(self):
        advisory = FIXTURE.replace('show(string $id)', 'show($id)')
        style = self.style_runner(fixers=['single_quote'])
        history, manifest, feedback, client, _ = self.run_loop([advisory], style)
        self.assertEqual((history['status'], history['revision_count']), ('LOLOS', 0))
        self.assertEqual(manifest['profile'], LARAVEL_V4_PROFILE)
        self.assertEqual(manifest['pint_image_id'], IMAGE_ID)
        self.assertEqual({f['check'] for f in history['attempts'][0]['findings']}, {'LV-S07', 'LV-G01'})
        self.assertEqual(history['attempts'][0]['style_status'], 'FAILED_STYLE')
        self.assertIsNone(feedback)
        self.assertEqual(client.generate.call_count, 1)

    def test_mandatory_mixed_component_triggers_revision_with_attribution(self):
        style = self.style_runner(fixers=['single_quote'])
        history, _, feedback, client, _ = self.run_loop([LATE_VALIDATION, FIXTURE], style)
        self.assertEqual((history['status'], history['revision_count']), ('LOLOS', 1))
        self.assertEqual([(f['check'], f['violated_part'], f['severity']) for f in feedback['findings']],
                         [('LV-V01', 'core', 'MANDATORY')])
        self.assertIn('LV-V01', client.generate.call_args.args[0])
        self.assertNotIn('LV-G01', client.generate.call_args.args[0])

    def test_incomplete_mandatory_check_blocks_acceptance(self):
        style = self.style_runner()
        history, _, feedback, _, _ = self.run_loop([UNSUPPORTED_VALIDATION], style)
        self.assertEqual((history['status'], history['stop_reason']), ('BELUM LOLOS', 'mandatory_checks_incomplete'))
        self.assertEqual(history['attempts'][0]['dynamic_status'], 'PASSED_INTERNAL')
        self.assertIsNone(feedback)

    def test_internal_failure_blocks_acceptance(self):
        style = self.style_runner()
        history, _, _, _, _ = self.run_loop([FIXTURE], style, max_revisions=0, internal_status='FAILED_INTERNAL')
        self.assertEqual(history['status'], 'BELUM LOLOS')
        self.assertEqual(history['attempts'][0]['dynamic_status'], 'FAILED_INTERNAL')

    def test_advisory_pint_environment_error_is_recorded(self):
        style = self.style_runner(failure=SandboxError('version probe failed'))
        history, _, _, _, _ = self.run_loop([FIXTURE], style)
        attempt = history['attempts'][0]
        self.assertEqual(history['status'], 'LOLOS')
        self.assertEqual(attempt['style_status'], 'ERROR')
        self.assertEqual(attempt['static']['rule_results']['LV-G01']['status'], 'ERROR')
        self.assertIn('version probe failed', attempt['style']['detail'])
        style.check.assert_not_called()

    def test_invalid_php_skips_pint_and_dynamic(self):
        style = self.style_runner()
        history, _, _, _, runner = self.run_loop(['<?php class ProductController {'], style, max_revisions=0)
        self.assertEqual(history['status'], 'BELUM LOLOS')
        self.assertEqual(history['attempts'][0]['style_status'], 'NOT_EXECUTED')
        style.preflight.assert_not_called()
        runner.check_candidate.assert_not_called()


@unittest.skipUnless(LIVE_IMAGE, 'Set CRITIC_TEST_V4_PINT_IMAGE to run the real Docker Pint check.')
class LiveLaravelV4PintTests(unittest.TestCase):
    def test_actual_pint_version_pass_failure_error_and_byte_preservation(self):
        with temporary_directory() as folder:
            folder = Path(folder)
            runner = VerifiedPintRunner(image=LIVE_IMAGE, expected_image_id=IMAGE_ID, output_root=folder/'pint')
            self.assertEqual(runner.preflight(), IDENTITY)
            for code, style_status, rule_status in (
                    (FIXTURE, 'PASSED_STYLE', 'COMPLIANT'),
                    (STYLE_MUTATION, 'FAILED_STYLE', 'VIOLATED'),
                    ('<?php class ProductController {', 'NOT_EXECUTED', 'NOT_EVALUATED')):
                with self.subTest(style_status=style_status):
                    candidate = folder/'ProductController.php'
                    candidate.write_bytes(code.encode('utf-8'))
                    before = candidate.read_bytes()
                    detector = ANALYZE(code, SPEC)
                    style = check_pint_for_v4(detector, code, candidate, SPEC['controller'], runner)
                    self.assertEqual(style['status'], style_status, style)
                    self.assertEqual(detector['rule_results']['LV-G01']['status'], rule_status)
                    self.assertEqual(candidate.read_bytes(), before)
                    if style_status != 'NOT_EXECUTED':
                        self.assertTrue(style['verification']['preserved'])
                        self.assertEqual(style['candidate_sha256'], hashlib.sha256(before).hexdigest())
                        self.assertIn('--network=none', style['command'])
                        self.assertIn('--read-only', style['command'])
                        self.assertIn(IMAGE_ID, style['command'])
            unavailable = VerifiedPintRunner(image='critic-pint:test-missing', output_root=folder/'pint-error')
            candidate.write_bytes(FIXTURE.encode('utf-8'))
            detector = ANALYZE(FIXTURE, SPEC)
            result = check_pint_for_v4(detector, FIXTURE, candidate, SPEC['controller'], unavailable)
            self.assertEqual(result['status'], 'ERROR')
            self.assertEqual(candidate.read_bytes(), FIXTURE.encode('utf-8'))


class LaravelV4GroupedFeedbackTests(unittest.TestCase):
    def test_one_slot_per_root_cause(self):
        from critic_agent.laravel_profile import build_feedback_v4
        crash = ('Expected response status code [200] but received 500.\n\nThe following exception occurred during '
                 'the last request:\n\nError: Class "App\\Http\\Controllers\\Rule" not found in X.php:51\n')
        dynamic = {'summary': {'cases': [{'name': f'test_update_{n}', 'outcome': 'failure', 'evidence': crash}
                                         for n in ('a', 'b', 'c')]
                               + [{'name': 'test_index_lists', 'outcome': 'failure', 'evidence': 'Expected 200'}]}}
        v02 = [{'source': 'laravel', 'check': 'LV-V02', 'severity': 'MANDATORY', 'location': {'method': m, 'line': n},
                'explanation': 'missing', 'evidence': f'line {n}'} for m, n in (('store', 19), ('update', 40))]
        advisory = [dict(v02[0], check='LV-G05', severity='ADVISORY')]
        feedback = build_feedback_v4(v02 + advisory, dynamic, 0)
        self.assertEqual(feedback['total_findings'], 6)
        self.assertEqual([(f['id'], f['check'] if 'check' in f else f['source'], f.get('occurrences', 1))
                          for f in feedback['findings']],
                         [('F-01', 'dynamic', 3), ('F-02', 'dynamic', 1), ('F-03', 'LV-V02', 2)])
        self.assertEqual(feedback['findings'][2]['locations'],
                         [{'method': 'store', 'line': 19}, {'method': 'update', 'line': 40}])
