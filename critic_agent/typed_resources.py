"""Harness for the extended field types (decimal, boolean, date, email, enum, nullable).

resources.py and resource_templates/ResourceContractTest.php stay byte-identical because their
hashes are pinned in docs/evidence/final-evaluator-audit-2026-11-23.json. Specs that only use
required string/integer fields are passed to resources.py unchanged, so they keep their legacy
contract fingerprint; every other spec gets its own contract, scaffold and fingerprint here.
"""
from contextlib import contextmanager
import copy
from datetime import date, timedelta
import hashlib
import json

from . import resources as legacy
from .typed_spec import field_bounds as _bounds, validate_spec, SpecError

ROOT, ROLES, _php = legacy.ROOT, legacy.ROLES, legacy._php
_LEGACY_CONTRACT, _LEGACY_RENDER = legacy.resource_contract, legacy.render_resource
TEMPLATE = ROOT/'resource_templates'/'typed'/'ResourceContractTest.php'
CASTS = {'integer': 'integer', 'decimal': 'float', 'boolean': 'boolean'}
COLUMNS = {'integer': 'integer', 'decimal': 'decimal', 'boolean': 'boolean', 'date': 'date'}
INVALID = {'string': ['bad'], 'integer': 'not-an-integer', 'decimal': 'bukan-angka',
           'boolean': 'bukan-boolean', 'date': 'bukan-tanggal', 'email': 'bukan-email'}


def is_legacy(spec):
    return all(field['type'] in ('string', 'integer') and 'required' in field['rules'] for field in spec['fields'])


def _proxy(spec):
    """Same names, legacy-only fields: lets resources.py render the shared scaffold."""
    return dict(copy.deepcopy(spec), fields=[{'name': field['name'], 'type': 'string', 'rules': ['required', 'string']}
                                             for field in spec['fields']])


def _validate(spec):
    legacy.validate_resource_spec(_proxy(spec))  # spec shape plus class/table name checks
    validate_spec(spec)
    if all('nullable' in field['rules'] for field in spec['fields']):
        raise SpecError('Minimal satu kolom harus wajib diisi (nullable false).')
    for field in spec['fields']:
        bounds, kind, name = _bounds(field), field['type'], field['name']
        unique = any(rule.startswith('unique:') for rule in field['rules'])
        if kind == 'string':
            if any(value > 256 for value in bounds.values()) or bounds.get('max', 256) < 1:
                raise SpecError(f"{name}: harness mendukung panjang string valid 1–256; batas ini tidak didukung.")
        elif unique and kind == 'enum' and len(bounds['in']) < len(ROLES):
            raise SpecError(f"{name}: unique memerlukan domain minimal lima nilai untuk fixture.")
        elif unique and 'min' in bounds and 'max' in bounds:
            if kind == 'date':
                span = (date.fromisoformat(bounds['max'])-date.fromisoformat(bounds['min'])).days+1
            else:
                span = bounds['max']-bounds['min']+1
            if span < len(ROLES):
                raise SpecError(f"{name}: unique memerlukan domain minimal lima nilai untuk fixture.")
    return spec


def _number(value):
    """Laravel JSON encodes a whole float as an integer (100.0 -> 100), so expect it that way."""
    return int(value) if isinstance(value, float) and value.is_integer() else value


def _fixture(field, index):
    """Valid, role-distinct value; unique fields get five distinct values (checked in _validate)."""
    kind, bounds = field['type'], _bounds(field)
    if kind == 'string':
        length = max(1, bounds.get('min', 1), min(12, bounds.get('max', 256)))
        return chr(97+index)+'x'*(length-1)
    if kind == 'integer':
        low = bounds.get('min', min(-10, bounds.get('max', 14)-4))
        high = bounds.get('max', max(14, low+4))
        start = max(low, min(10, high-4))
        return low+(start-low+index) % (high-low+1)
    if kind == 'decimal':
        low = bounds.get('min', min(0.0, bounds.get('max', 100.0)-100))
        high = bounds.get('max', low+100)
        return _number(min(high, max(low, round(low+(high-low)*(index+1)/(len(ROLES)+1), 2))))
    if kind == 'boolean':
        return index in (0, 2, 3)
    if kind == 'date':
        low = date.fromisoformat(bounds['min']) if 'min' in bounds else \
            date.fromisoformat(bounds.get('max', '2024-02-01'))-timedelta(days=31)
        span = (date.fromisoformat(bounds['max'])-low).days if 'max' in bounds else 365
        return (low+timedelta(days=(min(10, max(0, span-4))+index) % (span+1))).isoformat()
    if kind == 'email':
        return chr(97+index)+'@example.com'
    return bounds['in'][index % len(bounds['in'])]


def _outside(field, label, value):
    """Value just outside a min/max bound, or None when no such request value exists."""
    kind, step = field['type'], -1 if label == 'min' else 1
    if kind == 'string':
        # '' becomes null: rejected by required, accepted by nullable.
        length = value+step
        return None if length < 0 or (length == 0 and 'nullable' in field['rules']) else 'z'*length
    if kind == 'date':
        return (date.fromisoformat(value)+timedelta(days=step)).isoformat()
    return _number(value+step)


