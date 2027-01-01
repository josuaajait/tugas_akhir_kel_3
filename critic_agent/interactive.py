"""Interactive specification entry and preparation for the existing resource loop."""
from datetime import datetime, timezone
import hashlib
import json
import math
import os
import re
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from uuid import uuid4

from .doctor import doctor
from .ollama import OllamaClient
from .orchestrator import run_resource
from .process import bounded_run, OutputLimitError
from . import typed_resources
from .typed_resources import ResourceDockerRunner
from .sandbox import SandboxError
from .spec import SpecError
from .spec_input import (GUIDE, SCHEMA, SCHEMA_NAME, SpecProblems,
                         build_template, format_problems, load_user_specs, summary)
from .code_report import render_attempt
from .console import current_console, progress
from .laravel_profile import PROFILES, LARAVEL_PROFILE, LARAVEL_PROFILES, LARAVEL_V4_PROFILE
from .pint import PintRunner, DEFAULT_IMAGE as PINT_IMAGE
from .pint_v4 import VerifiedPintRunner


ROOT = Path(__file__).resolve().parents[1]


def _write(text):
    console = current_console()
    if console is None:
        print(text, file=sys.stderr, flush=True)
    else:
        console.message(text)


def _read(prompt):
    console = current_console()
    if console is not None and console.pretty:
        return console.read(prompt)
    print(prompt, end='', file=sys.stderr, flush=True)
    return input()


def _ask(prompt, convert, read, write):
    while True:
        try:
            return convert(read(prompt).strip())
        except ValueError as exc:
            write(str(exc))


def _yes_no(value):
    if value.lower() in ('y', 'ya'):
        return True
    if value.lower() in ('n', 'tidak'):
        return False
    raise ValueError('Jawab y/ya atau n/tidak.')


TERMINAL_EDITORS = {'nano', 'vi', 'vim', 'nvim', 'emacs', 'micro', 'pico', 'joe', 'ne', 'helix', 'hx'}


