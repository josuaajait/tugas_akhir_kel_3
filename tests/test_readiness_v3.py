import json
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

from critic_agent.readiness_v3 import (build_readiness, default_images, readiness_manifest, render_controller,
                                       verify_readiness)
from test_foundation import temporary_directory

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = {name: json.loads((ROOT/'examples'/(name+'.json')).read_text(encoding='utf-8'))
            for name in ('products', 'books', 'inventory_items')}
FIXTURE = (ROOT/'tests'/'fixtures'/'laravel'/'ProductController.php').read_text(encoding='utf-8')
BASE_ID = 'sha256:'+'b'*64


class FakeDocker:
    def __init__(self, inspect_code=0, build_code=0):
        self.calls, self.inspect_code, self.build_code = [], inspect_code, build_code

    def __call__(self, command, **kwargs):
        self.calls.append(command)
        stdout = (BASE_ID+'\n').encode() if command[:3] == ['docker', 'image', 'inspect'] else b''
        code = self.inspect_code if 'inspect' in command else self.build_code if command[1] == 'build' else 0
        return subprocess.CompletedProcess(command, code, stdout, b'')


class RenderTests(unittest.TestCase):
    def test_products_controller_equals_compliant_fixture(self):
        self.assertEqual(render_controller(EXAMPLES['products']), FIXTURE)

    def test_stub_signatures_and_unique_ignore_loaded_model(self):
        code = render_controller(EXAMPLES['inventory_items'])
        for signature in ('show(string $id)', 'update(Request $request, string $id)', 'destroy(string $id)'):
            self.assertIn(signature, code)
        self.assertIn("Rule::unique('inventory_items', 'warehouse_code')->ignore($stockItem)", code)
        self.assertIn("'warehouse_code' => ['required', 'string', 'max:24', 'unique:inventory_items,warehouse_code']", code)

    def test_rule_import_only_when_a_field_is_unique(self):
        self.assertNotIn('Illuminate\\Validation\\Rule;', render_controller(EXAMPLES['books']))

    @unittest.skipUnless(shutil.which('php'), 'PHP not available')
    def test_every_example_passes_laravel_12_v2_rules(self):
        from critic_agent.laravel_rules_v2 import analyze_laravel_v2
        for name, spec in EXAMPLES.items():
            result = analyze_laravel_v2(render_controller(spec), spec)
            self.assertEqual((result['status'], result['findings']), ('RULES_PASSED', []), name)

    @unittest.skipUnless(shutil.which('php'), 'PHP not available')
    def test_every_example_also_passes_laravel_12_v3_rules(self):
        from critic_agent.laravel_rules_v3 import analyze_laravel_v3
        for name, spec in EXAMPLES.items():
            result = analyze_laravel_v3(render_controller(spec), spec)
            self.assertEqual((result['status'], result['findings']), ('RULES_PASSED', []), name)

    def test_old_readiness_controllers_are_untouched(self):
        old = (ROOT/'harness'/'laravel'/'app'/'Http'/'Controllers'/'ProductController.php').read_text(encoding='utf-8')
        self.assertIn('public function show($id)', old)

    def test_manifest_hash_tracks_controller(self):
        books, inventory = readiness_manifest(EXAMPLES['books']), readiness_manifest(EXAMPLES['inventory_items'])
        self.assertEqual(books['version'], 'readiness-v3')
        self.assertNotEqual(books['readiness_sha256'], inventory['readiness_sha256'])
        self.assertEqual(default_images(EXAMPLES['books']),
                         ('critic-resource-books:dev', 'critic-resource-books-readiness-v3:dev'))
        self.assertEqual(default_images(EXAMPLES['products'])[1], 'critic-laravel-readiness-v3:dev')


class BuildTests(unittest.TestCase):
    def test_build_pins_base_id_labels_controller_and_removes_temporary_tag(self):
        docker = FakeDocker()
        with temporary_directory() as folder:
            out, result = build_readiness(EXAMPLES['books'], Path(folder), execute=docker)
            context = out/'context'
            self.assertEqual((context/'BookController.php').read_text(encoding='utf-8'),
                             render_controller(EXAMPLES['books']))
            self.assertIn('COPY BookController.php /opt/harness/app/Http/Controllers/BookController.php',
                          (context/'Dockerfile').read_text(encoding='utf-8'))
        self.assertEqual((result['status'], result['base_image_id']), ('BUILT', BASE_ID))
        tag, build, cleanup = docker.calls[1], docker.calls[2], docker.calls[3]
        temporary = tag[-1]
        self.assertEqual(tag[:4], ['docker', 'image', 'tag', BASE_ID])
        self.assertIn('BASE_IMAGE='+temporary, build)
        self.assertIn('CONTROLLER_SHA256='+result['controller_sha256'], build)
        self.assertEqual(cleanup, ['docker', 'image', 'rm', temporary])

    def test_missing_base_image_is_error_without_build(self):
        docker = FakeDocker(inspect_code=1)
        with temporary_directory() as folder:
            _, result = build_readiness(EXAMPLES['books'], Path(folder), execute=docker)
        self.assertEqual(result['status'], 'ERROR')
        self.assertEqual(len(docker.calls), 1)

    def test_image_must_differ_from_base(self):
        with temporary_directory() as folder, self.assertRaises(ValueError):
            build_readiness(EXAMPLES['books'], Path(folder), base_image='x:dev', image='x:dev', execute=FakeDocker())


@unittest.skipUnless(shutil.which('php'), 'PHP not available')
class VerifyTests(unittest.TestCase):
    def verify(self, style_status, ready_status):
        class Style:
            def __init__(self, **kwargs):
                pass

            def check(self, candidate, controller):
                return {'status': style_status, 'image_id': 'sha256:'+'c'*64, 'fixers': []}

        class Runner:
            def __init__(self, *args, **kwargs):
                pass

            def check_reference(self):
                return {'status': ready_status, 'image_id': 'sha256:'+'d'*64, 'summary': {'total': 27}}

        built = {'status': 'BUILT', 'image': 'critic-resource-books-readiness-v3:dev', 'base_image_id': BASE_ID}
        with temporary_directory() as folder, \
                patch('critic_agent.readiness_v3.build_readiness', return_value=(Path(folder), built)), \
                patch('critic_agent.pint.PintRunner', Style), patch('critic_agent.resources.ResourceDockerRunner', Runner):
            _, report = verify_readiness(EXAMPLES['books'], Path(folder))
            self.assertTrue((Path(folder)/'readiness_v3.json').is_file())
        return report

    def test_ready_requires_rules_pint_and_readiness(self):
        report = self.verify('PASSED_STYLE', 'READY')
        self.assertEqual((report['status'], report['rules_status']), ('READY', 'RULES_PASSED'))

    def test_pint_failure_is_not_ready(self):
        self.assertEqual(self.verify('FAILED_STYLE', 'READY')['status'], 'NOT_READY')

    def test_environment_error_is_error(self):
        self.assertEqual(self.verify('PASSED_STYLE', 'ERROR')['status'], 'ERROR')


if __name__ == '__main__':
    unittest.main()
