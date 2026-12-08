"""Collect real laravel-12-v4 Critic runs into a code-level confusion-matrix package.

Run from the repository root:  python evaluation/laravel-usage-v4/collect.py
Writes cases/<id>/{controller.php,spec.json} and cases.json (identity only), and keeps the
Critic's archived decision per attempt in critic.json, so labels can be written without
seeing Critic findings. Re-running only re-copies; it never touches the source runs.
"""
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PROFILE = 'laravel-12-v4'  # the v4 detector changed during the batch: ruleset_sha256 is kept per case, never pooled
RUNS = []  # no interactive v4 sessions are included
# Planned batches (RUN-PLAN-*.md): every loop in these folders, named <spec_id>_s<seed>_a<attempt>.
BATCHES = ['runs/pilot-v4-2026-12-08', 'runs/usage-v4-northwind-2026-12-08']


def runs():
    for relative in RUNS:
        yield relative, None
    for batch in BATCHES:
        for run in sorted((ROOT/batch).glob('*_loop_*')):
            yield run.relative_to(ROOT).as_posix(), 'batch'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def collect():
    cases, critic, seen = [], {}, {}
    for relative, origin in runs():
        run = ROOT/relative
        manifest = json.loads((run/'run_manifest.json').read_text(encoding='utf-8'))
        ruleset = manifest.get('ruleset_sha256')
        if manifest.get('profile') != PROFILE or not ruleset:
            raise ValueError(f'{relative}: bukan run {PROFILE}.')
        spec_bytes = (run/'spec.json').read_bytes()
        if sha(spec_bytes) != manifest['spec_sha256']:
            raise ValueError(f'{relative}: spec.json berubah sejak run.')
        spec = json.loads(spec_bytes)
        tag = spec['resource'] if origin is None else f"{spec['spec_id']}_s{manifest['options']['seed']}"
        if relative.split('/')[1].endswith('-rerun'):
            tag += '_rerun'
        for attempt in json.loads((run/'history.json').read_text(encoding='utf-8'))['attempts']:
            case_id = f"{tag}_a{attempt['iteration']}"
            if case_id in critic or any(c['case_id'] == case_id for c in cases):
                raise ValueError(f'{case_id}: ID ganda; beri nama berbeda untuk run pengulangan.')
            code_hash = attempt.get('code_sha256')
            if code_hash is None:  # no extractable controller: model-output failure, not a code sample
                cases.append({'case_id': case_id, 'ruleset_sha256': ruleset, 'excluded': 'no_code'})
                continue
            code = (run/'attempts'/str(attempt['iteration'])/'controller.php').read_bytes()
            if sha(code) != code_hash:
                raise ValueError(f'{case_id}: controller.php berubah sejak run.')
            key = (ruleset, sha(spec_bytes), code_hash)
            if attempt.get('dynamic_status') == 'ERROR':  # environment failure: reported outside the matrix
                cases.append({'case_id': case_id, 'resource': spec['resource'], 'source_run': relative,
                              'attempt': attempt['iteration'], 'ruleset_sha256': ruleset, 'code_sha256': code_hash,
                              'excluded': 'error'})
                continue
            row = {'case_id': case_id, 'resource': spec['resource'], 'source_run': relative, 'attempt': attempt['iteration'],
                   'ruleset_sha256': ruleset, 'code_sha256': code_hash, 'spec_sha256': key[1]}
            if key in seen:
                row['duplicate_of'] = seen[key]
            else:
                seen[key] = case_id
                (HERE/'cases'/case_id).mkdir(parents=True, exist_ok=True)
                (HERE/'cases'/case_id/'controller.php').write_bytes(code)
                (HERE/'cases'/case_id/'spec.json').write_bytes(spec_bytes)
            cases.append(row)
            findings = attempt.get('findings', [])
            critic[case_id] = {
                # v4: only wajib findings and failed behaviour tests decide; saran/Pint are kept as evidence
                'prediction': 'problematic' if any(f.get('status') == 'wajib' for f in findings)
                or attempt.get('dynamic_status') == 'FAILED_INTERNAL' else 'correct',
                'dynamic_status': attempt.get('dynamic_status'), 'reused_from': attempt.get('reused_from'),
                'findings': [{k: f.get(k) for k in ('source', 'check', 'status', 'location', 'explanation')} for f in findings]}
    (HERE/'cases.json').write_text(json.dumps({'profile': PROFILE, 'cases': cases},
                                              indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    (HERE/'critic.json').write_text(json.dumps(critic, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    return cases


if __name__ == '__main__':
    for row in collect():
        print(row['case_id'], row.get('duplicate_of') or row.get('excluded') or 'unique')
