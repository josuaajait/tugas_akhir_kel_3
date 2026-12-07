"""Ruleset laravel-12-v3: laravel-12-v2 plus the full LV-R01 return check.

LV-R01 says every action returns response()->json(data, status) or response()->noContent().
laravel-12-v1/v2 only checked that a return statement starts with `response(`, so
`return response($data, 200);` or `return response()->download(...)` passed although the
written rule forbids them (finding V-01 of the 6 December 2026 audit).

laravel-12-v3 adds an LV-R01 finding for every action return that starts with response(
but is not response()->json(...) or response()->noContent(...). Returns that do not start
with response( are already reported by v1 and are not reported twice. Every other rule
is unchanged. laravel_rules.py and laravel_rules_v2.py stay byte-identical.
"""
import hashlib
import json
from pathlib import Path

from . import laravel_rules, laravel_rules_v2
from .laravel_rules import ACTIONS, DOCS, IGNORED, RULES, _structure, _text, _tokenize
from .laravel_rules_v2 import analyze_laravel_v2

RULESET_ID = 'laravel-12-v3'
ALLOWED_RESPONSE_METHODS = ('json', 'noContent')


def ruleset_sha256():
    digest = hashlib.sha256(RULESET_ID.encode()+b'\0')
    base = Path(laravel_rules.__file__)
    for path in (base, Path(laravel_rules_v2.__file__), Path(__file__),
                 base.with_name('data')/'pint_laravel_rules.json'):
        digest.update(path.name.encode()+b'\0'+path.read_bytes().replace(b'\r\n', b'\n')+b'\0')
    return digest.hexdigest()


def _response_returns(body):
    """Yield (token, evidence) for `return response(...)` that is not json()/noContent()."""
    for i, token in enumerate(body):
        if token[0] != 'T_RETURN' or not (i+2 < len(body) and body[i+1][1] in ('response', '\\response')
                                          and body[i+2][1] == '('):
            continue
        ok = (i+6 < len(body) and body[i+3][1] == ')' and body[i+4][0] == 'T_OBJECT_OPERATOR'
              and body[i+5][1] in ALLOWED_RESPONSE_METHODS and body[i+6][1] == '(')
        if not ok:
            yield token, _text(body[i:i+8])


def analyze_laravel_v3(code: str, spec: dict, php='php') -> dict:
    result = analyze_laravel_v2(code, spec, php)
    findings = list(result['findings'])
    if result['structure_ok']:
        tokens = [t for t in _tokenize(code, php)['tokens'] if t[0] not in IGNORED]
        _, context = _structure(tokens, spec)
        explanation, anchor = RULES['LV-R01']
        seen = {(f['check'], json.dumps(f['location'], sort_keys=True)) for f in findings}
        for method in ACTIONS:
            for token, evidence in _response_returns(context['methods'][method]['body']):
                location = {'method': method, 'line': token[2]}
                key = ('LV-R01', json.dumps(location, sort_keys=True))
                if key in seen:
                    continue
                seen.add(key)
                findings.append({'source': 'laravel', 'check': 'LV-R01', 'location': location,
                                 'explanation': explanation, 'evidence': evidence[:1200],
                                 'documentation': DOCS+anchor})
    status = result['status'] if not result['structure_ok'] else ('RULES_FAIL' if findings else 'RULES_PASSED')
    return dict(result, ruleset=RULESET_ID, status=status, findings=findings)
