"""Contract validation for the extended field types.

spec.py stays byte-identical because it is part of the final package hash. Specs that spec.py
accepts are validated by spec.py alone (same result, same messages); only specs that use the
extended types or nullable fields are checked here.
"""
from datetime import date
import json
from pathlib import Path
import re

from . import spec as legacy
from .spec import OPERATIONS, SpecError

TYPES = ('string', 'integer', 'decimal', 'boolean', 'date', 'email', 'enum')
# Laravel rule that states each type; enum is stated by its in:... rule instead.
MARKERS = {'string': 'string', 'integer': 'integer', 'decimal': 'numeric', 'boolean': 'boolean',
           'date': 'date_format:Y-m-d', 'email': 'email'}
ENUM_VALUE = r'[A-Za-z0-9_-]{1,64}'
_BOUNDS = {'string': (r'(min|max):(-?\d+)', int), 'integer': (r'(min|max):(-?\d+)', int),
           'decimal': (r'(min|max):(-?\d+(?:\.\d{1,2})?)', float),
           'date': (r'(after_or_equal|before_or_equal):(\d{4}-\d{2}-\d{2})', str)}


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


def _require(condition, message):
    if not condition:
        raise SpecError(message)


def _extended(data):
    fields = data.get('fields') if isinstance(data, dict) else None
    return isinstance(fields, list) and any(
        isinstance(f, dict) and (f.get('type') not in ('string', 'integer')
                                 or 'nullable' in (f.get('rules') if isinstance(f.get('rules'), list) else []))
        for f in fields)


def validate_spec(data):
    try:
        return legacy.validate_spec(data)
    except SpecError:
        if not _extended(data):
            raise
    for field in data['fields']:
        _require(isinstance(field, dict) and set(field) == {'name', 'type', 'rules'},
                 'Setiap field hanya memiliki name, type, rules.')
    # Everything except the field rules is checked by spec.py on a string-only copy.
    legacy.validate_spec(dict(data, fields=[{'name': f['name'], 'type': 'string', 'rules': ['required', 'string']}
                                            for f in data['fields']]))
    for field in data['fields']:
        name, kind, rules = field['name'], field['type'], field['rules']
        _require(kind in TYPES, f'{name}: tipe didukung: {", ".join(TYPES)}.')
        _require(isinstance(rules, list) and rules and all(isinstance(r, str) for r in rules), 'rules harus berupa daftar string.')
        _require(len(rules) == len(set(rules)), 'Aturan field tidak boleh duplikat.')
        marker = MARKERS.get(kind)
        _require(len({'required', 'nullable'} & set(rules)) == 1 and (marker is None or marker in rules),
                 f'{name}: wajib memuat tepat satu dari required/nullable'+(f' dan {marker}.' if marker else '.'))
        bounds = {}
        for rule in rules:
            if rule in ('required', 'nullable', marker):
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
                    _require(kind != 'string' or value >= 0, f'{name}: panjang string harus nonnegatif.')
                bounds[label] = value
            else:
                _require(kind != 'boolean' and rule == f"unique:{data['resource']},{name}",
                         f'{name}: aturan tidak didukung: {rule}')
        _require(kind != 'enum' or 'in' in bounds, f'{name}: enum wajib memuat in:nilai1,nilai2.')
        _require(not {'min', 'max'} <= bounds.keys() or bounds['min'] <= bounds['max'], f'{name}: min melebihi max.')
    return data


def load_spec(path: Path) -> dict:
    try:
        return validate_spec(json.loads(path.read_text(encoding='utf-8-sig')))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SpecError(f'Tidak dapat membaca spesifikasi: {exc}') from exc


__all__ = ['OPERATIONS', 'SpecError', 'TYPES', 'MARKERS', 'ENUM_VALUE', 'field_bounds', 'validate_spec', 'load_spec']
