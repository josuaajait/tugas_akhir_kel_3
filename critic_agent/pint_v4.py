"""Verify the Pint environment before using the existing isolated runner."""

import hashlib
import json
from pathlib import Path
import re
import subprocess

from .pint import PintRunner
from .process import OutputLimitError
from .sandbox import SandboxError


PINT_VERSION = '1.32.3'
PINT_PRESET = 'laravel'
IMAGE_ID = re.compile(r'sha256:[a-f0-9]{64}')
_INSPECT = ('{{.Id}} {{index .Config.Labels "org.critic.pint-version"}} '
            '{{index .Config.Labels "org.critic.pint-preset"}}')


class VerifiedPintRunner(PintRunner):
    def __init__(self, *, expected_image_id=None, **kwargs):
        super().__init__(**kwargs)
        if expected_image_id is not None and not IMAGE_ID.fullmatch(expected_image_id):
            raise ValueError('Identitas image Pint yang diharapkan tidak valid.')
        self.expected_image_id = expected_image_id
        self._identity = None

    def preflight(self):
        """Return the verified identity and pin subsequent checks to that image."""
        if self._identity is not None and self.image == self._identity['image_id']:
            return dict(self._identity)
        try:
            identity = self.execute(['docker', 'image', 'inspect', '--format', _INSPECT, self.image],
                                    capture_output=True, timeout=10, shell=False)
            fields = identity.stdout.decode('utf-8', errors='replace').split()
            if identity.returncode or len(fields) != 3 or not IMAGE_ID.fullmatch(fields[0]):
                detail = identity.stderr.decode('utf-8', errors='replace').strip()[:2000]
                raise SandboxError(f'Identitas image Pint tidak dapat diverifikasi. {detail}')
            image_id, version, preset = fields
            if self.expected_image_id is not None and image_id != self.expected_image_id:
                raise SandboxError('Identitas image Pint berbeda dari image yang dikunci.')
            if (version, preset) != (PINT_VERSION, PINT_PRESET):
                raise SandboxError('Label versi atau preset image Pint tidak sesuai profil v4.')
            process = self.execute(
                ['docker', 'run', '--rm', '--pull=never', '--network=none', '--read-only',
                 '--log-driver=none', '--cap-drop=ALL', '--security-opt=no-new-privileges', '--user=10001:10001',
                 '--memory=256m', '--cpus=1', '--pids-limit=64',
                 '--tmpfs', '/tmp:rw,nosuid,nodev,noexec,size=32m,mode=1777', image_id, '--version', '--no-ansi'],
                capture_output=True, timeout=self.timeout, shell=False)
            reported = process.stdout.decode('utf-8', errors='replace').strip()
            if process.returncode or reported != f'Pint {PINT_VERSION}':
                raise SandboxError(f'Versi executable Pint tidak dapat diverifikasi. {reported[:2000]}')
        except (OSError, OutputLimitError, subprocess.TimeoutExpired) as exc:
            raise SandboxError(f'Pra-pemeriksaan Pint gagal. {exc}') from exc
        self.image = image_id
        self._identity = {'image_id': image_id, 'pint_version': version, 'pint_preset': preset,
                          'pint_version_output': reported}
        return dict(self._identity)

    def check(self, candidate, controller):
        identity = self.preflight()
        candidate = Path(candidate)
        if candidate.stat().st_size > 1_000_000:
            raise SandboxError('Kandidat harus berupa file PHP maksimal 1 MB.')
        original = hashlib.sha256(candidate.read_bytes()).hexdigest()
        result = super().check(candidate, controller)
        verification = {'expected_identity': identity, 'source_sha256': original,
                        'preserved': hashlib.sha256(candidate.read_bytes()).hexdigest() == original}
        if (not verification['preserved'] or result.get('candidate_sha256') != original
                or (result['status'] != 'ERROR' and result.get('image_id') != identity['image_id'])):
            result.update(status='ERROR', reason='pint_source_or_image_changed')
        result.update(pint_version=identity['pint_version'], pint_preset=identity['pint_preset'],
                      verification=verification)
        path = Path(result['run_directory'])/'verification.json'
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        return result
