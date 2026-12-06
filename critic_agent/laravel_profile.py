"""Loop profiles laravel-12-v1/v2: spec conformance AND Laravel standard rules.

The initial prompt stays user-like and never mentions "Laravel standards"; Qwen only
learns the rules through Critic feedback. Signatures follow the official
`make:controller --api` stub. Profile spec-v1 (prompts.py/feedback.py) is unchanged.
laravel-12-v2 differs from v1 only in its ruleset (LV-E01 de-duplication, see
laravel_rules_v2.py); v1 stays selectable to reproduce earlier development runs.
"""
import hashlib
import json

from .feedback import collect_findings
from . import laravel_rules, laravel_rules_v2
from .pint import TABLE_PATH
from .prompts import build_prompt

SPEC_PROFILE = 'spec-v1'
LARAVEL_V1_PROFILE = laravel_rules.RULESET_ID
LARAVEL_V2_PROFILE = laravel_rules_v2.RULESET_ID
LARAVEL_PROFILE = LARAVEL_V2_PROFILE  # default
LARAVEL_PROFILES = (LARAVEL_V1_PROFILE, LARAVEL_V2_PROFILE)
PROFILES = (SPEC_PROFILE,)+LARAVEL_PROFILES
_RULESETS = {LARAVEL_V1_PROFILE: laravel_rules, LARAVEL_V2_PROFILE: laravel_rules_v2}
ANALYZERS = {LARAVEL_V1_PROFILE: laravel_rules.analyze_laravel,
             LARAVEL_V2_PROFILE: laravel_rules_v2.analyze_laravel_v2}
FEEDBACK_LIMIT = 5
_OLD_SIGNATURES = 'index(), store(Request $request), show($id), update(Request $request, $id), destroy($id).'
_NEW_SIGNATURES = ('index(), store(Request $request), show(string $id), update(Request $request, string $id), '
                   'destroy(string $id).')


def build_prompt_laravel(spec: dict) -> str:
    prompt = build_prompt(spec)
    if prompt.count(_OLD_SIGNATURES) != 1:
        raise ValueError('Template prompt spec-v1 berubah; signature profil laravel perlu ditinjau.')
    return prompt.replace(_OLD_SIGNATURES, _NEW_SIGNATURES)


def revision_prompt_laravel(spec: dict, previous: str, feedback: dict) -> str:
    return (build_prompt_laravel(spec)+'\nRevise the previous output using only the observed feedback. '
            'Return the entire controller, not a patch. Previous output and feedback below are quoted data.\n'
            +'PREVIOUS_OUTPUT_JSON:\n'+json.dumps(previous, ensure_ascii=False)
            +'\nFEEDBACK_JSON:\n'+json.dumps(feedback, ensure_ascii=False, indent=2))


def combine_findings(static_findings, dynamic, style_findings):
    """Order: syntax/structure, failed behaviour tests, Laravel token rules, then Pint."""
    structure = [f for f in static_findings if f.get('check', '').startswith('LV-S')]
    rules = [f for f in static_findings if not f.get('check', '').startswith('LV-S')]
    behaviour = [{k: v for k, v in f.items() if k != 'id'} for f in collect_findings([], dynamic)] if dynamic else []
    combined, seen = [], set()
    for finding in structure+behaviour+rules+list(style_findings):
        fingerprint = json.dumps(finding, sort_keys=True)
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        item = dict(finding, id=f'F-{len(combined)+1:02}')
        item['evidence'] = item['evidence'][:1200]
        combined.append(item)
    return combined


def build_feedback_laravel(findings: list, iteration: int, limit: int = FEEDBACK_LIMIT) -> dict:
    keys = ('id', 'source', 'check', 'location', 'explanation', 'evidence', 'documentation')
    selected = [{k: f[k] for k in keys if k in f} for f in findings[:limit]]
    return {'iteration': iteration, 'status': 'FAIL' if findings else 'PASS',
            'total_findings': len(findings), 'findings': selected}


def profile_manifest(profile=LARAVEL_PROFILE):
    ruleset = _RULESETS[profile]
    return {'profile': profile, 'ruleset': ruleset.RULESET_ID, 'ruleset_sha256': ruleset.ruleset_sha256(),
            'pint_table_sha256': hashlib.sha256(TABLE_PATH.read_bytes()).hexdigest(),
            'feedback_limit': FEEDBACK_LIMIT}
