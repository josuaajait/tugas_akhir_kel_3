"""Harness for the extended spec features (see typed_spec.py).

resources.py and resource_templates/*.php stay byte-identical because their hashes are pinned
in docs/evidence/final-evaluator-audit-2026-11-23.json. Specs without extended features are
passed to resources.py unchanged, so they keep their legacy contract fingerprint; every other
spec gets its own contract, scaffold, tests (resource_templates/typed/) and fingerprint here.
"""
from contextlib import contextmanager
import copy
from datetime import date, timedelta
import hashlib
import json
import re

from . import resources as legacy
from .typed_spec import (FORMATS, MAX_LENGTH, SCALE, TEXTUAL, extended, field_bounds as _bounds, field_format, field_scale,
                         validate_spec, SpecError)

ROOT, ROLES, _php = legacy.ROOT, legacy.ROLES, legacy._php
_LEGACY_CONTRACT, _LEGACY_RENDER = legacy.resource_contract, legacy.render_resource
TEMPLATES = ROOT/'resource_templates'/'typed'
TEMPLATE_FILES = {'ResourceFixtures.php': 'tests/Support/ResourceFixtures.php',
                  'ResourceContractTest.php': 'tests/Feature/ResourceContractTest.php',
                  'ResourceReadinessTest.php': 'tests/Feature/ResourceReadinessTest.php'}
CASTS = {'integer': 'integer', 'decimal': 'float', 'boolean': 'boolean'}
COLUMNS = {'integer': 'integer', 'decimal': 'decimal', 'boolean': 'boolean', 'date': 'date'}
INVALID = {'string': ['bad'], 'text': ['bad'], 'password': ['bad'], 'integer': 'not-an-integer',
           'decimal': 'bukan-angka', 'boolean': 'bukan-boolean', 'date': 'bukan-tanggal', 'email': 'bukan-email'}
# Per format: (first character of fixture 0, fixture filler, boundary filler, character that breaks it).
SHAPES = {'digits': ('1', '0', '9', 'a'), 'uppercase': ('A', 'X', 'Z', 'a'), 'lowercase': ('a', 'x', 'z', 'A'),
          'alpha': ('a', 'x', 'z', '1'), 'alpha_num': ('a', 'x', 'z', '!'), 'alpha_dash': ('a', 'x', 'z', '!'),
          None: ('a', 'x', 'z', None)}


def is_legacy(spec):
    return not extended(spec)


def _proxy(spec):
    """Same names, legacy-only fields: lets resources.py render the shared scaffold."""
    proxy = {key: copy.deepcopy(value) for key, value in spec.items() if key != 'primary_key'}
    proxy['fields'] = [{'name': field['name'], 'type': 'string', 'rules': ['required', 'string']} for field in spec['fields']]
    return proxy


def _validate(spec):
    legacy.validate_resource_spec(_proxy(spec))  # spec shape plus class/table name checks
    validate_spec(spec)
    if not any('required' in field['rules'] for field in spec['fields']):
        raise SpecError('Minimal satu kolom harus wajib diisi (required).')
    for field in spec['fields']:
        bounds, kind, name = _bounds(field), field['type'], field['name']
        unique = any(rule.startswith('unique:') for rule in field['rules'])
        if kind in TEXTUAL:
            if any(value > MAX_LENGTH[kind] for value in bounds.values()) or bounds.get('max', 1) < 1:
                raise SpecError(f"{name}: harness mendukung panjang {kind} valid 1–{MAX_LENGTH[kind]}; batas ini tidak didukung.")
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
    if kind in TEXTUAL:
        if field_format(field) == 'url':
            return f'https://{chr(97+index)}.example.com'
        first, filler = SHAPES[field_format(field)][:2]
        length = max(1, bounds.get('min', 1), min(12, bounds.get('max', 256)))
        return chr(ord(first)+index)+filler*(length-1)
    if kind == 'integer':
        low = bounds.get('min', min(-10, bounds.get('max', 14)-4))
        high = bounds.get('max', max(14, low+4))
        start = max(low, min(10, high-4))
        return low+(start-low+index) % (high-low+1)
    if kind == 'decimal':
        low = bounds.get('min', min(0.0, bounds.get('max', 100.0)-100))
        high = bounds.get('max', low+100)
        return _number(min(high, max(low, round(low+(high-low)*(index+1)/(len(ROLES)+1), field_scale(field)))))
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
    if kind in TEXTUAL:
        # '' becomes null: rejected by required, accepted by nullable.
        length = value+step
        filler = SHAPES[field_format(field)][2]
        return None if length < 0 or (length == 0 and 'nullable' in field['rules']) else filler*length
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
        name, bounds, textual = field['name'], _bounds(field), field['type'] in TEXTUAL
        values = bounds.pop('in', [])
        wrong = 'bukan_pilihan'
        while wrong in values:
            wrong += 'x'
        variants = [('type', INVALID.get(field['type'], wrong))]
        preset = field_format(field)
        if any(re.fullmatch(SCALE, rule) for rule in field['rules']):
            step = 10**-(field_scale(field)+1)  # one decimal place more than allowed
            base = fixtures['new'][name]
            variants.append(('scale', round(base+step if base+step <= bounds.get('max', base+1) else base-step, 6)))
        if preset == 'url':
            variants.append(('format', 'bukan-url'))
        elif preset:
            variants.append(('format', SHAPES[preset][3]+fixtures['new'][name][1:]))
        for label, value in bounds.items():
            if not textual or value > 0:
                boundary = SHAPES[preset][2]*value if textual else _number(value)
                valid.append({'name': name+'_'+label, 'payload': dict(fixtures['new'], **{name: boundary})})
            outside = _outside(field, label, value)
            if outside is not None:
                variants.append((label, outside))
        if 'nullable' in field['rules']:
            valid.append({'name': name+'_null', 'payload': dict(fixtures['new'], **{name: None})})
        if 'sometimes' in field['rules']:
            variants.append(('null', None))  # may be omitted, never null
        if any(rule.startswith('unique:') for rule in field['rules']):
            variants.append(('unique', fixtures['other'][name]))
        invalid.extend({'name': name+'_'+label, 'field': name,
                        'payload': dict(fixtures['new'], **{name: value})} for label, value in variants)
    digest = hashlib.sha256(json.dumps(spec, sort_keys=True, separators=(',', ':')).encode())
    paths = sorted(TEMPLATES.glob('*.php')) + [ROOT/'critic_agent'/name for name in
                                               ('resources.py', 'typed_resources.py', 'typed_spec.py')] + [
        ROOT/'harness'/'runtime.php', ROOT/'harness'/'laravel'/'phpunit.xml']
    for path in paths:
        digest.update(path.relative_to(ROOT).as_posix().encode()+b'\0')
        digest.update(path.read_text(encoding='utf-8').replace('\r\n', '\n').encode()+b'\0')
    required = sum('required' in field['rules'] for field in spec['fields'])
    return {'spec': spec, 'fixtures': fixtures, 'internal_tests': 9+2*required,
            'readiness_tests': 2*len(invalid)+len(valid)+1,
            'readiness_invalid': invalid, 'readiness_valid': valid,
            'key': spec.get('primary_key', 'id'),
            'hidden': [field['name'] for field in spec['fields'] if field['type'] == 'password'],
            'defaults': {field['name']: _number(field['default']) for field in spec['fields'] if 'default' in field},
            'contract_sha256': digest.hexdigest(), 'stage': 'development'}