def _typed_contract(spec):
    _validate(spec)
    spec = copy.deepcopy(spec)
    fixtures = {role: {} for role in ROLES}
    for field in spec['fields']:
        for index, role in enumerate(ROLES):
            fixtures[role][field['name']] = _fixture(field, index)
    invalid, valid = [], [{'name': 'base', 'payload': fixtures['new']}]
    for field in spec['fields']:
        name, bounds, string = field['name'], _bounds(field), field['type'] == 'string'
        values = bounds.pop('in', [])
        wrong = 'bukan_pilihan'
        while wrong in values:
            wrong += 'x'
        variants = [('type', INVALID.get(field['type'], wrong))]
        for label, value in bounds.items():
            if not string or value > 0:
                boundary = 'z'*value if string else _number(value)
                valid.append({'name': name+'_'+label, 'payload': dict(fixtures['new'], **{name: boundary})})
            outside = _outside(field, label, value)
            if outside is not None:
                variants.append((label, outside))
        if 'nullable' in field['rules']:
            valid.append({'name': name+'_null', 'payload': dict(fixtures['new'], **{name: None})})
        if any(rule.startswith('unique:') for rule in field['rules']):
            variants.append(('unique', fixtures['other'][name]))
        invalid.extend({'name': name+'_'+label, 'field': name,
                        'payload': dict(fixtures['new'], **{name: value})} for label, value in variants)
    digest = hashlib.sha256(json.dumps(spec, sort_keys=True, separators=(',', ':')).encode())
    paths = sorted((ROOT/'resource_templates').glob('*.php')) + [
        TEMPLATE, ROOT/'critic_agent'/'resources.py', ROOT/'critic_agent'/'typed_resources.py',
        ROOT/'harness'/'runtime.php', ROOT/'harness'/'laravel'/'phpunit.xml']
    for path in paths:
        digest.update(path.relative_to(ROOT).as_posix().encode()+b'\0')
        digest.update(path.read_text(encoding='utf-8').replace('\r\n', '\n').encode()+b'\0')
    required = sum('required' in field['rules'] for field in spec['fields'])
    return {'spec': spec, 'fixtures': fixtures, 'internal_tests': 8+2*required,
            'readiness_tests': 2*len(invalid)+len(valid)+1,
            'readiness_invalid': invalid, 'readiness_valid': valid,
            'contract_sha256': digest.hexdigest(), 'stage': 'development'}


def _swap(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Scaffold resources.py berubah; titik penggantian perlu ditinjau.')
    return text.replace(old, new)


def _typed_render(spec):
    contract = _typed_contract(spec)
    proxy = _proxy(spec)
    files = _LEGACY_RENDER(proxy)
    table, fields = spec['resource'], spec['fields']

    def update_rules(items):
        return ', '.join(_php(field['name'])+' => ['+', '.join(
            f"Rule::unique({_php(table)}, {_php(field['name'])})->ignore($record->getKey())"
            if rule.startswith('unique:') else _php(rule) for rule in field['rules'])+']' for field in items)

    # The proxy has no unique rule, so its store and update validate() calls are the same text.
    path = f"app/Http/Controllers/{spec['controller']}.php"
    parts = files[path].split(f"$request->validate([{update_rules(proxy['fields'])}])")
    if len(parts) != 3:
        raise ValueError('Scaffold resources.py berubah; titik penggantian perlu ditinjau.')
    files[path] = (parts[0]+f"$request->validate({_php({f['name']: f['rules'] for f in fields})})"
                   + parts[1]+f"$request->validate([{update_rules(fields)}])"+parts[2])
    path = f"app/Models/{spec['model']}.php"
    files[path] = _swap(files[path], 'protected $casts = [];', 'protected $casts = '+_php(
        {field['name']: CASTS[field['type']] for field in fields if field['type'] in CASTS})+';')
    columns = []
    for field in fields:
        expression = f"$table->{COLUMNS.get(field['type'], 'text')}({_php(field['name'])}"+(
            ', 15, 2)' if field['type'] == 'decimal' else ')')
        if 'nullable' in field['rules']:
            expression += '->nullable()'
        if any(rule.startswith('unique:') for rule in field['rules']):
            expression += '->unique()'
        columns.append(expression+';')
    path = 'database/migrations/2026_11_04_000000_create_resource.php'
    files[path] = _swap(files[path], '\n            '.join(f"$table->text({_php(f['name'])});" for f in fields),
                        '\n            '.join(columns))
    files['critic/contract.json'] = json.dumps(contract, indent=2)+'\n'
    files['tests/Feature/ResourceContractTest.php'] = TEMPLATE.read_text(encoding='utf-8')
    return files


def validate_resource_spec(spec):
    return legacy.validate_resource_spec(spec) if is_legacy(spec) else _validate(spec)


def resource_contract(spec):
    return _LEGACY_CONTRACT(spec) if is_legacy(spec) else _typed_contract(spec)


def render_resource(spec):
    return _LEGACY_RENDER(spec) if is_legacy(spec) else _typed_render(spec)


@contextmanager
def _dispatching():
    # shortcut: points resources.py's own build/runner code at the dispatchers instead of copying
    # that pinned code; not thread-safe, fine for the single-threaded CLI.
    saved = legacy.resource_contract, legacy.render_resource
    legacy.resource_contract, legacy.render_resource = resource_contract, render_resource
    try:
        yield
    finally:
        legacy.resource_contract, legacy.render_resource = saved


def build_resource(spec, output_root, **kwargs):
    with _dispatching():
        return legacy.build_resource(spec, output_root, **kwargs)


class ResourceDockerRunner(legacy.ResourceDockerRunner):
    def __init__(self, spec, **kwargs):
        with _dispatching():
            super().__init__(spec, **kwargs)
