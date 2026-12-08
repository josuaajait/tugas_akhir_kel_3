"""Ruleset laravel-12-v4: the frozen human rubric rubrik-laravel-12-v4 turned into a detector.

Every finding carries status wajib (decides LOLOS) or saran (reported only), K-5. Only the
findings that make the class unreadable for the other rules (S01, S02, S03, S05 public part)
stop the analysis; S04/S06/S07 no longer hide wajib V/I/E/R violations. Missing actions are
counted only at LV-S04 (K-3). A Validator that is never run is LV-V01 inti (K-4); manual
checks count as LV-V01 only when no validation runs (T3.2). One defect, one rule (K-1)
across groups S > V/I > E > R > G on the same line. LV-V03 follows the Laravel 12 docs
(decision P-1, rubric v4.1): ignore() takes a model loaded in the method or its key, never
user input. laravel_rules.py, _v2.py and _v3.py stay byte-identical.
See docs/rancangan-detektor-laravel-12-v4.md.
"""
import hashlib
import json
from pathlib import Path

from . import laravel_rules, laravel_rules_v2, laravel_rules_v3
from .laravel_rules import (ACTIONS, DOCS, IGNORED, RULE, VALIDATOR, RULES as RULES_V1, _args, _calls, _match,
                            _resolve_rules, _rules, _statements, _structure, _text, _tokenize, _validation_calls)
from .laravel_rules_v2 import dedupe_e01
from .laravel_rules_v3 import _response_returns

RULESET_ID = 'laravel-12-v4'
RULES = dict(RULES_V1, **{
    'LV-V01': ('Validate input in store and update with Laravel validation that actually runs before saving, '
               'e.g. $request->validate([...]) or Validator::make(...)->validate().',
               'validation#quick-writing-the-validation-logic'),
    'LV-V03': ('In update, a unique rule must be Rule::unique(table, column)->ignore($model) or ->ignore($model->id), '
               'where $model is the record loaded in this method, and the file must import it with '
               '`use Illuminate\\Validation\\Rule;`. Never pass request input or the raw $id route value to ignore().',
               'validation#rule-unique'),
})
WAJIB = {'LV-S01', 'LV-S02', 'LV-S03', 'LV-V01', 'LV-V02', 'LV-V03', 'LV-V05', 'LV-R02', 'LV-R03'}
GROUP = {'S': 0, 'V': 1, 'I': 1, 'E': 2, 'R': 3, 'G': 4}
LOADERS = {'find', 'findOrFail', 'first', 'firstOrFail', 'firstWhere', 'sole'}
RUNS = {'validate', 'validated', 'fails', 'passes', 'errors', 'safe'}
MISSING_RULE_IMPORT = 'Rule is not imported; add `use Illuminate\\Validation\\Rule;` after the namespace. '
NO_CALL = 'No $request->validate(...) or Validator::make(...) call.'
SAVED_FIRST = 'Data is saved before validation runs.'
NOT_RUN = 'Validator::make(...) is created but never run.'
BODY_RULES = [r for r in RULES if not r.startswith('LV-S')]


def ruleset_sha256():
    digest = hashlib.sha256(RULESET_ID.encode()+b'\0')
    base = Path(laravel_rules.__file__)
    for path in (base, Path(laravel_rules_v2.__file__), Path(laravel_rules_v3.__file__), Path(__file__),
                 base.with_name('data')/'pint_laravel_rules.json'):
        digest.update(path.name.encode()+b'\0'+path.read_bytes().replace(b'\r\n', b'\n')+b'\0')
    return digest.hexdigest()


def _validation_runs(body, names):
    """True when $request->validate() or a Validator::make(...) that is run appears in the body."""
    validators = set()
    for statement in _statements(body):
        for i, kind, name in _calls(statement):
            if kind == 'method' and name in ('validate', 'validateWithBag') and i >= 2 and statement[i-2][1] == '$request':
                return True
            if kind == 'static' and name == 'make' and names.resolve(statement[i-2][1]) in (VALIDATOR, 'Validator'):
                after = _match(statement, i+1)
                if after+2 < len(statement) and statement[after+1][0] == 'T_OBJECT_OPERATOR' and statement[after+2][1] in RUNS:
                    return True
                if len(statement) > 2 and statement[0][0] == 'T_VARIABLE' and statement[1][1] == '=':
                    validators.add(statement[0][1])
    return any(t[1] in validators and i+2 < len(body) and body[i+1][0] == 'T_OBJECT_OPERATOR' and body[i+2][1] in RUNS
               for i, t in enumerate(body))


