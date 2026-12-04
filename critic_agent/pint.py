"""LV-G01: Laravel Pint (preset laravel, pinned version) in an isolated Docker container.

Pint only tokenizes and formats the candidate file; it does not execute it. The file is
mounted read-only under its PSR-4 file name so `psr_autoloading` judges the real class name.
"""
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
from uuid import uuid4

from .process import bounded_run, OutputLimitError
from .sandbox import SandboxError

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_IMAGE = 'critic-pint:dev'
TABLE_PATH = Path(__file__).with_name('data')/'pint_laravel_rules.json'
PINT_DOCS = 'https://laravel.com/docs/12.x/pint#presets'
ARGUMENTS = ['--test', '--no-config', '--preset=laravel', '--format=json', '-v', '--no-ansi']


def explanation_table():
    return json.loads(TABLE_PATH.read_text(encoding='utf-8'))


def pint_findings(result, controller):
    """One LV-G01 finding per Pint rule that would change the file."""
    table = explanation_table()['rules']
    findings = []
    for fixer in result.get('fixers', []):
        entry = table.get(fixer)
        summary = entry['summary'] if entry else 'Rule outside the pinned laravel preset table.'
        configuration = json.dumps(entry['configuration'], ensure_ascii=False) if entry else 'unknown'
        findings.append({'source': 'laravel', 'check': 'LV-G01',
                         'location': {'class': controller, 'pint_rule': fixer},
                         'explanation': f'Laravel Pint (preset laravel) rule `{fixer}`: {summary} '
                                        f'Configuration: {configuration}. The diff shows the expected formatting.',
                         'evidence': (result.get('diff') or fixer)[:1200], 'documentation': PINT_DOCS})
    return findings


def parse_pint(exit_code, stdout, expected_name):
    try:
        report = json.loads(stdout.decode('utf-8'))
    except (UnicodeError, ValueError) as exc:
        raise SandboxError('Keluaran Pint bukan JSON yang valid.') from exc
    files = report.get('files') if isinstance(report, dict) else None
    if not isinstance(files, list) or len(files) > 1:
        raise SandboxError('Laporan Pint tidak berisi daftar file yang valid.')
    if exit_code == 0 and not files:
        return {'status': 'PASSED_STYLE', 'fixers': [], 'diff': ''}
    if exit_code == 1 and len(files) == 1:
        entry = files[0]
        name = str(entry.get('name', '')).replace('\\', '/')
        fixers = entry.get('appliedFixers')
        if not name.endswith('/'+expected_name) and name != expected_name:
            raise SandboxError('Pint melaporkan file yang tidak diharapkan.')
        if not isinstance(fixers, list) or not fixers or not all(isinstance(f, str) and re.fullmatch(r'[A-Za-z_/]+', f)
                                                               for f in fixers):
            raise SandboxError('Pint gagal tanpa daftar aturan yang dapat dibaca.')
        return {'status': 'FAILED_STYLE', 'fixers': sorted(set(fixers)), 'diff': str(entry.get('diff', ''))[:20000]}
    raise SandboxError(f'Pint berakhir dengan kode {exit_code} dan laporan yang tidak konsisten.')


