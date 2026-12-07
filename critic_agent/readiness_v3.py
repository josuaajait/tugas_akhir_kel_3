"""Readiness controllers v3: trusted harness controllers that follow laravel-12-v2.

The old readiness controllers (harness/laravel ProductController.php and the one rendered
by resources.render_resource) use show($id) and fail Pint, so they no longer prove that
the internal tests AND the Laravel rules can be satisfied together. Those files are part
of the final-v1/v2 package hashes and stay unchanged. Instead this module renders a
compliant controller and builds a derived image (FROM the pinned existing harness image)
that only replaces the trusted controller. Tests, runtime and contract labels are
inherited unchanged; candidate mode still overwrites the controller with /input.

The controller follows the official `make:controller --api` stub (signatures and doc
comments), validates with inline rule arrays, loads records with findOrFail and ignores
the loaded model in update unique rules.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
from uuid import uuid4

from .spec import validate_spec

VERSION = 'readiness-v3'
VERSION_LABEL = 'org.critic.readiness-version'
CONTROLLER_LABEL = 'org.critic.readiness-controller-sha256'
HARNESS_CONTROLLERS = '/opt/harness/app/Http/Controllers'
_NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')


def _quote(value):
    return "'"+value.replace('\\', '\\\\').replace("'", "\\'")+"'"


def _rules(spec, variable, update):
    lines = []
    for field in spec['fields']:
        values = [f"Rule::unique({_quote(spec['resource'])}, {_quote(field['name'])})->ignore({variable})"
                  if update and rule.startswith('unique:') else _quote(rule) for rule in field['rules']]
        lines.append(f"            {_quote(field['name'])} => [{', '.join(values)}],")
    return '\n'.join(lines)


def render_controller(spec: dict) -> str:
    validate_spec(spec)
    model, controller = spec['model'], spec['controller']
    if not (_NAME.fullmatch(model) and _NAME.fullmatch(controller)):
        raise ValueError('Nama model/controller tidak valid untuk controller kesiapan.')
    variable = '$'+model[0].lower()+model[1:]
    if variable in ('$request', '$id', '$validated', '$this'):
        variable = '$record'
    unique = any(rule.startswith('unique:') for field in spec['fields'] for rule in field['rules'])
    imports = [f'App\\Models\\{model}', 'Illuminate\\Http\\Request'] + (['Illuminate\\Validation\\Rule'] if unique else [])
    uses = '\n'.join(f'use {name};' for name in sorted(imports, key=str.lower))
    return f'''<?php

namespace App\\Http\\Controllers;

{uses}

class {controller} extends Controller
{{
    /**
     * Display a listing of the resource.
     */
    public function index()
    {{
        return response()->json(['data' => {model}::all()], 200);
    }}

    /**
     * Store a newly created resource in storage.
     */
    public function store(Request $request)
    {{
        $validated = $request->validate([
{_rules(spec, variable, False)}
        ]);

        return response()->json(['data' => {model}::create($validated)], 201);
    }}

    /**
     * Display the specified resource.
     */
    public function show(string $id)
    {{
        return response()->json(['data' => {model}::findOrFail($id)], 200);
    }}

    /**
     * Update the specified resource in storage.
     */
    public function update(Request $request, string $id)
    {{
        {variable} = {model}::findOrFail($id);
        $validated = $request->validate([
{_rules(spec, variable, True)}
        ]);
        {variable}->update($validated);

        return response()->json(['data' => {variable}->fresh()], 200);
    }}

    /**
     * Remove the specified resource from storage.
     */
    public function destroy(string $id)
    {{
        {model}::findOrFail($id)->delete();

        return response()->noContent();
    }}
}}
'''


def dockerfile(controller: str) -> str:
    return f'''ARG BASE_IMAGE
FROM ${{BASE_IMAGE}}
USER root
COPY {controller}.php {HARNESS_CONTROLLERS}/{controller}.php
RUN chmod a+r {HARNESS_CONTROLLERS}/{controller}.php
ARG CONTROLLER_SHA256
LABEL {VERSION_LABEL}="{VERSION}" {CONTROLLER_LABEL}="${{CONTROLLER_SHA256}}"
USER 10001:10001
'''


def readiness_manifest(spec: dict) -> dict:
    code = render_controller(spec)
    controller_hash = hashlib.sha256(code.encode()).hexdigest()
    source = Path(__file__).read_bytes().replace(b'\r\n', b'\n')
    contract = hashlib.sha256(json.dumps({'version': VERSION, 'controller': controller_hash,
                                          'dockerfile': hashlib.sha256(dockerfile(spec['controller']).encode()).hexdigest(),
                                          'module': hashlib.sha256(source).hexdigest()}, sort_keys=True).encode())
    return {'version': VERSION, 'spec_id': spec['spec_id'], 'controller': spec['controller'],
            'controller_sha256': controller_hash, 'readiness_sha256': contract.hexdigest(), 'code': code}


def default_images(spec: dict) -> tuple[str, str]:
    """(base harness image, derived readiness image) for a specification."""
    base = 'critic-laravel:dev' if spec['resource'] == 'products' else 'critic-resource-'+spec['resource']+':dev'
    return base, base.rsplit(':', 1)[0]+'-'+VERSION+':dev'


def build_readiness(spec, output_root, *, base_image=None, image=None, timeout=600, execute=subprocess.run):
    """Build FROM the inspected base image ID; owns only a temporary UUID tag, removed afterwards."""
    default_base, default_image = default_images(spec)
    base_image, image = base_image or default_base, image or default_image
    for name in (base_image, image):
        if not name or name.startswith('-') or any(c.isspace() for c in name):
            raise ValueError('Nama image Docker tidak valid.')
    if base_image == image:
        raise ValueError('Image kesiapan v3 harus berbeda dari image dasar.')
    meta = readiness_manifest(spec)
    folder = Path(output_root)/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+VERSION+'_'+uuid4().hex)
    context = folder/'context'
    context.mkdir(parents=True, exist_ok=False)
    (context/(spec['controller']+'.php')).write_bytes(meta['code'].encode())
    (context/'Dockerfile').write_bytes(dockerfile(spec['controller']).encode())
    result = {'status': 'ERROR', 'stage': 'inspect_base', 'image': image, 'base_image': base_image,
              **{k: v for k, v in meta.items() if k != 'code'}, 'context': str(context.resolve())}
    temporary = None
    try:
        inspected = execute(['docker', 'image', 'inspect', '--format', '{{.Id}}', base_image],
                            capture_output=True, timeout=timeout, shell=False)
        base_id = (inspected.stdout or b'').decode().strip()
        if inspected.returncode or not re.fullmatch(r'sha256:[a-f0-9]{64}', base_id):
            raise RuntimeError('Image dasar tidak dapat diperiksa; bangun harness/resource terlebih dahulu.')
        result['base_image_id'] = base_id
        temporary = 'critic-build-base-'+uuid4().hex+':dev'
        result['stage'] = 'pin_base'
        if execute(['docker', 'image', 'tag', base_id, temporary], capture_output=True,
                   timeout=timeout, shell=False).returncode:
            raise RuntimeError('Image dasar tidak dapat dipertahankan untuk build.')
        result['stage'] = 'build'
        command = ['docker', 'build', '--tag', image, '--build-arg', 'BASE_IMAGE='+temporary,
                   '--build-arg', 'CONTROLLER_SHA256='+meta['controller_sha256'], str(context.resolve())]
        result['command'] = command
        built = execute(command, timeout=timeout, shell=False)
        result['exit_code'] = built.returncode
        if not built.returncode:
            result.update(status='BUILT', stage='completed')
    except subprocess.TimeoutExpired as exc:
        result.update(reason='timeout', detail=str(exc))
    except (OSError, RuntimeError) as exc:
        result.update(reason='build_error', detail=str(exc))
    finally:
        if temporary is not None:
            try:
                cleanup = execute(['docker', 'image', 'rm', temporary], capture_output=True, timeout=timeout, shell=False)
                result['base_cleanup_exit_code'] = cleanup.returncode
                if cleanup.returncode and result['status'] == 'BUILT':
                    result.update(status='ERROR', reason='cleanup_failed')
            except (OSError, subprocess.TimeoutExpired) as exc:
                result.update(status='ERROR', reason='cleanup_failed', detail=str(exc))
        (folder/'build_result.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    return folder, result


def verify_readiness(spec, output_root, *, base_image=None, image=None, pint_image='critic-pint:dev',
                     timeout=600, test_timeout=120):
    """READY only if the v3 controller passes laravel-12-v2 rules, Pint and the harness readiness tests."""
    from .laravel_rules_v2 import analyze_laravel_v2
    from .pint import PintRunner
    from .resources import ResourceDockerRunner
    from .sandbox import DockerRunner, SandboxError

    meta = readiness_manifest(spec)
    rules = analyze_laravel_v2(meta['code'], spec)
    report = {'status': 'ERROR', **{k: v for k, v in meta.items() if k != 'code'},
              'rules_status': rules['status'], 'rules_findings': rules['findings']}
    if rules['status'] != 'RULES_PASSED':
        report['status'] = 'NOT_READY'
        return None, report
    folder, build = build_readiness(spec, output_root, base_image=base_image, image=image, timeout=timeout)
    report.update(build_directory=str(folder.resolve()), image=build['image'], base_image_id=build.get('base_image_id'),
                  build_status=build['status'])
    try:
        if build['status'] != 'BUILT':
            raise SandboxError('Build image kesiapan v3 gagal: '+str(build.get('detail') or build.get('exit_code')))
        style = PintRunner(image=pint_image, output_root=folder/'pint', timeout=test_timeout).check(
            folder/'context'/(spec['controller']+'.php'), spec['controller'])
        report.update(style_status=style['status'], pint_image_id=style.get('image_id'),
                      pint_fixers=style.get('fixers'))
        if spec['resource'] == 'products':
            runner = DockerRunner(image=build['image'], output_root=folder/'harness', timeout=test_timeout)
        else:
            runner = ResourceDockerRunner(spec, image=build['image'], output_root=folder/'harness', timeout=test_timeout)
        ready = runner.check_reference()
        report.update(readiness_status=ready['status'], readiness_image_id=ready.get('image_id'),
                      readiness_summary=ready.get('summary'), readiness_directory=ready.get('run_directory'))
        if style['status'] == 'ERROR' or ready['status'] == 'ERROR':
            report['status'] = 'ERROR'
        else:
            report['status'] = 'READY' if style['status'] == 'PASSED_STYLE' and ready['status'] == 'READY' else 'NOT_READY'
    except (OSError, SandboxError) as exc:
        report.update(status='ERROR', detail=str(exc))
    (folder/'readiness_v3.json').write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    return folder, report