def _loaded_in(body, variable):
    for statement in _statements(body):
        if len(statement) > 2 and statement[0][1] == variable and statement[1][1] == '=':
            if any(name in LOADERS for _, _, name in _calls(statement)):
                return True
    return False


def _v03(body, names, spec):
    """(token, evidence) for each unique field of update whose rule does not ignore a loaded model or its key."""
    unique = {f['name'] for f in spec['fields'] if any(r.startswith('unique:') for r in f['rules'])}
    for index, _, rules in _validation_calls(body, names):
        entries = _resolve_rules(body, rules, index) or {}
        for field in sorted(unique & set(entries)):
            value, ok, unimported = entries[field], False, False
            for i, kind, name in _calls(value):
                if kind == 'static' and name == 'unique' and value[i-2][1] == 'Rule' and names.resolve('Rule') != RULE:
                    unimported = True  # Qwen's usual revision: right call, missing import, HTTP 500 (pilot v4)
                if kind == 'static' and name == 'unique' and names.resolve(value[i-2][1]) == RULE:
                    after = _match(value, i+1)
                    if (after+3 < len(value) and value[after+1][0] == 'T_OBJECT_OPERATOR'
                            and value[after+2][1] == 'ignore' and value[after+3][1] == '('):
                        args = _args(value, after+3)
                        first = args[0] if args else []
                        ok = (bool(first) and first[0][0] == 'T_VARIABLE' and first[0][1] not in ('$request', '$id')
                              and not any(n == 'request' for _, _, n in _calls(first))
                              and '$request' not in {t[1] for t in first} and _loaded_in(body, first[0][1]))
            if not ok:
                prefix = MISSING_RULE_IMPORT if unimported else ''
                yield (value[0] if value else body[index]), prefix+f"'{field}' => "+_text(value)


def _rule_status(findings, parsed_ok, context, structure_ok, spec):
    violated = {f['check'] for f in findings}
    status = {rule: ('VIOLATED' if rule in violated else 'COMPLIANT') for rule in RULES}
    if not parsed_ok:
        return {rule: ('VIOLATED' if rule == 'LV-S01' else 'NOT_EVALUATED') for rule in RULES}
    if not context['methods'] and not context['class_tokens']:
        status.update({f'LV-S0{n}': 'NOT_EVALUATED' for n in range(4, 8)})
    if not structure_ok:
        status.update({rule: 'NOT_EVALUATED' for rule in BODY_RULES})
        return status
    present = set(context['present'])
    for rules, needed in ((('LV-V01', 'LV-V02', 'LV-V05', 'LV-I01', 'LV-I02', 'LV-G05'), {'store', 'update'}),
                          (('LV-V03',), {'update'}), (('LV-E01',), {'show', 'update', 'destroy'}),
                          (('LV-E03',), {'update', 'destroy'}), (('LV-R01',), set(ACTIONS))):
        if not present & needed:
            status.update({rule: 'NOT_EVALUATED' for rule in rules})
    if not any(r.startswith('unique:') for f in spec['fields'] for r in f['rules']) and status['LV-V03'] == 'COMPLIANT':
        status['LV-V03'] = 'NOT_APPLICABLE'
    if all('required' in f['rules'] for f in spec['fields']) and status['LV-V05'] == 'COMPLIANT':
        status['LV-V05'] = 'NOT_APPLICABLE'
    return status