def _swap(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Scaffold resources.py berubah; titik penggantian perlu ditinjau.')
    return text.replace(old, new)


def _literal(value):
    """PHP literal; resources._php would print Python's True/None."""
    if isinstance(value, bool) or value is None:
        return {True: 'true', False: 'false', None: 'null'}[value]
    return _php(value) if isinstance(value, (str, list, dict)) else repr(value)


def _column(spec, field):
    name, kind = field['name'], field['type']
    if name == spec.get('primary_key'):
        size = _bounds(field).get('max', 255)
        return f"$table->string({_php(name)}, {size})->primary();" if kind == 'string' \
            else f"$table->integer({_php(name)})->primary();"
    expression = f"$table->{COLUMNS.get(kind, 'text')}({_php(name)}"+(f', 15, {field_scale(field)})' if kind == 'decimal' else ')')
    if 'nullable' in field['rules']:
        expression += '->nullable()'
    if 'default' in field:
        expression += f"->default({_literal(field['default'])})"
    if any(rule.startswith('unique:') for rule in field['rules']):
        expression += '->unique()'
    return expression+';'


def _typed_render(spec):
    contract = _typed_contract(spec)
    proxy = _proxy(spec)
    files = _LEGACY_RENDER(proxy)
    table, fields, key = spec['resource'], spec['fields'], contract['key']

    def update_rules(items, ignore):
        return ', '.join(_php(field['name'])+' => ['+', '.join(
            f"Rule::unique({_php(table)}, {_php(field['name'])})->ignore({ignore})"
            if rule.startswith('unique:') else _php(rule) for rule in field['rules'])+']' for field in items)

    hashing = (f"; foreach ({_php(contract['hidden'])} as $field) "
               "$body[$field] = \\Illuminate\\Support\\Facades\\Hash::make($body[$field])") if contract['hidden'] else ''
    # The proxy has no unique rule, so its store and update validate() calls are the same text.
    path = f"app/Http/Controllers/{spec['controller']}.php"
    parts = files[path].split(f"$request->validate([{update_rules(proxy['fields'], None)}])")
    if len(parts) != 3:
        raise ValueError('Scaffold resources.py berubah; titik penggantian perlu ditinjau.')
    files[path] = (parts[0]+f"$request->validate({_php({f['name']: f['rules'] for f in fields})})"+hashing
                   + parts[1]+f"$request->validate([{update_rules(fields, '$record')}])"+hashing+parts[2])
    model = ['protected $casts = '+_php({f['name']: CASTS[f['type']] for f in fields if f['type'] in CASTS})+';']
    if key != 'id':
        key_type = 'int' if next(f for f in fields if f['name'] == key)['type'] == 'integer' else 'string'
        model += [f'protected $primaryKey = {_php(key)};', 'public $incrementing = false;',
                  f'protected $keyType = {_php(key_type)};']
    if contract['hidden']:
        model.append(f"protected $hidden = {_php(contract['hidden'])};")
    if contract['defaults']:
        model.append('protected $attributes = ['+', '.join(
            f"{_php(name)} => {_literal(value)}" for name, value in contract['defaults'].items())+'];')
    path = f"app/Models/{spec['model']}.php"
    files[path] = _swap(files[path], 'protected $casts = [];', '\n    '.join(model))
    path = 'database/migrations/2026_11_04_000000_create_resource.php'
    migration = _swap(files[path], '\n            '.join(f"$table->text({_php(f['name'])});" for f in fields),
                      '\n            '.join(_column(spec, field) for field in fields))
    files[path] = migration if key == 'id' else _swap(migration, '$table->id();\n            ', '')
    files['critic/contract.json'] = json.dumps(contract, indent=2)+'\n'
    for name, destination in TEMPLATE_FILES.items():
        files[destination] = (TEMPLATES/name).read_text(encoding='utf-8')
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