class PintRunner:
    def __init__(self, *, image=DEFAULT_IMAGE, output_root=Path('runs/pint'), timeout=60, execute=bounded_run):
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError('Timeout harus positif.')
        if not image or image.startswith('-') or any(c.isspace() for c in image):
            raise ValueError('Nama image Docker tidak valid.')
        self.image, self.output_root, self.timeout, self.execute = image, Path(output_root), timeout, execute

    def command(self, name, snapshot, file_name):
        return ['docker', 'run', '--name', name, '--pull=never', '--network=none', '--read-only',
                '--log-driver=none', '--cap-drop=ALL', '--security-opt=no-new-privileges', '--user=10001:10001',
                '--memory=256m', '--cpus=1', '--pids-limit=64',
                '--tmpfs', '/tmp:rw,nosuid,nodev,noexec,size=32m,mode=1777',
                '--mount', f'type=bind,src={snapshot.resolve()},dst=/input/{file_name},readonly',
                self.image, *ARGUMENTS, f'/input/{file_name}']

    def check(self, candidate, controller):
        if not re.fullmatch(r'[A-Z][A-Za-z0-9_]*Controller', controller):
            raise ValueError('Nama controller tidak valid untuk Pint.')
        candidate = Path(candidate).resolve(strict=True)
        if not candidate.is_file() or candidate.stat().st_size > 1_000_000:
            raise SandboxError('Kandidat harus berupa file PHP maksimal 1 MB.')
        if not shutil.which('docker'):
            raise SandboxError('Docker belum ditemukan; Pint tidak dijalankan di host.')
        run_id = 'critic-pint-'+uuid4().hex
        folder = self.output_root/run_id
        folder.mkdir(parents=True, exist_ok=False, mode=0o700)
        file_name = controller+'.php'
        snapshot = folder/file_name
        snapshot.write_bytes(candidate.read_bytes())
        if ',' in str(snapshot.resolve()):
            raise SandboxError('Path kandidat Pint tidak boleh mengandung koma.')
        command = self.command(run_id, snapshot, file_name)
        result = {'status': 'ERROR', 'reason': 'incomplete_run', 'run_directory': str(folder.resolve()),
                  'created_at': datetime.now(timezone.utc).isoformat(), 'image': self.image, 'command': command,
                  'timeout_seconds': self.timeout,
                  'candidate_sha256': hashlib.sha256(snapshot.read_bytes()).hexdigest()}
        try:
            identity = self.execute(['docker', 'image', 'inspect', '--format', '{{.Id}}', self.image],
                                    capture_output=True, timeout=10, shell=False)
            if identity.returncode:
                result.update(reason='image_unavailable',
                              detail=identity.stderr.decode('utf-8', errors='replace')[:4000])
                return result
            result['image_id'] = identity.stdout.decode('utf-8', errors='replace').strip()
            if not re.fullmatch(r'sha256:[a-f0-9]{64}', result['image_id']):
                raise SandboxError('Docker tidak mengembalikan image ID Pint yang valid.')
            command[command.index(self.image)] = result['image_id']
            process = self.execute(command, capture_output=True, timeout=self.timeout, shell=False)
            (folder/'stdout.log').write_bytes(process.stdout or b'')
            (folder/'stderr.log').write_bytes(process.stderr or b'')
            result['exit_code'] = process.returncode
            if process.returncode in (125, 126, 127):
                result['reason'] = 'docker_error'
            else:
                result.update(parse_pint(process.returncode, process.stdout or b'', file_name))
                result['reason'] = 'style_checked'
        except OutputLimitError:
            result['reason'] = 'output_limit'
        except subprocess.TimeoutExpired:
            result['reason'] = 'timeout'
        except (OSError, SandboxError) as exc:
            result.update(status='ERROR', reason='runner_error', detail=str(exc))
        finally:
            try:
                cleanup = self.execute(['docker', 'rm', '--force', run_id], capture_output=True, timeout=10, shell=False)
                result['cleanup_exit_code'] = cleanup.returncode
                if cleanup.returncode and result['status'] != 'ERROR':
                    result.update(status='ERROR', reason='cleanup_failed')
            except (OSError, subprocess.TimeoutExpired) as exc:
                result['cleanup_detail'] = str(exc)
                if result['status'] != 'ERROR':
                    result.update(status='ERROR', reason='cleanup_failed')
            (folder/'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        return result


def build_pint_image(image=DEFAULT_IMAGE, *, timeout=600, execute=subprocess.run, **kwargs):
    if not shutil.which('docker'):
        raise SandboxError('Docker belum ditemukan; image Pint belum bisa dibangun.')
    PintRunner(image=image)
    return execute(['docker', 'build', '--tag', image, str(ROOT/'harness'/'pint')], timeout=timeout,
                   shell=False, **kwargs)