def analyze_laravel_v4(code: str, spec: dict, php='php') -> dict:
    laravel_rules.validate_spec(spec)  # module attribute: laravel_profile points it at the typed validator
    parsed = _tokenize(code, php)
    raw = []  # (rule, location, token, evidence, part)
    context = {'methods': {}, 'class_tokens': [], 'present': ()}
    if 'error' in parsed:
        raw.append(('LV-S01', {'class': spec['controller'], 'line': parsed['line']}, None, parsed['error'], None))
        structure_ok = False
    else:
        tokens = [t for t in parsed['tokens'] if t[0] not in IGNORED]
        structural, context = _structure(tokens, spec)
        blocking = False
        for rule, location, token in structural:
            part = None
            if rule == 'LV-S05':
                hidden = {'private', 'protected', 'abstract'} & context['methods'][location['method']]['modifiers']
                part = 'public' if hidden else 'non-static'
            blocking |= rule in ('LV-S02', 'LV-S03') or part == 'public'
            raw.append((rule, dict(location, line=token[2]) if token is not None else location, token, None, part))
        structure_ok = not blocking
        if structure_ok:
            methods, names = context['methods'], context['names']
            context['present'] = tuple(m for m in ACTIONS if m in methods)
            missing = set(ACTIONS) - set(context['present'])
            for method in missing:
                methods[method] = {'token': None, 'params': [], 'modifiers': set(), 'body': []}
            for rule, location, token, evidence in _rules(context, spec):
                if location.get('method') in missing or rule == 'LV-V03':
                    continue
                if rule == 'LV-V01' and evidence not in (NO_CALL, SAVED_FIRST) and \
                        _validation_runs(methods[location['method']]['body'], names):
                    continue  # a manual check next to a validation that runs is LV-I02, not LV-V01 (T3.2)
                raw.append((rule, location, token, evidence, 'inti' if rule == 'LV-V01' else None))
            for method in ('store', 'update'):
                body = methods[method]['body']
                if method in missing or _validation_runs(body, names) or not _validation_calls(body, names):
                    continue
                if not any(r[0] == 'LV-V01' and r[1].get('method') == method for r in raw):
                    raw.append(('LV-V01', {'method': method}, methods[method]['token'], NOT_RUN, 'inti'))
            if 'update' not in missing:
                for token, evidence in _v03(methods['update']['body'], names, spec):
                    raw.append(('LV-V03', {'method': 'update', 'line': token[2]}, token, evidence, None))
            for method in context['present']:
                for token, evidence in _response_returns(methods[method]['body']):
                    raw.append(('LV-R01', {'method': method, 'line': token[2]}, token, evidence, None))
            for method in missing:
                del methods[method]
    # K-1: one defect, one rule. On one code line only the earliest group (S > V/I > E > R > G) is kept.
    # Structure findings and findings anchored at a method header ("no X in this method") are not line defects.
    heads = [m['token'] for m in context['methods'].values()]

    def spot(item):
        token = item[2]
        if item[0].startswith('LV-S') or token is None or any(token is head for head in heads):
            return None
        return item[1].get('method'), token[2]

    best = {}
    for item in raw:
        if spot(item):
            best[spot(item)] = min(best.get(spot(item), 9), GROUP[item[0][3]])
    raw = [item for item in raw if not spot(item) or GROUP[item[0][3]] == best[spot(item)]]
    findings, seen = [], set()
    for rule, location, token, evidence, part in raw:
        key = (rule, json.dumps(location, sort_keys=True))
        if key in seen:
            continue
        seen.add(key)
        explanation, anchor = RULES[rule]
        item = {'source': 'laravel', 'check': rule, 'location': location, 'explanation': explanation,
                'evidence': (evidence if evidence is not None else
                             (token[1] if token else 'Elemen tidak ditemukan pada token PHP.'))[:1200],
                'status': 'wajib' if rule in WAJIB or part == 'public' else 'saran'}
        if part:
            item['part'] = part
        if anchor:
            item['documentation'] = DOCS+anchor
        findings.append(item)
    findings = dedupe_e01(findings)
    status = 'STATIC_FAIL' if not structure_ok else ('RULES_FAIL' if findings else 'RULES_PASSED')
    return {'ruleset': RULESET_ID, 'status': status, 'structure_ok': structure_ok, 'dynamic_tests': 'not_run',
            'findings': findings, 'mandatory_findings': sum(f['status'] == 'wajib' for f in findings),
            'rule_status': _rule_status(findings, 'error' not in parsed, context, structure_ok, spec)}
