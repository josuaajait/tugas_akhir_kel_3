"""Independent evidence for labelling: pinned Pint (LV-G01) and the separate development reference suite.

Run from the repository root after collect.py:  python evaluation/laravel-usage-v3/evidence.py
Writes pint-evidence.json and reference-evidence.json. Neither uses Critic findings. Specs without a
reference profile (e.g. the interactive mahasiswa/siswa/minuman sessions) are recorded as no_reference_suite.
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from critic_agent.component_evaluation import reference_runner  # noqa: E402
from critic_agent.pint import PintRunner  # noqa: E402
from critic_agent.sandbox import SandboxError  # noqa: E402

SCRATCH = HERE.parents[1]/'work'/'laravel-usage-v3'  # work/ is Git-ignored


def main():
    pint, reference, runners = {}, {}, {}
    style = PintRunner(output_root=SCRATCH/'pint', timeout=120)
    for case in sorted((HERE/'cases').iterdir()):
        spec = json.loads((case/'spec.json').read_text(encoding='utf-8'))
        result = style.check(case/'controller.php', spec['controller'])
        pint[case.name] = {k: result.get(k) for k in ('status', 'fixers', 'image_id', 'candidate_sha256', 'reason')}
        key = json.dumps(spec, sort_keys=True)
        if key not in runners:
            try:
                runners[key] = reference_runner(spec, SCRATCH/'reference'/spec['spec_id'])
                runners[key].timeout = 180
            except (ValueError, SandboxError) as exc:
                runners[key] = str(exc)
        runner = runners[key]
        if isinstance(runner, str):
            reference[case.name] = {'status': 'no_reference_suite', 'reason': runner}
        else:
            raw = runner.check_candidate(case/'controller.php')
            summary = raw.get('summary') or {}
            reference[case.name] = {'status': raw.get('status'), 'reason': raw.get('reason'),
                                    'image_id': raw.get('image_id'), 'candidate_sha256': raw.get('candidate_sha256'),
                                    'passed': summary.get('passed'), 'total': summary.get('total'),
                                    'failed': [c.get('name') for c in summary.get('cases', []) if c.get('outcome') != 'passed']}
        print(case.name, pint[case.name]['status'], reference[case.name]['status'],
              reference[case.name].get('passed'), '/', reference[case.name].get('total'))
    for name, data in (('pint-evidence.json', pint), ('reference-evidence.json', reference)):
        (HERE/name).write_text(json.dumps(data, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
