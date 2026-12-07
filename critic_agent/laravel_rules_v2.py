"""Ruleset laravel-12-v2: laravel-12-v1 with LV-E01 counted once per violation.

In laravel-12-v1 a method that loads its record with find()/first() (or aborts manually)
produced two LV-E01 findings: the generic "No findOrFail()/firstOrFail() call." at the
method header plus the specific call. T1 development evidence (December 2026) showed
this for every LV-E01 occurrence (18 methods, 36 findings), wasting feedback slots.

laravel-12-v2 keeps the specific finding and drops the generic one when the same method
already has a specific LV-E01 finding. The generic finding stays when nothing else
explains the missing findOrFail(). Every other rule is unchanged. laravel_rules.py stays
byte-identical so laravel-12-v1 runs remain verifiable by their ruleset hash.
"""
import hashlib
from pathlib import Path

from . import laravel_rules
from .laravel_rules import analyze_laravel

RULESET_ID = 'laravel-12-v2'
GENERIC_E01 = 'No findOrFail()/firstOrFail() call.'


def ruleset_sha256():
    digest = hashlib.sha256(RULESET_ID.encode()+b'\0')
    base = Path(laravel_rules.__file__)
    for path in (base, Path(__file__), base.with_name('data')/'pint_laravel_rules.json'):
        digest.update(path.name.encode()+b'\0'+path.read_bytes().replace(b'\r\n', b'\n')+b'\0')
    return digest.hexdigest()


def dedupe_e01(findings):
    specific = {f['location'].get('method') for f in findings
                if f['check'] == 'LV-E01' and f['evidence'] != GENERIC_E01}
    return [f for f in findings if not (f['check'] == 'LV-E01' and f['evidence'] == GENERIC_E01
                                        and f['location'].get('method') in specific)]


def analyze_laravel_v2(code: str, spec: dict, php='php') -> dict:
    result = analyze_laravel(code, spec, php)
    # Dropping a generic finding never empties the list: its specific sibling remains.
    return dict(result, ruleset=RULESET_ID, findings=dedupe_e01(result['findings']))