def open_in_editor(path):
    """Best effort: open the spec file without blocking, so saves can be checked live."""
    editor = os.environ.get('VISUAL') or os.environ.get('EDITOR')
    try:
        if editor:
            command = shlex.split(editor, posix=os.name != 'nt')+[str(path)]
            if Path(command[0]).stem.lower() in TERMINAL_EDITORS:
                # A terminal editor owns the terminal; the file is checked after it closes.
                subprocess.run(command, check=False)
            else:
                subprocess.Popen(command)
            return True
        code = shutil.which('code')
        if code:
            subprocess.Popen([code, str(path)])
        elif os.name == 'nt':
            subprocess.Popen(['notepad.exe', str(path)])
        elif sys.platform == 'darwin':
            subprocess.Popen(['open', '-t', str(path)])
        else:
            subprocess.Popen(['xdg-open', str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except OSError:
        return False


def _signature(path):
    try:
        info = Path(path).stat()
    except OSError:
        return None
    return info.st_mtime_ns, info.st_size


def watch_file(path, signature, *, interval=0.4, sleep=time.sleep):
    """Block until the file is saved again (its size/mtime change and then settle)."""
    while True:
        sleep(interval)
        current = _signature(path)
        if current is not None and current != signature:
            sleep(interval)
            if _signature(path) == current:
                return current


def _columns(value):
    if value.lower() in ('batal', 'cancel', 'q'):
        raise EOFError('dibatalkan pengguna')
    try:
        numbers = [int(part) for part in value.split(',')]
    except ValueError:
        raise ValueError('Masukkan angka, contoh 3 (satu tabel) atau 3,4 (dua tabel).') from None
    if min(numbers) < 1:
        raise ValueError('Minimal 1 kolom.')
    return numbers


def collect_spec(*, read=None, write=_write, spec_file=None, open_file=None, wait=None):
    """Return (list of internal contracts, one per table, exact user text).

    wait(path, signature) blocks until the file is saved (live mode). Without it the user
    presses Enter after saving (used for piped input and tests).
    """
    read = read or _read
    template = None
    if spec_file is None:
        columns = _ask('Berapa kolom yang dibutuhkan? (beberapa tabel: pisahkan dengan koma, contoh 3,4) ',
                       _columns, read, write)
        folder = Path(tempfile.mkdtemp(prefix='critic-spec-'))
        spec_file = folder/'spesifikasi.jsonc'
        template = build_template(columns)
        spec_file.write_text(template, encoding='utf-8')
        (folder/SCHEMA_NAME).write_text(json.dumps(SCHEMA, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        write(GUIDE)
        write(f'File yang diisi : {spec_file}')
        write(f'Keluar dulu? Lanjutkan nanti: python -m critic_agent start --spec-file "{spec_file}"')
        if open_file is not None and not open_file(spec_file):
            write('Editor tidak dapat dibuka otomatis. Buka file di atas secara manual.')
        check_now = False
    else:
        spec_file = Path(spec_file)
        write(f'Membaca spesifikasi dari {spec_file}')
        check_now = True
    signature, previous, announce, last_rendered = _signature(spec_file), None, True, None
    while True:
        if not check_now:
            if wait is not None:
                if announce:
                    write('Menunggu file disimpan (Ctrl+S)… tekan Ctrl+C untuk batal.')
                    announce = False
                signature = wait(spec_file, signature)
            else:
                answer = read('Tekan Enter setelah file DISIMPAN (ketik "batal" untuk keluar): ').strip().lower()
                if answer in ('batal', 'cancel', 'q'):
                    raise EOFError('dibatalkan pengguna')
        check_now = False
        try:
            text = spec_file.read_text(encoding='utf-8-sig')
        except (OSError, UnicodeError) as exc:
            write(f'File tidak dapat dibaca: {exc}')
            continue
        if text == previous or text == template:
            if wait is None:
                write('File belum berubah — perubahan belum tersimpan. Tekan Ctrl+S di editor dan pastikan '
                      f'yang diedit adalah file ini:\n  {spec_file}')
            continue
        previous = text
        stamp = datetime.now().strftime('%H:%M:%S')
        try:
            specs = load_user_specs(text)
        except SpecProblems as exc:
            rendered = format_problems(exc)
            # Compare only the problem lines ("baris N: pesan"), not the code excerpts.
            key = re.findall(r'✗ (.*)', rendered)
            if key == last_rendered:
                # Same problems at the same lines: one short line instead of the whole block again.
                lines = sorted({int(n) for n in re.findall(r'baris (\d+):', rendered)})
                where = f" (baris {', '.join(map(str, lines))})" if lines else ''
                write(f'[{stamp}] Disimpan — masih {len(exc.problems)} masalah yang sama{where}.')
            else:
                write(f'[{stamp}] Disimpan — {len(exc.problems)} masalah:\n'+rendered)
                announce = True
            last_rendered = key
            continue
        except SpecError as exc:
            write(f'[{stamp}] Disimpan — belum valid:\n  ✗ {exc}')
            announce = True
            continue
        write(f'[{stamp}] Disimpan — valid ✓\n'+'\n\n'.join(summary(spec) for spec in specs))
        if _ask('Ringkasan sudah sesuai? (y = lanjut, n = edit file lagi): ', _yes_no, read, write):
            return specs, text
        write(f'Silakan edit lagi lalu simpan: {spec_file}')
        announce = True


def _save(path, data):
    temporary = path.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    temporary.replace(path)


FULL_CHMOD = 'RUN chmod -R a+rX /opt/harness /opt/critic-runtime.php'
# The base image already made /opt/harness readable; only the copied files need it.
COPIED_CHMOD = 'RUN chmod -R a+rX '+' '.join(
    '/opt/harness/'+name for name in ('app', 'database', 'routes', 'tests', 'critic', 'phpunit.xml'))+' /opt/critic-runtime.php'


def build_resource(spec, output_root, **kwargs):
    """Same harness, without copying all of vendor/ into a new layer (minutes per table).

    The Dockerfile is replaced here because resources.py and typed_resources.py are part of
    the contract fingerprint. Not thread-safe, like typed_resources._dispatching.
    """
    render = typed_resources.render_resource

    def render_fast(spec):
        files = render(spec)
        if files['Dockerfile'].count(FULL_CHMOD) != 1:
            raise ValueError('Dockerfile resources.py berubah; langkah chmod perlu ditinjau.')
        files['Dockerfile'] = files['Dockerfile'].replace(FULL_CHMOD, COPIED_CHMOD)
        return files

    typed_resources.render_resource = render_fast
    try:
        return typed_resources.build_resource(spec, output_root, **kwargs)
    finally:
        typed_resources.render_resource = render


def _docker(command, folder, name, timeout):
    """Archive each trusted preparation command, including failed/partial output."""
    record = {'command': command, 'timeout_seconds': timeout}
    stdout, stderr = b'', b''
    try:
        result = bounded_run(command, timeout=timeout, capture_output=True, shell=False)
        stdout, stderr = result.stdout, result.stderr
        record['exit_code'] = result.returncode
        return result
    except (subprocess.TimeoutExpired, OutputLimitError) as exc:
        stdout, stderr = exc.output or b'', exc.stderr or b''
        record['error'] = str(exc)
        raise
    except OSError as exc:
        record['error'] = str(exc)
        raise
    finally:
        (folder/(name+'.stdout.log')).write_bytes(stdout)
        (folder/(name+'.stderr.log')).write_bytes(stderr)
        _save(folder/(name+'.json'), record)


def prepare_base(folder, *, timeout, write=_write):
    inspection = _docker(['docker', 'image', 'inspect', '--format', '{{.Id}}', 'critic-laravel:dev'],
                         folder, 'base-inspect', timeout)
    if inspection.returncode == 0:
        return 'critic-laravel:dev'
    image = 'critic-interactive-base-'+uuid4().hex+':dev'
    write('Menyiapkan image dasar Laravel. Build pertama memerlukan jaringan dan dapat memakan waktu.')
    result = _docker(['docker', 'build', '--tag', image, str(ROOT/'harness')], folder, 'base-build', timeout)
    if result.returncode:
        raise SandboxError('Build image dasar gagal. Baca base-build.stderr.log pada folder sesi.')
    return image


def prepare_mysql(folder, base, *, timeout, write=_write):
    # Rebuilt on top of whichever base this session uses; Docker's layer cache makes repeats fast.
    image = 'critic-interactive-mysql-'+uuid4().hex+':dev'
    write('Menyiapkan lapisan database MySQL (server MariaDB). Build pertama memerlukan jaringan.')
    result = _docker(['docker', 'build', '--tag', image, '--build-arg', 'BASE_IMAGE='+base,
                      str(ROOT/'harness'/'mysql')], folder, 'mysql-build', timeout)
    if result.returncode:
        raise SandboxError('Build image MySQL gagal. Baca mysql-build.stderr.log pada folder sesi.')
    return image


def prepare_pint(folder, *, timeout, write=_write):
    inspection = _docker(['docker', 'image', 'inspect', '--format', '{{.Id}}', PINT_IMAGE],
                         folder, 'pint-inspect', timeout)
    if inspection.returncode == 0:
        return PINT_IMAGE
    image = 'critic-interactive-pint-'+uuid4().hex+':dev'
    write('Menyiapkan image Laravel Pint. Build pertama memerlukan jaringan.')
    result = _docker(['docker', 'build', '--tag', image, str(ROOT/'harness'/'pint')], folder, 'pint-build', timeout)
    if result.returncode:
        raise SandboxError('Build image Pint gagal. Baca pint-build.stderr.log pada folder sesi.')
    return image


HINTS = {
    'docker': 'Buka Docker Desktop dan tunggu sampai statusnya "Engine running", lalu cek dengan: docker version',
    'ollama': 'Jalankan aplikasi Ollama (atau perintah: ollama serve).',
    'qwen': 'Unduh modelnya dengan: ollama pull {model}',
    'php': 'Pasang PHP dan pastikan perintah php ada di PATH.',
    'python': 'Gunakan Python 3.11 atau lebih baru.',
}


def check_prerequisites(model):
    """doctor() checks the development Qwen name; start must check the selected model."""
    prerequisites = doctor()
    checks = prerequisites['checks']
    if checks.get('ollama', {}).get('ok'):
        checks['qwen'] = {'ok': model in checks['ollama']['detail'], 'detail': f'Model yang dipilih {model}'}
    prerequisites['ready'] = all(check.get('ok') for check in checks.values())
    return prerequisites


def ensure_prerequisites(model, *, read, write):
    """Before the user writes a spec: report missing tools with a fix and allow a re-check."""
    while True:
        progress('Memeriksa Docker, Ollama, PHP, dan model sebelum mengisi spesifikasi...')
        prerequisites = check_prerequisites(model)
        if prerequisites['ready']:
            write('Prasyarat siap: Docker, Ollama, PHP, dan model tersedia.')
            return prerequisites
        lines = ['Prasyarat belum siap — perbaiki dulu agar spesifikasi bisa langsung dijalankan:']
        for name, check in prerequisites['checks'].items():
            if not check.get('ok'):
                if name == 'qwen' and not prerequisites['checks'].get('ollama', {}).get('ok'):
                    continue  # the model cannot be checked while Ollama itself is down
                lines.append(f'  ✗ {name}: '+HINTS.get(name, str(check.get('detail', 'tidak siap'))).format(model=model))
        write('\n'.join(lines))
        answer = read('Enter = cek ulang, "lanjut" = tetap isi spesifikasi dulu, "batal" = keluar: ').strip().lower()
        if answer in ('batal', 'cancel', 'q'):
            raise EOFError('dibatalkan pengguna')
        if answer == 'lanjut':
            write('Spesifikasi tetap bisa diisi; prasyarat diperiksa lagi sebelum dijalankan.')
            return prerequisites

def start_interactive(output_root, *, model='qwen2.5:7b-instruct', temperature=0.2, seed=42,
                      timeout=300, test_timeout=120, build_timeout=600, max_revisions=3,
                      read=None, write=_write, profile=LARAVEL_PROFILE, spec_file=None, open_file=None,
                      wait=None, precheck=False, database='sqlite', approve_iterations=False):
    # Validate CLI options before asking questions or creating any files.
    client = OllamaClient(model=model, temperature=temperature, seed=seed, timeout=timeout)
    if any(not math.isfinite(value) or value <= 0 for value in (test_timeout, build_timeout)):
        raise ValueError('Timeout build dan test harus positif dan finite.')
    if type(max_revisions) is not int or not 0 <= max_revisions <= 3:
        raise ValueError('Maksimal revisi harus 0–3.')
    if profile not in PROFILES:
        raise ValueError('Profil loop tidak dikenal.')
    if database not in ('sqlite', 'mysql'):
        raise ValueError('Database harus sqlite atau mysql.')
    read = read or _read
    session = entry = folder = None
    result = {'status': 'CANCELLED', 'stage': 'input'}
    try:
        if precheck:
            ensure_prerequisites(model, read=read, write=write)
        specs, source = collect_spec(read=read, write=write, spec_file=spec_file,
                                     open_file=open_file, wait=wait)
        # One table keeps the original single-spec session layout and result keys.
        spec = specs[0] if len(specs) == 1 else specs
        write(f'Model {model}, suhu {temperature}, seed {seed}, maksimal {max_revisions} revisi.')
        if not _ask('Simpan dan jalankan self-debugging? (y/n): ', _yes_no, read, write):
            return result
        session = Path(output_root).resolve()/(
            datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_interactive_'+uuid4().hex)
        session.mkdir(parents=True, exist_ok=False)
        _save(session/'spec.json', spec)
        # Keep the user's exact input (with comments) next to the converted contract.
        (session/'spec-input.jsonc').write_text(source, encoding='utf-8')
        result = {'status': 'RUNNING', 'stage': 'prerequisites',
                  'session_directory': str(session), 'spec_file': str(session/'spec.json'),
                  'spec_sha256': hashlib.sha256((session/'spec.json').read_bytes()).hexdigest(),
                  'spec_input_sha256': hashlib.sha256((session/'spec-input.jsonc').read_bytes()).hexdigest(),
                  'configuration': {'model': model, 'options': client.options,
                                    'model_timeout_seconds': timeout, 'test_timeout_seconds': test_timeout,
                                    'build_timeout_seconds': build_timeout, 'max_revisions': max_revisions,
                                    'profile': profile, 'database': database,
                                    'approve_iterations': approve_iterations},
                  'created_at': datetime.now(timezone.utc).isoformat()}
        _save(session/'session.json', result)
        write(f'Spesifikasi dan riwayat sesi disimpan di {session}')
        write('Memeriksa Python, PHP, Docker, dan model Ollama.')
        progress('Memeriksa prasyarat Python, PHP, Docker, dan Ollama...')
        # Checked again here: the environment may change while the user fills in the spec.
        prerequisites = check_prerequisites(model)
        _save(session/'prerequisites.json', prerequisites)
        if not prerequisites['ready']:
            failed = [f"{name}: {check.get('detail', 'tidak siap')}"
                      for name, check in prerequisites['checks'].items() if not check.get('ok')]
            raise SandboxError('Prasyarat belum siap. '+' | '.join(failed))
        result['stage'] = 'prepare_base'
        _save(session/'session.json', result)
        progress('Menyiapkan image dasar Laravel...')
        base = prepare_base(session, timeout=build_timeout, write=write)
        if database == 'mysql':
            base = prepare_mysql(session, base, timeout=build_timeout, write=write)
        command_index = 0

        def execute(command, **kwargs):
            nonlocal command_index
            command_index += 1
            return _docker(command, session, f'resource-command-{command_index}', kwargs['timeout'])

        def report(label, entry, code):
            # Display only; a rendering problem must never change or abort the archived run.
            try:
                write(render_attempt(label, entry, code))
            except Exception as exc:  # noqa: BLE001
                write(f'{label}: tampilan kode tidak dapat dibuat ({exc}). Lihat arsip attempts/.')

        def approve(label, revision):
            enough = _ask(f"{label} ({entry.get('table', 'controller')}) belum lolos. Sudah cukup? "
                          f'(y = berhenti di sini, n = lanjut revisi {revision}): ', _yes_no, read, write)
            return not enough

        def stage(name, **values):
            result['stage'] = name
            entry.update(values, stage=name)
            _save(session/'session.json', result)

        style = None
        result['base_image'] = base
        if len(specs) > 1:
            result['tables'] = []
        # shortcut: tables run one after another, each as its own resource and loop; no relations between them.
        for number, spec in enumerate(specs, 1):
            entry, folder = result, session
            if len(specs) > 1:
                entry = {'table': spec['resource'], 'status': 'RUNNING'}
                result['tables'].append(entry)
                folder = session/'tables'/spec['resource']
                folder.mkdir(parents=True)
                write(f"Tabel {number} dari {len(specs)}: {spec['resource']}")
            image = 'critic-interactive-'+uuid4().hex+':dev'
            stage('build_resource', image=image)
            write('Membangun harness sesuai spesifikasi.')
            progress('Membangun harness sesuai spesifikasi...')
            build = build_resource(spec, folder/'builds', image=image, base_image=base,
                                   timeout=build_timeout, execute=execute)
            entry['build_directory'] = str(build.resolve())
            build_result = json.loads((build/'build_result.json').read_text(encoding='utf-8'))
            if build_result['status'] != 'BUILT':
                raise SandboxError(build_result.get('detail') or build_result.get('reason') or 'Build resource gagal.')
            stage('readiness')
            write('Memeriksa kesiapan harness Docker.')
            progress('Memeriksa kesiapan harness Docker...')
            runner = ResourceDockerRunner(spec, image=image, output_root=folder/'harness', timeout=test_timeout)
            readiness = runner.check_reference()
            _save(folder/'readiness.json', readiness)
            if readiness['status'] != 'READY':
                raise SandboxError('Harness belum siap. Baca readiness.json pada folder sesi.')
            runner.image = readiness['image_id']
            if profile in LARAVEL_PROFILES and style is None:
                stage('prepare_pint')
                progress('Menyiapkan Laravel Pint...')
                pint_image = prepare_pint(session, timeout=build_timeout, write=write)
                style_class = VerifiedPintRunner if profile == LARAVEL_V4_PROFILE else PintRunner
                style = style_class(image=pint_image, output_root=session/'pint', timeout=test_timeout)
                result['pint_image'] = pint_image
            stage('loop', image_id=runner.image)
            write('Menjalankan Qwen dan loop self-debugging. Setiap percobaan diarsipkan.')
            run = run_resource(spec, folder/'runs', client, runner, max_revisions=max_revisions,
                               profile=profile, style_runner=style, report=report,
                               approve=approve if approve_iterations else None)
            history = json.loads((run/'history.json').read_text(encoding='utf-8'))
            entry.update(status=history['status'], stop_reason=history['stop_reason'],
                         revision_count=history['revision_count'], run_directory=str(run.resolve()))
        if len(specs) > 1:
            statuses = [table['status'] for table in result['tables']]
            result['status'] = next((s for s in ('ERROR', 'BELUM LOLOS') if s in statuses), 'LOLOS')
        result['stage'] = 'completed'
        return result
    except (EOFError, KeyboardInterrupt):
        result.update(status='CANCELLED', reason='input_or_execution_cancelled')
        if entry is not None and entry is not result:
            entry.update(status='CANCELLED')
        if session is not None and result.get('stage') == 'loop':
            # This table owns at most one new loop. Close only its interrupted archive.
            for run in (folder/'runs').glob('*_loop_*'):
                if not (run/'history.json').is_file() or not (run/'run_manifest.json').is_file():
                    continue
                history = json.loads((run/'history.json').read_text(encoding='utf-8'))
                if history['status'] == 'RUNNING':
                    history.update(status='ERROR', stop_reason='user_cancelled')
                    if history['attempts']:
                        last = history['attempts'][-1]
                        last['error'] = 'Eksekusi dibatalkan pengguna.'
                        _save(run/'attempts'/str(last['iteration'])/'result.json', last)
                    _save(run/'history.json', history)
                    manifest = json.loads((run/'run_manifest.json').read_text(encoding='utf-8'))
                    manifest.update(status='ERROR', stop_reason='user_cancelled',
                                    revision_count=history['revision_count'], final_code_available=False)
                    _save(run/'run_manifest.json', manifest)
                entry['run_directory'] = str(run.resolve())
        return result
    except (OSError, ValueError, SandboxError, subprocess.TimeoutExpired, OutputLimitError) as exc:
        result.update(status='ERROR', reason=str(exc))
        if entry is not None and entry is not result:
            entry.update(status='ERROR', reason=str(exc))
        return result
    finally:
        if session is not None:
            _save(session/'session.json', result)
