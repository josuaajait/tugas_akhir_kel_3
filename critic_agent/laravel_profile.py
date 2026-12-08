"""Loop profiles laravel-12-v1/v2/v3/v4: spec conformance AND Laravel standard rules.

The initial prompt stays user-like and never mentions "Laravel standards"; Qwen only
learns the rules through Critic feedback. Signatures follow the official
`make:controller --api` stub. Profile spec-v1 (prompts.py/feedback.py) is unchanged.
laravel-12-v2 and v3 differ from v1 only in their ruleset (v2: LV-E01 de-duplication,
v3: full LV-R01 return check); older rulesets stay selectable to reproduce earlier runs.
laravel-12-v4 follows the frozen human rubric: findings carry status wajib/saran and only wajib
findings (plus the internal tests) decide LOLOS; saran findings and Pint are still fed back.
"""
import hashlib
import json

from .feedback import collect_findings
from . import laravel_rules, laravel_rules_v2, laravel_rules_v3, laravel_rules_v4
from .pint import TABLE_PATH
from .prompts import build_prompt
from .typed_spec import validate_spec

# laravel_rules*.py are pinned by ruleset_sha256, so the extended field types are let in here
# instead: typed_spec.validate_spec returns/raises exactly like spec.validate_spec for every
# spec without extended types, so earlier rulesets behave byte-for-byte as before.
laravel_rules.validate_spec = validate_spec

SPEC_PROFILE = 'spec-v1'
LARAVEL_V1_PROFILE = laravel_rules.RULESET_ID
LARAVEL_V2_PROFILE = laravel_rules_v2.RULESET_ID
LARAVEL_V3_PROFILE = laravel_rules_v3.RULESET_ID
LARAVEL_V4_PROFILE = laravel_rules_v4.RULESET_ID
LARAVEL_PROFILE = LARAVEL_V3_PROFILE  # default; v4 after its development pilot (decision P-4)
LARAVEL_PROFILES = (LARAVEL_V1_PROFILE, LARAVEL_V2_PROFILE, LARAVEL_V3_PROFILE, LARAVEL_V4_PROFILE)
PROFILES = (SPEC_PROFILE,)+LARAVEL_PROFILES
_RULESETS = {LARAVEL_V1_PROFILE: laravel_rules, LARAVEL_V2_PROFILE: laravel_rules_v2,
             LARAVEL_V3_PROFILE: laravel_rules_v3, LARAVEL_V4_PROFILE: laravel_rules_v4}


def _static_view(spec):
    """Spec as the pinned rulesets see it: a "sometimes" field (NOT NULL + default) counts as required,
    so LV-V05 ("optional fields must be nullable") does not demand nullable for a NOT NULL column."""
    if not any('sometimes' in field.get('rules', ()) for field in spec.get('fields', ())):
        return spec
    fields = [dict({k: v for k, v in field.items() if k != 'default'},
                   rules=['required' if rule == 'sometimes' else rule for rule in field['rules']])
              if 'sometimes' in field['rules'] else field for field in spec['fields']]
    return dict(spec, fields=fields)


def _viewing(analyze):
    return lambda code, spec, php='php': analyze(code, _static_view(spec), php)


def _mandatory_status(analyze):
    """Rubric v4.1: a wajib check that could not be finished is not a pass (from origin/johannes-laravel-v4).
    Kept outside laravel_rules_v4.py so its findings and ruleset_sha256 stay unchanged."""
    def run(code, spec, php='php'):
        result = analyze(code, spec, php)
        open_checks = any(result['rule_status'][rule] == 'NOT_EVALUATED' for rule in laravel_rules_v4.WAJIB | {'LV-S05'})
        result['mandatory_status'] = ('MANDATORY_RULES_FAILED' if result['mandatory_findings'] else
                                      'MANDATORY_CHECKS_INCOMPLETE' if open_checks else 'MANDATORY_RULES_PASSED')
        return result
    return run


ANALYZERS = {LARAVEL_V1_PROFILE: _viewing(laravel_rules.analyze_laravel),
             LARAVEL_V2_PROFILE: _viewing(laravel_rules_v2.analyze_laravel_v2),
             LARAVEL_V3_PROFILE: _viewing(laravel_rules_v3.analyze_laravel_v3),
             LARAVEL_V4_PROFILE: _mandatory_status(_viewing(laravel_rules_v4.analyze_laravel_v4))}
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
    """Order: syntax/structure, failed behaviour tests, Laravel token rules, then Pint.

    v4 findings marked status=saran go after every other rule (structure included); findings without
    a status (v1-v3) keep their old order."""
    saran = [f for f in static_findings if f.get('status') == 'saran']
    structure = [f for f in static_findings if f.get('check', '').startswith('LV-S') and f not in saran]
    rules = [f for f in static_findings if not f.get('check', '').startswith('LV-S') and f not in saran]+saran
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


def _root_cause(finding):
    """Grouping key: same rule and explanation, or for behaviour tests the same server exception."""
    if finding.get('source') == 'dynamic':
        _, marker, after = finding['evidence'].partition('The following exception occurred during the last request:')
        cause = next((line for line in after.splitlines() if line.strip()), '') if marker else ''
        return ('dynamic', cause or finding['evidence'])
    return (finding.get('source'), finding.get('check'), finding.get('explanation'))


def group_findings(findings):
    """One item per root cause, in first-seen order; repeats are kept as occurrences and locations."""
    groups = {}
    for finding in findings:
        groups.setdefault(_root_cause(finding), []).append(finding)
    grouped = []
    for items in groups.values():
        item = dict(items[0], id=f'F-{len(grouped)+1:02}')
        if len(items) > 1:
            item.update(occurrences=len(items), locations=[i['location'] for i in items])
        grouped.append(item)
    return grouped


def build_feedback_laravel(findings: list, iteration: int, limit: int = FEEDBACK_LIMIT, group: bool = False) -> dict:
    """group=True (profile v4): one feedback slot per root cause instead of per occurrence."""
    keys = ('id', 'source', 'check', 'status', 'part', 'location', 'occurrences', 'locations', 'explanation',
            'evidence', 'documentation')
    selected = [{k: f[k] for k in keys if k in f} for f in (group_findings(findings) if group else findings)[:limit]]
    return {'iteration': iteration, 'status': 'FAIL' if findings else 'PASS',
            'total_findings': len(findings), 'findings': selected}


def profile_manifest(profile=LARAVEL_PROFILE):
    ruleset = _RULESETS[profile]
    manifest = {'profile': profile, 'ruleset': ruleset.RULESET_ID, 'ruleset_sha256': ruleset.ruleset_sha256(),
                'pint_table_sha256': hashlib.sha256(TABLE_PATH.read_bytes()).hexdigest(),
                'feedback_limit': FEEDBACK_LIMIT}
    if profile == LARAVEL_V4_PROFILE:
        manifest['feedback_grouping'] = 'root_cause'
    return manifest
