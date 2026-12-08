"""Development integration and policy for the opt-in Laravel v4 profile."""

import hashlib
from pathlib import Path

from .laravel_checks_v4 import apply_pint
from .laravel_rules_v4 import TARGET_PROFILE, analyze_laravel_v4_development
from .pint import ARGUMENTS, pint_findings
from .pint_v4 import IMAGE_ID, PINT_PRESET, PINT_VERSION
from .sandbox import SandboxError


RULESET_ID = TARGET_PROFILE
_ROOT = Path(__file__).resolve().parents[1]
_SOURCES = (
    'critic_agent/laravel_profile_v4.py', 'critic_agent/laravel_profile.py',
    'critic_agent/laravel_rules_v4.py', 'critic_agent/laravel_checks_v4.py',
    'critic_agent/laravel_policy_v4.py', 'critic_agent/laravel_rules.py',
    'critic_agent/static.py', 'critic_agent/spec.py', 'critic_agent/typed_spec.py',
    'critic_agent/pint.py', 'critic_agent/pint_v4.py', 'critic_agent/process.py',
    'critic_agent/sandbox.py', 'critic_agent/data/pint_laravel_rules.json',
    'harness/pint/Dockerfile', 'harness/pint/composer.json', 'harness/pint/composer.lock',
)


def source_hashes():
    return {name: hashlib.sha256((_ROOT/name).read_bytes().replace(b'\r\n', b'\n')).hexdigest()
            for name in sorted(_SOURCES)}


def ruleset_sha256():
    hashes = source_hashes()
    material = '\0'.join([RULESET_ID, *(f'{name}\0{digest}' for name, digest in hashes.items())])
    return hashlib.sha256(material.encode('utf-8')).hexdigest()


def analyze_laravel_v4(code, spec, php='php', *, pint_result=None, expected_pint_image_id=None):
    result = analyze_laravel_v4_development(code, spec, php=php)
    rules = result['rule_results']
    result.update(ruleset=RULESET_ID, implementation_status='INTEGRATED_DEVELOPMENT',
                  status=result['mandatory_status'],
                  structure_ok=(all(rules[rule]['status'] == 'COMPLIANT'
                                    for rule in ('LV-S01', 'LV-S02', 'LV-S03'))
                                and rules['LV-S05']['parts']['public']['status'] != 'VIOLATED'))
    attach_pint(result, code, spec['controller'], pint_result, expected_pint_image_id)
    return result


def attach_pint(result, code, controller, style, expected_image_id):
    """Record a checked or skipped Pint result without running the tokenizer again."""
    rules = result['rule_results']
    rule = rules['LV-G01']
    if rules['LV-S01']['status'] != 'COMPLIANT':
        style = {'status': 'NOT_EXECUTED', 'reason': 'php_syntax_check_did_not_pass'}
    elif style is None:
        style = {'status': 'NOT_EXECUTED', 'reason': 'pint_not_requested'}
    rule.update(status='NOT_EVALUATED', reason=style.get('reason') or 'Pint check unavailable.', findings=[])
    if style['status'] != 'NOT_EXECUTED':
        verification = style.get('verification') or {}
        identity = verification.get('expected_identity') or {}
        command = style.get('command')
        tail = [expected_image_id, *ARGUMENTS, f'/input/{controller}.php']
        if style['status'] in {'PASSED_STYLE', 'FAILED_STYLE'} and (
                not IMAGE_ID.fullmatch(expected_image_id or '') or identity.get('image_id') != expected_image_id
                or style.get('pint_version') != PINT_VERSION or style.get('pint_preset') != PINT_PRESET
                or identity.get('pint_version') != PINT_VERSION or identity.get('pint_preset') != PINT_PRESET
                or identity.get('pint_version_output') != f'Pint {PINT_VERSION}'
                or not isinstance(command, list) or command[:2] != ['docker', 'run'] or command[-len(tail):] != tail
                or verification.get('source_sha256') != style.get('candidate_sha256')
                or verification.get('preserved') is not True):
            style = dict(style, status='ERROR', reason='pint_environment_binding_mismatch')
        apply_pint(rules, code, style, expected_image_id)
    if rule['status'] == 'VIOLATED':
        rule['findings'] = [dict(finding, severity='ADVISORY') for finding in pint_findings(style, controller)]
    if rule['status'] == 'ERROR':
        style = dict(style, status='ERROR', reason=rule['reason'])
    result['findings'] = [finding for check in rules.values() for finding in check['findings']]
    result['style_status'] = style['status']
    return style


def check_pint_for_v4(result, code, candidate, controller, runner):
    """Run optional style checking on syntactically valid source and retain failures."""
    style, image_id = None, None
    if result['rule_results']['LV-S01']['status'] == 'COMPLIANT':
        try:
            image_id = runner.preflight()['image_id']
            style = runner.check(candidate, controller)
        except (OSError, SandboxError) as exc:
            style = {'status': 'ERROR', 'reason': 'pint_environment_error', 'detail': str(exc)}
    return attach_pint(result, code, controller, style, image_id)


