"""Contract validation for the extended field types.

spec.py stays byte-identical because it is part of the final package hash. Specs that spec.py
accepts are validated by spec.py alone (same result, same messages); only specs that use the
extended features are checked here: types decimal/boolean/date/email/enum/text/password,
nullable fields, a string format, a field "default" and a spec-level "primary_key".
A "sometimes" field is NOT NULL with a default: it may be omitted, but not sent as null.
"""
from datetime import date
import json
from pathlib import Path
import re

from . import spec as legacy
from .spec import OPERATIONS, SpecError

TYPES = ('string', 'text', 'integer', 'decimal', 'boolean', 'date', 'email', 'enum', 'password')
# Laravel rule that states each type; enum is stated by its in:... rule instead.
MARKERS = {'string': 'string', 'text': 'string', 'password': 'string', 'integer': 'integer',
           'decimal': 'numeric', 'boolean': 'boolean', 'date': 'date_format:Y-m-d', 'email': 'email'}
TEXTUAL = ('string', 'text', 'password')
MAX_LENGTH = {'string': 256, 'text': 65535, 'password': 256}
# Format presets for string/text and the Laravel rule each one becomes.
FORMATS = {'digits': 'regex:/^[0-9]+$/', 'alpha': 'alpha:ascii', 'alpha_num': 'alpha_num:ascii',
           'alpha_dash': 'alpha_dash:ascii', 'uppercase': 'regex:/^[^a-z]+$/', 'lowercase': 'regex:/^[^A-Z]+$/',
           'url': 'url'}  # Laravel's own uppercase/lowercase rules throw a 500 on array input
FORMAT_PATTERNS = {'digits': r'[0-9]+', 'alpha': r'[A-Za-z]+', 'alpha_num': r'[A-Za-z0-9]+',
                   'alpha_dash': r'[A-Za-z0-9_-]+', 'uppercase': r'[^a-z]+', 'lowercase': r'[^A-Z]+',
                   'url': r'https?://[^\s/$.?#][^\s]*'}
ENUM_VALUE = r'[A-Za-z0-9_-]{1,64}'
EMAIL = r'[^@\s]+@[^@\s]+\.[^@\s]+'
SCALE = r'decimal:0,[1-4]'  # Laravel rule; sets the number of decimal places (default 2)
_BOUNDS = {kind: (r'(min|max):(-?\d+)', int) for kind in TEXTUAL+('integer',)}
_BOUNDS.update({'decimal': (r'(min|max):(-?\d+(?:\.\d{1,4})?)', float),
                'date': (r'(after_or_equal|before_or_equal):(\d{4}-\d{2}-\d{2})', str)})


def _rule_value(kind, rule):
    """(label, value) for a bound or enum rule, else None. Date bounds are labelled min/max."""
    if kind == 'enum' and rule.startswith('in:'):
        return 'in', rule[3:].split(',')
    pattern, convert = _BOUNDS.get(kind, (None, None))
    match = pattern and re.fullmatch(pattern, rule)
    if match:
        return {'after_or_equal': 'min', 'before_or_equal': 'max'}.get(match.group(1), match.group(1)), convert(match.group(2))
    return None


def field_bounds(field):
    """Bounds of a validated field: min/max (int, float or ISO date) and enum values under 'in'."""
    return dict(item for item in (_rule_value(field['type'], rule) for rule in field['rules']) if item)


def field_scale(field):
    """Decimal places of a validated decimal field: N from a decimal:0,N rule, else 2."""
    return next((int(rule[10:]) for rule in field['rules'] if re.fullmatch(SCALE, rule)), 2)


def field_format(field):
    """Format preset name of a validated field, or None."""
    return next((name for name, rule in FORMATS.items() if rule in field['rules']), None)


def value_problem(field, value):
    """Why value is not a valid stored value for the field (used for defaults), or None."""
    kind, bounds, preset = field['type'], field_bounds(field), field_format(field)
    if kind in TEXTUAL:
        if not isinstance(value, str) or not value:
            return 'harus teks yang tidak kosong.'
        if not bounds.get('min', 0) <= len(value) <= bounds.get('max', MAX_LENGTH[kind]):
            return 'panjangnya di luar batas min/max.'
        if preset and not re.fullmatch(FORMAT_PATTERNS[preset], value):
            return f'tidak sesuai format "{preset}".'
        return None
    if kind == 'boolean':
        return None if type(value) is bool else 'harus true atau false.'
    if kind == 'email':
        return None if isinstance(value, str) and re.fullmatch(EMAIL, value) else 'harus alamat email.'
    if kind == 'enum':
        return None if value in bounds['in'] else 'harus salah satu dari values.'
    if kind == 'date':
        try:
            date.fromisoformat(value)
        except (TypeError, ValueError):
            return 'harus tanggal "YYYY-MM-DD".'
    elif kind == 'integer' and type(value) is not int:
        return 'harus angka bulat.'
    elif kind == 'decimal' and (type(value) not in (int, float) or round(value, field_scale(field)) != value):
        return f'harus angka dengan maksimal {field_scale(field)} angka di belakang koma.'
    if ('min' in bounds and value < bounds['min']) or ('max' in bounds and value > bounds['max']):
        return 'di luar batas min/max.'
    return None


def _require(condition, message):
    if not condition:
        raise SpecError(message)


