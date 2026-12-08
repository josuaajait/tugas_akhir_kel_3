"""Code-level confusion matrix for real laravel-12-v4 runs: labels.json versus critic.json.

Run from the repository root after collect.py:  python evaluation/laravel-usage-v4/evaluate.py
Writes results.json and prints the per-case table. Duplicates (same spec+code) count once.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def ratio(numerator, denominator):
    return {'numerator': numerator, 'denominator': denominator,
            'percent': round(100*numerator/denominator, 1) if denominator else None}


def critic_rules(findings):
    """Mandatory rule IDs Critic reported; any failed behaviour test stands for the spec:* (functional) labels."""
    rules = {f['check'] for f in findings if f.get('check') and f.get('status') == 'wajib'}  # saran never decide
    if any(f.get('source') not in ('laravel', 'static') for f in findings):
        rules.add('spec:*')
    return rules


def evaluate(ruleset):
    cases = [c for c in json.loads((HERE/'cases.json').read_text(encoding='utf-8'))['cases']
             if c['ruleset_sha256'] == ruleset]
    labels = json.loads((HERE/'labels.json').read_text(encoding='utf-8'))
    critic = json.loads((HERE/'critic.json').read_text(encoding='utf-8'))
    matrix, rows, excluded = {'TP': 0, 'FN': 0, 'FP': 0, 'TN': 0}, [], {'duplicate': 0, 'no_code': 0, 'error': 0, 'unlabeled': 0}
    for case in cases:
        if case.get('excluded'):
            excluded[case['excluded']] += 1
            continue
        if case.get('duplicate_of'):
            excluded['duplicate'] += 1
            continue
        label = labels['cases'].get(case['case_id'])
        if label is None or label['label'] not in ('problematic', 'correct'):
            excluded['unlabeled'] += 1
            continue
        prediction = critic[case['case_id']]['prediction']
        truth = label['label']
        cell = {('problematic', 'problematic'): 'TP', ('problematic', 'correct'): 'FN',
                ('correct', 'problematic'): 'FP', ('correct', 'correct'): 'TN'}[(truth, prediction)]
        matrix[cell] += 1
        found = critic_rules(critic[case['case_id']]['findings'])
        wanted = [v['rule'] for v in label['violations']]
        missed = [r for r in wanted if (('spec:*' if r.startswith('spec:') else r) not in found)]
        extra = sorted(found - {('spec:*' if r.startswith('spec:') else r) for r in wanted})
        match = ('tidak berlaku' if cell != 'TP' else 'cocok' if not missed
                 else 'alasan keliru' if len(missed) == len(wanted) else 'sebagian')
        rows.append({'case_id': case['case_id'], 'truth': truth, 'prediction': prediction, 'cell': cell,
                     'label_rules': wanted, 'critic_rules': sorted(found), 'missed': missed,
                     'critic_extra': extra, 'reason_match': match})
    result = {'profile': labels.get('profile', 'laravel-12-v4'), 'ruleset_sha256': ruleset, 'label_status': labels['review_status'],
              'raw_cases': len(cases), 'excluded': excluded, 'eligible': sum(matrix.values()), 'matrix': matrix,
              'precision': ratio(matrix['TP'], matrix['TP']+matrix['FP']),
              'recall': ratio(matrix['TP'], matrix['TP']+matrix['FN']),
              'fpr': ratio(matrix['FP'], matrix['FP']+matrix['TN']), 'cases': rows}
    assert result['eligible']+sum(excluded.values()) == len(cases)
    return result


def evaluate_all():
    """One matrix per ruleset_sha256: the v4 detector changed during the batch, so hashes are never pooled."""
    cases = json.loads((HERE/'cases.json').read_text(encoding='utf-8'))['cases']
    results = [evaluate(r) for r in sorted({c['ruleset_sha256'] for c in cases})]
    (HERE/'results.json').write_text(json.dumps(results, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    return results


if __name__ == '__main__':
    for r in evaluate_all():
        print('== ruleset', r['ruleset_sha256'][:12])
        for row in r['cases']:
            print(f"{row['case_id']:32} {row['cell']} {row['reason_match']:13} missed={row['missed']} extra={row['critic_extra']}")
        print({k: r[k] for k in ('raw_cases', 'excluded', 'eligible', 'matrix', 'precision', 'recall', 'fpr')})
