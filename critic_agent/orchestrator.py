"""Products verification and revision loop, with immutable per-attempt evidence."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import time
from uuid import uuid4

from . import __version__
from .feedback import build_feedback, collect_findings, revision_prompt
from .generation import extract_php, ExtractionError
from .ollama import ModelError
from .prompts import build_prompt
from .sandbox import SandboxError, validate_products_contract
from .typed_spec import load_spec
from .static import analyze, StaticEnvironmentError
from .typed_resources import resource_contract
from .provenance import model_request, run_provenance
from .console import progress, notice
from .laravel_profile import (SPEC_PROFILE, LARAVEL_PROFILES, LARAVEL_V4_PROFILE, ANALYZERS, PROFILES,
                              build_prompt_laravel, revision_prompt_laravel, combine_findings,
                              build_feedback_laravel, build_feedback_v4, profile_manifest)
from .laravel_profile_v4 import check_pint_for_v4
from .pint import pint_findings


def _write_json(path, data):
    temporary = path.with_suffix(path.suffix+'.tmp')
    temporary.write_bytes((json.dumps(data, ensure_ascii=False, indent=2)+'\n').encode('utf-8'))
    for attempt in range(6):
        try:
            temporary.replace(path)
            return
        except PermissionError as exc:
            # Windows can briefly deny replacement while another process holds the file.
            if getattr(exc, 'winerror', None) not in (5, 32, 33) or attempt == 5:
                raise
            time.sleep(0.02 * (2 ** attempt))


def _initial_archive(source, spec, client, *, allow_format_failure=False):
    source = Path(source).resolve(strict=True)
    manifest = json.loads((source/'run_manifest.json').read_text(encoding='utf-8-sig'))
    if load_spec(source/'spec.json') != spec:
        raise ValueError('Spesifikasi arsip awal berbeda dengan spesifikasi loop.')
    if manifest.get('model') != client.model or manifest.get('options') != client.options:
        raise ValueError('Model/options revisi harus sama dengan konfigurasi arsip awal.')
    if allow_format_failure and manifest.get('status') == 'FORMAT_FAIL':
        data = (source/'response.txt').read_bytes()
        if hashlib.sha256(data).hexdigest() != manifest.get('response_sha256'):
            raise ValueError('Hash respons awal tidak cocok dengan arsip generasi.')
        try:
            extract_php(data.decode('utf-8'))
        except ExtractionError:
            return source, manifest, data.decode('utf-8')
        raise ValueError('Arsip gagal format memuat kandidat yang dapat diekstrak.')
    data = (source/'initial_controller.php').read_bytes()
    if hashlib.sha256(data).hexdigest() != manifest.get('code_sha256'):
        raise ValueError('Hash kode awal tidak cocok dengan arsip generasi.')
    return source, manifest, data.decode('utf-8')


def run_products(spec, output_root, client, runner, *, initial_run=None,
                 max_revisions=3, static_analyzer=None, ab=None, profile=SPEC_PROFILE, style_runner=None):
    validate_products_contract(spec)
    return _run_loop(spec, output_root, client, runner, initial_run=initial_run,
                     max_revisions=max_revisions, static_analyzer=static_analyzer,
                     expected_tests=14, stage='products_revision_loop', ab=ab,
                     profile=profile, style_runner=style_runner)


def run_resource(spec, output_root, client, runner, *, initial_run=None,
                 max_revisions=3, static_analyzer=None, ab=None, profile=SPEC_PROFILE, style_runner=None,
                 report=None, approve=None):
    contract = resource_contract(spec)
    if (getattr(runner, 'spec', None) != spec
            or getattr(runner, 'contract_sha256', None) != contract['contract_sha256']
            or getattr(runner, 'candidate_tests', None) != contract['internal_tests']):
        raise ValueError('Runner harus terikat pada spesifikasi, template, dan jumlah test resource yang sama.')
    return _run_loop(spec, output_root, client, runner, initial_run=initial_run,
                     max_revisions=max_revisions, static_analyzer=static_analyzer,
                     expected_tests=contract['internal_tests'], stage='resource_revision_loop',
                     contract_sha256=contract['contract_sha256'], ab=ab,
                     profile=profile, style_runner=style_runner, report=report, approve=approve)


def _run_loop(spec, output_root, client, runner, *, initial_run, max_revisions, static_analyzer,
              expected_tests, stage, contract_sha256=None, ab=None, profile=SPEC_PROFILE, style_runner=None,
              report=None, approve=None):
    """report(label, entry, code) is an optional display hook called after each archived attempt.
    approve(label, next_revision) may return False to stop before the next revision; it never grants LOLOS."""
    if type(max_revisions) is not int or not 0 <= max_revisions <= 3:
        raise ValueError('Batas revisi harus bilangan bulat 0–3.')
    if profile not in PROFILES:
        raise ValueError('Profil loop tidak dikenal.')
    laravel = profile in LARAVEL_PROFILES
    laravel_v4 = profile == LARAVEL_V4_PROFILE
    if laravel and (style_runner is None or ab is not None):
        raise ValueError('Profil laravel membutuhkan runner Pint dan belum mendukung protokol A/B.')
    if laravel_v4 and not callable(getattr(style_runner, 'preflight', None)):
        raise ValueError('Profil v4 membutuhkan runner Pint dengan pra-pemeriksaan identitas.')
    if static_analyzer is None:
        static_analyzer = ANALYZERS[profile] if laravel else analyze
    imported = _initial_archive(initial_run, spec, client, allow_format_failure=ab is not None) if initial_run else None
    run_id = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_loop_'+uuid4().hex
    folder = Path(output_root)/run_id
    (folder/'attempts').mkdir(parents=True, exist_ok=False)
    history = {'run_id': run_id, 'status': 'RUNNING', 'stop_reason': None,
               'revision_count': 0, 'attempts': []}
    manifest = {'run_id': run_id, 'stage': stage, 'created_at': datetime.now(timezone.utc).isoformat(),
                'prototype_version': __version__, 'spec_id': spec['spec_id'], 'spec_version': spec['spec_version'],
                'model': client.model, 'endpoint': client.base_url, 'options': dict(client.options),
                'model_timeout_seconds': client.timeout, 'max_revisions': max_revisions,
                'environment': {'python': platform.python_version(), 'platform': platform.platform()},
                'status': 'RUNNING', 'initial_source': str(imported[0]) if imported else None,
                'expected_internal_tests': expected_tests}
    if contract_sha256 is not None:
        manifest['resource_contract_sha256'] = contract_sha256
    if ab is not None:
        manifest['ab'] = ab
    if laravel:
        manifest.update(profile_manifest(profile), pint_image=style_runner.image)
    _write_json(folder/'spec.json', spec)
    manifest['spec_sha256'] = hashlib.sha256((folder/'spec.json').read_bytes()).hexdigest()
    if imported:
        _write_json(folder/'initial_source_manifest.json', imported[1])
    progress('Mencatat konfigurasi model dan lingkungan...')
    manifest['provenance'] = run_provenance(client, runner, contract_sha256)
    _write_json(folder/'run_manifest.json', manifest)
    _write_json(folder/'history.json', history)
    (folder/'run.log').write_text('Resource revision loop started.\n', encoding='utf-8')
    previous_code = None
    previous_output = ''
    feedback = None
    final_code = None
    image_id = None
    style_image_id = None
    base_seed = client.options['seed']
    for iteration in range(max_revisions+1):
        label = 'Percobaan awal' if iteration == 0 else f'Revisi {iteration}'
        started = time.monotonic()
        attempt_folder = folder/'attempts'/str(iteration)
        attempt_folder.mkdir()
        entry = {'iteration': iteration, 'dynamic_status': 'skipped', 'findings': []}
        code = None
        try:
            if iteration == 0 and imported:
                progress(f'{label}: membaca kandidat dari arsip awal...')
                response_text = imported[2]
                response = {'response': response_text, 'origin': 'archived_generation', 'done': True}
                entry['model_called'] = False
                source_response = imported[0]/'response.json'
                if source_response.is_file():
                    (attempt_folder/'source_response.json').write_bytes(source_response.read_bytes())
            else:
                if laravel:
                    prompt = (build_prompt_laravel(spec) if iteration == 0
                              else revision_prompt_laravel(spec, previous_output, feedback))
                else:
                    prompt = build_prompt(spec) if iteration == 0 else revision_prompt(spec, previous_output, feedback)
                (attempt_folder/'prompt.txt').write_bytes(prompt.encode('utf-8'))
                entry['prompt_sha256'] = hashlib.sha256(prompt.encode('utf-8')).hexdigest()
                entry['model_called'] = True
                if ab is not None and iteration:
                    client.options['seed'] = ab['revision_seeds'][iteration-1]
                try:
                    progress(f'{label}: Qwen menghasilkan controller...')
                    response = client.generate(prompt)
                finally:
                    entry['model_request'] = model_request(client)
                    client.options['seed'] = base_seed
                response_text = response['response']
            history['revision_count'] = iteration
            _write_json(attempt_folder/'response.json', response)
            (attempt_folder/'response.txt').write_bytes(response_text.encode('utf-8'))
            try:
                code = extract_php(response_text)
            except ExtractionError as exc:
                code = None
                entry['findings'] = [{'source': 'format', 'location': {'response': 'model'},
                                      'explanation': str(exc), 'evidence': response_text[:1200]}]
            final_code = code
            if code is not None:
                code_bytes = code.encode('utf-8')
                candidate = attempt_folder/'controller.php'
                candidate.write_bytes(code_bytes)
                entry['code_sha256'] = hashlib.sha256(code_bytes).hexdigest()
                if iteration == 0:
                    (folder/'initial_controller.php').write_bytes(code_bytes)
                if iteration > 0 and previous_code == code:
                    notice(f'{label}: kode identik dengan percobaan sebelumnya; pengujian tidak diulang.', 'WARN')
                    entry.update(reused_from=iteration-1, dynamic_status='reused',
                                 findings=history['attempts'][-1]['findings'])
                    history.update(status='BELUM LOLOS', stop_reason='identical_code')
                else:
                    progress(f'{label}: memeriksa sintaks dan struktur PHP...' if not laravel else
                             f'{label}: memeriksa sintaks, struktur, dan aturan standar Laravel...')
                    static = static_analyzer(code, spec)
                    entry['static'] = static
                    if laravel_v4:
                        if static['mandatory_status'] == 'MANDATORY_CHECK_ERROR':
                            raise StaticEnvironmentError('Pemeriksaan wajib v4 mengalami galat lingkungan.')
                        style = check_pint_for_v4(static, code, candidate, spec['controller'], style_runner)
                        entry.update(style=style, style_status=style['status'])
                        current_style_image = style.get('image_id')
                        if style_image_id is not None and current_style_image not in (None, style_image_id):
                            raise SandboxError('Identitas image Pint berubah selama loop v4.')
                        if current_style_image is not None:
                            style_image_id = current_style_image
                    entry['findings'] = list(static['findings'])
                    if (static['structure_ok'] if laravel else not entry['findings']):
                        progress(f'{label}: menjalankan {expected_tests} test internal di Docker...')
                        dynamic = runner.check_candidate(candidate)
                        entry['dynamic'] = dynamic
                        entry['dynamic_status'] = dynamic['status']
                        if dynamic['status'] not in ('PASSED_INTERNAL', 'FAILED_INTERNAL'):
                            raise SandboxError(f"Pengujian dinamis tidak dapat dinilai: {dynamic.get('reason', dynamic['status'])}")
                        summary = dynamic.get('summary', {})
                        if summary.get('total') != expected_tests or type(summary.get('passed')) is not int:
                            raise SandboxError(f'Hasil dinamis tidak lengkap untuk kontrak {expected_tests} test.')
                        if dynamic['status'] == 'PASSED_INTERNAL' and (summary['passed'] != expected_tests or
                                any(summary.get(k) != 0 for k in ('failure', 'error', 'skipped'))):
                            raise SandboxError('Status sukses bertentangan dengan hasil test.')
                        current_image = dynamic.get('image_id')
                        if (not current_image or (image_id is not None and current_image != image_id)
                                or (ab is not None and current_image != ab['internal_image_id'])):
                            raise SandboxError('Identitas image berubah atau tidak tersedia.')
                        image_id = current_image
                        # Real DockerRunner exposes image so subsequent attempts use the pinned ID.
                        if hasattr(runner, 'image'):
                            runner.image = image_id
                        if laravel_v4:
                            passed = dynamic['status'] == 'PASSED_INTERNAL'
                            style_findings = static['rule_results']['LV-G01']['findings']
                            other_findings = [f for f in static['findings'] if f.get('check') != 'LV-G01']
                            entry['findings'] = combine_findings(other_findings, None if passed else dynamic,
                                                                 style_findings)
                            if passed and static['mandatory_status'] == 'MANDATORY_RULES_PASSED':
                                history.update(status='LOLOS', stop_reason='all_checks_passed')
                            elif not passed:
                                _write_json(attempt_folder/'dynamic.json', dynamic)
                        elif laravel:
                            progress(f'{label}: memeriksa gaya kode dengan Laravel Pint di Docker...')
                            style = style_runner.check(candidate, spec['controller'])
                            entry['style'] = style
                            entry['style_status'] = style['status']
                            if style['status'] not in ('PASSED_STYLE', 'FAILED_STYLE'):
                                raise SandboxError(f"Pint tidak dapat dinilai: {style.get('reason', style['status'])}")
                            if style_image_id is not None and style.get('image_id') != style_image_id:
                                raise SandboxError('Identitas image Pint berubah atau tidak tersedia.')
                            style_image_id = style.get('image_id')
                            style_runner.image = style_image_id
                            style_findings = pint_findings(style, spec['controller'])
                            passed = dynamic['status'] == 'PASSED_INTERNAL'
                            entry['findings'] = combine_findings(static['findings'], None if passed else dynamic,
                                                                 style_findings)
                            if passed and not entry['findings']:
                                history.update(status='LOLOS', stop_reason='all_checks_passed')
                            elif not passed:
                                _write_json(attempt_folder/'dynamic.json', dynamic)
                        elif dynamic['status'] == 'PASSED_INTERNAL':
                            history.update(status='LOLOS', stop_reason='all_checks_passed')
                        else:
                            entry['findings'] = collect_findings([], dynamic)
                            _write_json(attempt_folder/'dynamic.json', dynamic)
            if history['status'] == 'RUNNING':
                if laravel_v4 and entry.get('static', {}).get('mandatory_status') == 'MANDATORY_CHECKS_INCOMPLETE' and (
                        entry['dynamic_status'] != 'FAILED_INTERNAL'):
                    history.update(status='BELUM LOLOS', stop_reason='mandatory_checks_incomplete')
                elif iteration == max_revisions:
                    history.update(status='BELUM LOLOS', stop_reason='max_revisions')
                else:
                    dynamic = entry.get('dynamic')
                    if laravel_v4:
                        observed = entry.get('static', {}).get('findings', entry['findings'])
                        feedback = build_feedback_v4(observed, dynamic if entry['dynamic_status'] == 'FAILED_INTERNAL'
                                                     else None, iteration)
                    elif laravel:
                        feedback = build_feedback_laravel(combine_findings(entry['findings'], None, [])
                                                          if code is None or not entry.get('static', {}).get('structure_ok')
                                                          else entry['findings'], iteration)
                    else:
                        feedback = build_feedback(entry['findings'] if dynamic is None else [], dynamic, iteration)
                    if not feedback['findings']:
                        raise SandboxError('Pemeriksaan gagal tanpa temuan yang dapat dikirim sebagai feedback.')
                    if ab is not None and ab['condition'] == 'B':
                        feedback = {'message': 'Keluaran ini belum lolos pemeriksaan. Periksa dan perbaiki agar sesuai '
                                               'spesifikasi. Kembalikan satu berkas controller PHP.'}
                    _write_json(attempt_folder/'feedback.json', feedback)
                    previous_code, previous_output = code, response_text
        except ModelError as exc:
            history.update(status='ERROR', stop_reason='model_error')
            entry['error'] = str(exc)
            if exc.response is not None:
                _write_json(attempt_folder/'response.json', exc.response)
        except (SandboxError, StaticEnvironmentError, OSError) as exc:
            history.update(status='ERROR', stop_reason='environment_error')
            entry['error'] = str(exc)
        finally:
            entry['elapsed_seconds'] = round(time.monotonic()-started, 6)
            history['attempts'].append(entry)
            _write_json(attempt_folder/'result.json', entry)
            _write_json(folder/'history.json', history)
            with (folder/'run.log').open('a', encoding='utf-8') as log:
                log.write(f"Attempt {iteration}: {entry['dynamic_status']}, status={history['status']}\n")
        if report is not None:
            report(label, entry, code)
        if history['status'] == 'ERROR':
            notice(f"{label}: {entry.get('error', 'pemeriksaan tidak dapat dinilai')}", 'ERROR')
        elif entry.get('dynamic'):
            tests = entry['dynamic'].get('summary', {})
            message = f"{label}: {tests.get('passed')}/{tests.get('total')} test internal lulus."
            if laravel:
                rules = sum(f.get('source') == 'laravel' for f in entry['findings'])
                message += f' {rules} pelanggaran standar Laravel.'
            notice(message, 'OK' if history['status'] == 'LOLOS' else 'WARN')
        elif entry['dynamic_status'] != 'reused':
            notice(f"{label}: {len(entry['findings'])} temuan; test dinamis dilewati.", 'WARN')
        if history['status'] == 'RUNNING' and approve is not None and not approve(label, iteration+1):
            history.update(status='BELUM LOLOS', stop_reason='user_stopped')
            _write_json(folder/'history.json', history)
            with (folder/'run.log').open('a', encoding='utf-8') as log:
                log.write(f'Stopped by user after attempt {iteration}.\n')
        if history['status'] == 'RUNNING':
            notice(f'Feedback disimpan; melanjutkan ke revisi {iteration+1}.')
        if history['status'] != 'RUNNING':
            break
    if final_code is not None:
        (folder/'final_controller.php').write_bytes(final_code.encode('utf-8'))
    manifest.update(status=history['status'], stop_reason=history['stop_reason'],
                    revision_count=history['revision_count'], image_id=image_id,
                    final_code_available=final_code is not None)
    if laravel:
        manifest['pint_image_id'] = style_image_id
    _write_json(folder/'run_manifest.json', manifest)
    return folder