def extended(data):
    if not isinstance(data, dict):
        return False
    fields = data.get('fields')
    markers = {'nullable', 'sometimes', *FORMATS.values()}
    return 'primary_key' in data or isinstance(fields, list) and any(
        isinstance(f, dict) and (f.get('type') not in ('string', 'integer') or 'default' in f
                                 or isinstance(f.get('rules'), list)
                                 and any(isinstance(r, str) and r in markers for r in f['rules']))
        for f in fields)


def validate_spec(data):
    try:
        return legacy.validate_spec(data)
    except SpecError:
        if not extended(data):
            raise
    _require(isinstance(data.get('fields'), list), 'fields: diperlukan minimal 1 field.')
    for field in data['fields']:
        _require(isinstance(field, dict) and {'name', 'type', 'rules'} <= set(field) <= {'name', 'type', 'rules', 'default'},
                 'Setiap field hanya memiliki name, type, rules dan opsional default.')
    # Everything except the extended parts is checked by spec.py on a string-only copy.
    legacy.validate_spec({**{k: v for k, v in data.items() if k != 'primary_key'},
                          'fields': [{'name': f['name'], 'type': 'string', 'rules': ['required', 'string']}
                                     for f in data['fields']]})
    for field in data['fields']:
        name, kind, rules = field['name'], field['type'], field['rules']
        _require(kind in TYPES, f'{name}: tipe didukung: {", ".join(TYPES)}.')
        _require(isinstance(rules, list) and rules and all(isinstance(r, str) for r in rules), 'rules harus berupa daftar string.')
        _require(len(rules) == len(set(rules)), 'Aturan field tidak boleh duplikat.')
        marker = MARKERS.get(kind)
        _require(len({'required', 'nullable', 'sometimes'} & set(rules)) == 1 and (marker is None or marker in rules),
                 f'{name}: wajib memuat tepat satu dari required/nullable/sometimes'+(f' dan {marker}.' if marker else '.'))
        bounds, formats, unique = {}, [], False
        scales = [rule for rule in rules if re.fullmatch(SCALE, rule)]
        _require(not scales or kind == 'decimal' and len(scales) == 1, f'{name}: maksimal satu decimal:0,N, hanya untuk tipe decimal.')
        scale = field_scale(field) if kind == 'decimal' else None
        for rule in rules:
            if rule in ('required', 'nullable', 'sometimes', marker) or rule in scales:
                continue
            parsed = _rule_value(kind, rule)
            if parsed:
                label, value = parsed
                _require(label not in bounds, f'{name}: batas invalid/duplikat.')
                if label == 'in':
                    _require(len(value) == len(set(value)) and all(re.fullmatch(ENUM_VALUE, v) for v in value),
                             f'{name}: nilai enum harus unik dan berupa huruf, angka, _ atau -.')
                elif kind == 'date':
                    try:
                        date.fromisoformat(value)
                    except ValueError:
                        raise SpecError(f'{name}: tanggal {value} tidak valid.') from None
                else:
                    _require(abs(value) <= 1000000, f'{name}: batas invalid/duplikat.')
                    _require(scale is None or round(value, scale) == value,
                             f'{name}: batas min/max melebihi {scale} angka di belakang koma.')
                    _require(kind not in TEXTUAL or value >= 0, f'{name}: panjang string harus nonnegatif.')
                bounds[label] = value
            elif rule in FORMATS.values():
                _require(kind in ('string', 'text'), f'{name}: format hanya untuk string dan text.')
                formats.append(rule)
            else:
                _require(kind not in ('boolean', 'password') and rule == f"unique:{data['resource']},{name}",
                         f'{name}: aturan tidak didukung: {rule}')
                unique = True
        _require(len(formats) <= 1, f'{name}: maksimal satu format.')
        _require(not (formats == [FORMATS['url']] and bounds), f'{name}: format url tidak memakai min/max.')
        _require(kind != 'password' or 'required' in rules, f'{name}: password harus wajib diisi.')
        _require(kind != 'enum' or 'in' in bounds, f'{name}: enum wajib memuat in:nilai1,nilai2.')
        _require(not {'min', 'max'} <= bounds.keys() or bounds['min'] <= bounds['max'], f'{name}: min melebihi max.')
        _require('sometimes' not in rules or 'default' in field, f'{name}: sometimes wajib memakai default.')
        if 'default' in field:
            _require('required' not in rules and not unique and kind != 'password',
                     f'{name}: default hanya untuk kolom nullable/sometimes, bukan required/unique/password.')
            problem = value_problem(field, field['default'])
            _require(problem is None, f'{name}: default {problem}')
    if 'primary_key' in data:
        key = data['primary_key']
        field = next((f for f in data['fields'] if f['name'] == key), None)
        _require(field is not None, 'primary_key harus nama salah satu field.')
        _require(field['type'] in ('string', 'integer') and 'required' in field['rules'] and 'default' not in field
                 and f"unique:{data['resource']},{key}" in field['rules'] and FORMATS['url'] not in field['rules'],
                 f'{key}: primary key harus string/integer yang wajib, unique, tanpa default dan bukan url.')
    return data


def load_spec(path: Path) -> dict:
    try:
        return validate_spec(json.loads(path.read_text(encoding='utf-8-sig')))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SpecError(f'Tidak dapat membaca spesifikasi: {exc}') from exc


__all__ = ['OPERATIONS', 'SpecError', 'TYPES', 'MARKERS', 'ENUM_VALUE', 'FORMATS', 'field_bounds',
           'field_format', 'field_scale', 'value_problem', 'validate_spec', 'load_spec']
