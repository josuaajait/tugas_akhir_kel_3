"""User-facing JSONC specification input.

The user edits one commented file. This module parses it with line numbers, tolerates harmless
slips (trailing commas, letter case, surrounding spaces), converts it to the internal v1 contract
and reports every problem with its line and a code excerpt. Keys the harness cannot test are
rejected, never silently ignored.
"""
import copy
from datetime import date
import json
from json.decoder import scanstring
import re
import textwrap

from .typed_resources import validate_resource_spec
from .typed_spec import (ENUM_VALUE, FORMATS, MARKERS, MAX_LENGTH, OPERATIONS, TEXTUAL, TYPES, SpecError,
                         field_bounds, field_format, value_problem)

SCHEMA_NAME = 'spesifikasi.schema.json'
TABLE_KEYS = ('$schema', 'table', 'model_name', 'controller_name', 'primary_key', 'fields')
FIELD_KEYS = ('name', 'type', 'nullable', 'unique', 'format', 'default', 'values', 'rules')
RULE_KEYS = ('min', 'max')
TYPE_CHOICES = ', '.join(f'"{kind}"' for kind in TYPES)
RESERVED_FIELDS = ('id', 'created_at', 'updated_at')
# Keys from the discussion proposal that the current harness cannot test yet.
PLANNED = {'timestamps', 'soft_deletes', 'indexes', 'relations', 'controller',
           'label', 'length', 'precision', 'scale', 'unsigned',
           'index', 'comment', 'fillable', 'hidden', 'cast', 'references', 'on_delete',
           'on_update'}
NAME = re.compile(r'[a-z][a-z0-9_]{0,63}')
CLASS = re.compile(r'[A-Z][A-Za-z0-9]{0,63}')


class SpecProblems(SpecError):
    """All problems of one file. Each problem is (path, message); path locates the line."""

    def __init__(self, problems, text=None, lines=None):
        self.problems, self.text, self.lines = problems, text, lines or {}
        super().__init__('\n'.join(message for _, message in problems))


# --------------------------------------------------------------------------- parsing

class _Parser:
    """Small JSONC parser: // and /* */ comments, trailing commas, records the line of every path."""

    def __init__(self, text):
        self.text, self.index, self.lines = text, 0, {}

    def line_at(self, index):
        return self.text.count('\n', 0, index)+1

    def fail(self, message, index=None):
        line = self.line_at(self.index if index is None else index)
        raise SpecProblems([(('@line', line), message)], self.text, {('@line', line): line})

    def skip(self):
        text = self.text
        while self.index < len(text):
            if text[self.index] in ' \t\r\n':
                self.index += 1
            elif text.startswith('//', self.index):
                end = text.find('\n', self.index)
                self.index = len(text) if end < 0 else end
            elif text.startswith('/*', self.index):
                end = text.find('*/', self.index+2)
                if end < 0:
                    self.fail('Komentar /* belum ditutup dengan */.')
                self.index = end+2
            else:
                break

    def parse(self):
        self.skip()
        if self.index >= len(self.text):
            self.fail('File kosong. Isi dengan spesifikasi { ... }.')
        value = self.value(())
        self.skip()
        if self.index < len(self.text):
            self.fail('Ada teks setelah tanda } penutup. Hapus teks tersebut.')
        return value

    def value(self, path):
        self.skip()
        if self.index >= len(self.text):
            self.fail('File berakhir sebelum waktunya. Periksa tanda } atau ] penutup.')
        self.lines.setdefault(path, self.line_at(self.index))
        char = self.text[self.index]
        if char == '{':
            return self.obj(path)
        if char == '[':
            return self.array(path)
        if char == '"':
            return self.string()
        for word, result in (('true', True), ('false', False), ('null', None)):
            if self.text.startswith(word, self.index):
                self.index += len(word)
                return result
        number = re.compile(r'-?\d+(\.\d+)?([eE][+-]?\d+)?').match(self.text, self.index)
        if number:
            self.index = number.end()
            return float(number.group()) if number.group(1) or number.group(2) else int(number.group())
        if char == "'":
            self.fail('Teks harus diapit tanda kutip dua "...", bukan kutip satu \'...\'.')
        if char in ',}]':
            self.fail('Nilai kosong. Isi nilainya, contoh "" untuk teks atau null bila tidak dipakai.')
        word = re.compile(r'[^\s,}\]]+').match(self.text, self.index).group()
        self.fail(f'Nilai {word} tidak dikenal. Teks harus diapit tanda kutip, contoh "{word}".')

    def string(self):
        start = self.index
        try:
            value, self.index = scanstring(self.text, self.index+1)
        except json.JSONDecodeError:
            self.fail('Tanda kutip " belum ditutup di baris ini.', start)
        return value

    def separator(self, closer, last_end, what):
        """After an item: consume ',' (trailing comma allowed) or the closer. True = finished."""
        self.skip()
        if self.index >= len(self.text):
            self.fail(f'Tanda {closer} penutup tidak ditemukan.')
        char = self.text[self.index]
        if char == closer:
            self.index += 1
            return True
        if char == ',':
            self.index += 1
            self.skip()
            if self.index < len(self.text) and self.text[self.index] == closer:
                self.index += 1  # tolerated trailing comma
                return True
            return False
        self.fail(f'Kurang tanda koma (,) di akhir baris ini sebelum {what} berikutnya.', last_end)

    def obj(self, path):
        self.index += 1
        result = {}
        self.skip()
        if self.index < len(self.text) and self.text[self.index] == '}':
            self.index += 1
            return result
        while True:
            self.skip()
            if self.index >= len(self.text) or self.text[self.index] != '"':
                self.fail('Nama key harus diapit tanda kutip dua, contoh "name".')
            key_start = self.index
            key = self.string()
            if key in result:
                self.fail(f'Key "{key}" ditulis dua kali dalam blok yang sama.', key_start)
            self.lines[path+(key,)] = self.line_at(key_start)
            self.skip()
            if self.index >= len(self.text) or self.text[self.index] != ':':
                self.fail(f'Setelah "{key}" harus ada tanda titik dua (:).')
            self.index += 1
            result[key] = self.value(path+(key,))
            if self.separator('}', self.index, 'key'):
                return result

    def array(self, path):
        self.index += 1
        result = []
        self.skip()
        if self.index < len(self.text) and self.text[self.index] == ']':
            self.index += 1
            return result
        while True:
            result.append(self.value(path+(len(result)+1,)))
            if self.separator(']', self.index, 'isian'):
                return result


def parse_text(text):
    """Return (data, lines). lines maps a path such as ('fields', 2, 'type') to its line number."""
    parser = _Parser(text.lstrip('﻿'))
    return parser.parse(), parser.lines


# --------------------------------------------------------------------------- conversion

def _studly(value):
    return ''.join(part[:1].upper()+part[1:] for part in value.split('_') if part)


def singular(word):
    if word.endswith('ies') and len(word) > 3:
        return word[:-3]+'y'
    if re.search(r'(ses|xes|zes|ches|shes)$', word):
        return word[:-2]
    if word.endswith('s') and not word.endswith('ss'):
        return word[:-1]
    return word


def default_names(table):
    parts = table.split('_')
    model = _studly('_'.join(parts[:-1]+[singular(parts[-1])]))
    return model, model+'Controller'


def _is_date(value):
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def _suggest(value):
    return re.sub(r'_+', '_', re.sub(r'[^a-z0-9]+', '_', value.strip().lower())).strip('_')


def _label(path):
    out = ''
    for part in path:
        out += f'[{part}]' if isinstance(part, int) else ('.' if out else '')+part
    return out


def to_contract(data, lines=None, text=None):
    """Convert user data to the internal v1 contract or raise SpecProblems with every problem."""
    problems = []

    def problem(path, message):
        problems.append((path, f'{_label(path)}: {message}' if path else message))

    def unknown(block, allowed, path):
        for key in block:
            if key in allowed:
                continue
            if key in PLANNED:
                problem(path+(key,), 'belum didukung pada versi ini (harness belum bisa mengujinya). Hapus key ini.')
            else:
                problem(path+(key,), f'key tidak dikenal. Yang tersedia: {", ".join(k for k in allowed if k != "$schema")}.')

    if not isinstance(data, dict):
        raise SpecProblems([((), 'Isi file harus berupa satu blok { ... }.')], text, lines)
    unknown(data, TABLE_KEYS, ())
    table = data.get('table')
    if isinstance(table, str):
        table = table.strip()
    if not isinstance(table, str) or not table:
        problem(('table',), 'belum diisi. Contoh: "books".')
        table = None
    elif not NAME.fullmatch(table):
        hint = _suggest(table)
        problem(('table',), f'"{table}" tidak valid. Pakai huruf kecil, angka, dan _'
                + (f', contoh "{hint}".' if hint and NAME.fullmatch(hint) else '; diawali huruf.'))
        table = None
    model, controller = default_names(table) if table else (None, None)
    for key in ('model_name', 'controller_name'):
        value = data.get(key)
        if value is None:
            continue
        value = value.strip() if isinstance(value, str) else value
        if not isinstance(value, str) or not CLASS.fullmatch(value):
            problem((key,), 'harus nama class, contoh "Person" / "PersonController", atau null.')
        elif key == 'controller_name' and not value.endswith('Controller'):
            problem((key,), 'harus berakhiran Controller.')
        elif key == 'model_name':
            model = value
            if data.get('controller_name') is None:
                controller = value+'Controller'
        else:
            controller = value

    primary = data.get('primary_key')
    if primary is not None and not (isinstance(primary, str) and NAME.fullmatch(primary)):
        problem(('primary_key',), 'harus nama salah satu kolom, contoh "nim", atau null (id otomatis).')
        primary = None
    raw_fields = data.get('fields')
    if not isinstance(raw_fields, list) or not raw_fields:
        problem(('fields',), 'harus berisi minimal satu kolom { ... }.')
        raw_fields = []
    fields, names = [], set()
    for number, raw in enumerate(raw_fields, 1):
        base = ('fields', number)
        if not isinstance(raw, dict):
            problem(base, 'harus berupa blok { ... }.')
            continue
        unknown(raw, FIELD_KEYS, base)
        name, kind = raw.get('name'), raw.get('type')
        name = name.strip() if isinstance(name, str) else name
        kind = kind.strip().lower() if isinstance(kind, str) else kind
        if not isinstance(name, str) or not name:
            problem(base+('name',), 'belum diisi. Contoh: "title".')
            name = None
        elif not NAME.fullmatch(name):
            hint = _suggest(name)
            problem(base+('name',), f'"{name}" tidak valid. Pakai huruf kecil, angka, dan _'
                    + (f', contoh "{hint}".' if hint and NAME.fullmatch(hint) else '; diawali huruf.'))
            name = None
        elif name in RESERVED_FIELDS:
            problem(base+('name',), f'"{name}" dibuat otomatis. Hapus kolom ini.')
            name = None
        elif name in names:
            problem(base+('name',), f'"{name}" sudah dipakai kolom lain.')
            name = None
        else:
            names.add(name)
        if kind in (None, ''):
            problem(base+('type',), f'belum diisi. Pilih salah satu: {TYPE_CHOICES}.')
            kind = None
        elif kind not in TYPES:
            problem(base+('type',), f'"{raw.get("type")}" tidak dikenal. Pilih salah satu: {TYPE_CHOICES}.')
            kind = None
        unique, nullable = raw.get('unique', False), raw.get('nullable', False)
        for key, value in (('unique', unique), ('nullable', nullable)):
            if type(value) is not bool:
                problem(base+(key,), 'harus true atau false (tanpa tanda kutip).')
        if kind == 'boolean' and unique is True:
            problem(base+('unique',), 'boolean hanya punya dua nilai, jadi tidak bisa unique. Isi false.')
        if kind == 'password':
            for key, value in (('unique', unique), ('nullable', nullable)):
                if value is True:
                    problem(base+(key,), 'tidak dipakai untuk password. Isi false.')
        preset = raw.get('format')
        if preset is not None and preset not in FORMATS:
            problem(base+('format',), 'pilih salah satu: '+', '.join(f'"{f}"' for f in FORMATS)+', atau null.')
            preset = None
        elif preset is not None and kind and kind not in ('string', 'text'):
            problem(base+('format',), 'hanya untuk type "string" atau "text". Isi null.')
            preset = None
        default = raw.get('default')
        if default is not None and kind == 'password':
            problem(base+('default',), 'password tidak boleh punya default. Isi null.')
            default = None
        elif default is not None and unique is True:
            problem(base+('default',), 'kolom unique tidak boleh punya default (nilainya akan kembar). Isi null.')
            default = None
        is_key = name is not None and name == primary
        if is_key:
            if kind and kind not in ('string', 'integer'):
                problem(base+('type',), 'primary key harus "string" atau "integer".')
            if nullable is True or default is not None:
                problem(base+('nullable',), 'primary key wajib diisi: nullable false dan default null.')
            if preset == 'url':
                problem(base+('format',), 'primary key tidak boleh berformat url.')
            unique = True  # a primary key is always unique
        values = raw.get('values')
        if kind == 'enum':
            if not isinstance(values, list) or not values:
                problem(base+('values',), 'wajib untuk enum, contoh ["aktif", "nonaktif"].')
            elif not all(isinstance(v, str) and re.fullmatch(ENUM_VALUE, v) for v in values):
                problem(base+('values',), 'setiap pilihan harus teks berisi huruf, angka, _ atau - (tanpa spasi/koma).')
            elif len(set(values)) != len(values):
                problem(base+('values',), 'ada pilihan yang ditulis dua kali.')
        elif values is not None and kind:
            problem(base+('values',), 'hanya dipakai untuk type "enum". Isi null atau hapus.')
        rules = raw.get('rules')
        rules = {} if rules is None else rules
        bounds = {}
        if not isinstance(rules, dict):
            problem(base+('rules',), 'harus blok, contoh { "min": 1, "max": 100 }.')
            rules = {}
        unknown(rules, RULE_KEYS, base+('rules',))
        for label in RULE_KEYS:
            value = rules.get(label)
            if value is None:
                continue
            where = base+('rules', label)
            if kind in ('boolean', 'email', 'enum'):
                problem(where, f'type "{kind}" tidak memakai min/max. Isi null.')
            elif kind == 'date':
                if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value) or not _is_date(value):
                    problem(where, 'untuk date, isi tanggal "YYYY-MM-DD", contoh "2000-01-01".')
                else:
                    bounds[label] = value
            elif kind == 'decimal':
                if type(value) not in (int, float) or round(value, 2) != value:
                    problem(where, 'untuk decimal, isi angka dengan maksimal 2 angka di belakang koma.')
                elif abs(value) > 1_000_000:
                    problem(where, 'untuk decimal, nilai harus -1000000 s.d. 1000000.')
                else:
                    bounds[label] = ('%.2f' % value).rstrip('0').rstrip('.')
            elif type(value) is not int:
                problem(where, 'harus angka bulat atau null.')
            elif kind in TEXTUAL and not 0 <= value <= MAX_LENGTH[kind]:
                problem(where, f'untuk {kind}, panjang harus 0–{MAX_LENGTH[kind]}.')
            elif preset == 'url':
                problem(where, 'format url tidak memakai min/max. Isi null.')
            elif kind == 'integer' and abs(value) > 1_000_000:
                problem(where, 'untuk integer, nilai harus -1000000 s.d. 1000000.')
            else:
                bounds[label] = value
        if len(bounds) == 2 and (bounds['min'] > bounds['max'] if kind == 'date'
                                 else float(bounds['min']) > float(bounds['max'])):
            problem(base+('rules',), f'min ({bounds["min"]}) lebih besar dari max ({bounds["max"]}).')
        if kind in TEXTUAL and bounds.get('max') == 0:
            problem(base+('rules', 'max'), 'max 0 berarti teks harus kosong, padahal kolom wajib diisi.')
        if name and kind:
            labels = {'min': 'after_or_equal', 'max': 'before_or_equal'} if kind == 'date' else {}
            # A default only applies when the field may be left out, so it makes the field nullable.
            field_rules = ['nullable' if nullable is True or default is not None else 'required']
            field_rules += [MARKERS[kind]] if kind in MARKERS else [f'in:{",".join(values or [])}']
            field_rules += [FORMATS[preset]] if preset else []
            field_rules += [f'{labels.get(k, k)}:{bounds[k]}' for k in RULE_KEYS if k in bounds]
            if unique is True and table:
                field_rules.append(f'unique:{table},{name}')
            field = {'name': name, 'type': kind, 'rules': field_rules}
            if default is not None:
                reason = value_problem(field, default)
                if reason:
                    problem(base+('default',), reason)
                field['default'] = default
            fields.append((base, field))
    if primary is not None and primary not in names:
        problem(('primary_key',), f'"{primary}" bukan nama kolom di fields.')
    if problems:
        raise SpecProblems(problems, text, lines)
    spec = {'spec_id': table, 'spec_version': '1.0', 'resource': table, 'model': model,
            'controller': controller, 'fields': [field for _, field in fields],
            'operations': copy.deepcopy(OPERATIONS)}
    if primary is not None:
        spec['primary_key'] = primary
    try:
        validate_resource_spec(spec)
    except SpecError as exc:
        # Harness-level limits (e.g. unique domain); point at the field when it is named.
        path = next((base for base, field in fields if str(exc).startswith(field['name']+':')), ())
        raise SpecProblems([(path, str(exc))], text, lines) from exc
    return spec


def load_user_text(text):
    data, lines = parse_text(text)
    return to_contract(data, lines, text)


def load_user_specs(text):
    """Return a list of contracts: one table, or every block of "tables": [ ... ]."""
    data, lines = parse_text(text)
    if not (isinstance(data, dict) and 'tables' in data):
        return [to_contract(data, lines, text)]
    problems = [((key,), f'{key}: tidak dipakai bersama "tables"; pindahkan ke dalam blok tabel.')
                for key in data if key not in ('$schema', 'tables')]
    blocks = data['tables']
    if not isinstance(blocks, list) or not blocks:
        raise SpecProblems(problems+[(('tables',), 'tables: harus berisi minimal satu tabel { ... }.')], text, lines)
    specs = []
    for number, block in enumerate(blocks, 1):
        try:
            spec = to_contract(block, None, text)
        except SpecProblems as exc:
            problems += [(('tables', number)+path, f'Tabel {number}: {message}') for path, message in exc.problems]
            continue
        if spec['resource'] in {other['resource'] for other in specs}:
            problems.append((('tables', number, 'table'), f'Tabel {number}: "{spec["resource"]}" sudah ditulis.'))
        specs.append(spec)
    if problems:
        raise SpecProblems(problems, text, lines)
    return specs


# --------------------------------------------------------------------------- reporting

def _line_for(path, lines):
    while path:
        if path in lines:
            return lines[path]
        path = path[:-1]
    return lines.get((), None)


def format_problems(error, context=1):
    """Render problems as 'baris N' plus a numbered excerpt of the file around that line."""
    source = (error.text or '').lstrip('﻿').splitlines()
    blocks = []
    for path, message in error.problems:
        line = path[1] if path[:1] == ('@line',) else _line_for(path, error.lines)
        if not line or not source:
            blocks.append(f'  ✗ {message}')
            continue
        excerpt = []
        width = len(str(min(len(source), line+context)))
        for number in range(max(1, line-context), min(len(source), line+context)+1):
            mark = '>' if number == line else ' '
            excerpt.append(f'   {mark} {number:>{width}} | {source[number-1].rstrip()}')
        blocks.append(f'  ✗ baris {line}: {message}\n'+'\n'.join(excerpt))
    return '\n'.join(blocks)


def summary(spec):
    key = spec.get('primary_key')
    lines = [f"Tabel {spec['resource']} → model {spec['model']} → controller {spec['controller']}",
             f"Primary key: {key} (diisi user, bukan auto increment)" if key else 'Primary key: id (auto increment)',
             f"Kolom ({len(spec['fields'])}):"]
    for field in spec['fields']:
        bounds = field_bounds(field)
        details = [field['type'], 'boleh kosong' if 'nullable' in field['rules'] else 'wajib']
        if field['name'] == key:
            details.append('primary key')
        if 'in' in bounds:
            details.append('pilihan: '+', '.join(bounds.pop('in')))
        if field_format(field):
            details.append('format '+field_format(field))
        unit = ' karakter' if field['type'] in TEXTUAL else ''
        details += [f'{label} {value}{unit}' for label, value in bounds.items()]
        if any(rule.startswith('unique:') for rule in field['rules']):
            details.append('unik')
        if 'default' in field:
            details.append(f"default {json.dumps(field['default'])}")
        if field['type'] == 'password':
            details.append('disimpan ter-hash, tidak ditampilkan')
        lines.append(f"  - {field['name']}: "+', '.join(details))
    lines.append('Operasi: index, store, show, update, destroy (otomatis).')
    return '\n'.join(lines)


# --------------------------------------------------------------------------- templates

_HEADER = '''\
// =====================================================================
//  SPESIFIKASI CRUD LARAVEL — isi, lalu SIMPAN (Ctrl+S).
//  Program memeriksa otomatis setiap kali file disimpan.
//
//  * Teks setelah // adalah panduan dan contoh; diabaikan program.
//  * id (auto increment), created_at, updated_at dibuat otomatis — jangan ditulis.
//    Pakai "primary_key" bila kunci data diisi user sendiri, misalnya NIM.
//  * Kolom wajib dikirim saat menambah (POST) dan mengubah (PUT),
//    kecuali kolom dengan "nullable": true atau yang punya "default".
//  * Beberapa tabel: tulis tiap tabel sebagai blok di dalam "tables": [ ... ];
//    setiap tabel diuji dan direvisi terpisah (relasi antar tabel belum didukung).
// =====================================================================
'''

_TABLE = '''\
  "table": "",               // WAJIB. Nama tabel, jamak, huruf kecil & _. Contoh: "books", "inventory_items"
  "model_name": null,        // opsional; null = otomatis (books -> Book). Contoh: "Person"
  "controller_name": null,   // opsional; null = otomatis (Book -> BookController)
  "primary_key": null,       // opsional; null = id auto increment. Isi nama kolom, contoh "nim",
                             // bila kunci diisi user (huruf/angka, bukan auto increment).
                             // Kolomnya harus string/integer, otomatis wajib & unique.

  "fields": ['''

_FIELD = '''    // ----- Kolom %d dari %d -----
    {
      "name": "",        // WAJIB. Huruf kecil & _. Contoh: "title", "page_count"
      "type": "",        // WAJIB. Pilih salah satu:
                         //   "string"  = teks pendek (judul, nama, kode), maks. 256
                         //   "text"    = teks panjang (deskripsi, alamat), maks. 65535
                         //   "integer" = bilangan bulat (stok, tahun)
                         //   "decimal" = angka desimal, maks. 2 digit koma (harga, nilai)
                         //   "boolean" = true/false (aktif, lunas)
                         //   "date"    = tanggal "YYYY-MM-DD" (tanggal lahir)
                         //   "email"   = alamat email
                         //   "enum"    = salah satu pilihan di "values"
                         //   "password"= kata sandi; disimpan ter-hash & tidak ditampilkan
      "nullable": false, // true = boleh dikosongkan (null)
      "unique": false,   // true = tidak boleh ada dua data dengan nilai sama (tidak untuk boolean/password)
      "format": null,    // khusus string/text: "digits" (angka saja, mis. NIM 2023001),
                         //   "alpha" (huruf), "alpha_num" (huruf+angka), "alpha_dash" (+ _ -),
                         //   "uppercase", "lowercase", "url"
      "default": null,   // nilai bila kolom tidak dikirim saat POST, contoh "aktif" / 0 / true
                         //   (kolom ber-default otomatis boleh kosong; tidak untuk unique/password)
      "values": null,    // khusus enum: daftar pilihan, contoh ["aktif", "cuti", "lulus"]
      "rules": { "min": null, "max": null }   // batas; null = tanpa batas
                         // string : panjang teks 0–256,   contoh { "min": 3, "max": 150 }
                         // text   : panjang teks 0–65535, contoh { "min": 10, "max": 2000 }
                         // password: panjang 0–256,       contoh { "min": 8, "max": 64 }
                         // integer: nilai angka,          contoh { "min": 0, "max": 5000 }
                         // decimal: nilai angka,          contoh { "min": 0, "max": 99999.99 }
                         // date   : rentang tanggal,      contoh { "min": "2000-01-01", "max": "2030-12-31" }
                         // boolean, email, enum, format url: tanpa min/max (biarkan null)
    }'''


def _table_template(columns):
    if type(columns) is not int or columns < 1:
        raise ValueError('Jumlah kolom minimal 1.')
    blocks = ',\n'.join(_FIELD % (number, columns) for number in range(1, columns+1))
    return _TABLE+'\n'+blocks+'\n  ]\n'


def build_template(columns):
    """columns: one count (one table) or a list of counts, one table each."""
    counts = columns if isinstance(columns, list) else [columns]
    if not counts:
        raise ValueError('Minimal 1 tabel.')
    start = _HEADER+'{\n  "$schema": "./%s",   // untuk autocomplete di VS Code; biarkan saja\n\n' % SCHEMA_NAME
    if len(counts) == 1:
        return start+_table_template(counts[0])+'}\n'
    tables = ',\n'.join(f'    // ===== Tabel {number} dari {len(counts)} =====\n    {{\n'
                        + textwrap.indent(_table_template(count), '    ')+'    }'
                        for number, count in enumerate(counts, 1))
    return start+'  "tables": [\n'+tables+'\n  ]\n}\n'


EXAMPLE = '''\
// CONTOH TERISI — data buku perpustakaan.
{
  "table": "books",
  "fields": [
    { "name": "title",          "type": "string",  "unique": true,  "rules": { "min": 3, "max": 150 } },
    { "name": "author",         "type": "string",  "unique": false, "rules": { "min": 1, "max": 100 } },
    { "name": "pages",          "type": "integer", "unique": false, "rules": { "min": 1, "max": 5000 } },
    { "name": "published_year", "type": "integer", "unique": false, "rules": { "min": 1900, "max": 2100 } }
  ]
}
'''


def _schema_name():
    return {'type': 'string', 'pattern': NAME.pattern+'$'}


SCHEMA = {
    '$schema': 'http://json-schema.org/draft-07/schema#',
    'title': 'Spesifikasi CRUD Laravel — Critic Agent',
    'type': 'object',
    'oneOf': [{'required': ['table', 'fields']}, {'required': ['tables']}],
    'additionalProperties': False,
    'properties': {
        '$schema': {'type': 'string'},
        'table': dict(_schema_name(), description='Nama tabel: bahasa Inggris, jamak, huruf kecil & _. '
                      'Model dan controller dibuat otomatis (books -> Book -> BookController).',
                      examples=['books', 'students', 'inventory_items']),
        'model_name': {'type': ['string', 'null'], 'pattern': CLASS.pattern+'$',
                       'description': 'Opsional. Isi hanya jika nama model otomatis salah, contoh "Person".'},
        'controller_name': {'type': ['string', 'null'], 'pattern': '^[A-Z][A-Za-z0-9]*Controller$',
                            'description': 'Opsional. Harus berakhiran Controller.'},
        'primary_key': {'type': ['string', 'null'], 'pattern': NAME.pattern+'$',
                        'description': 'Opsional. null = id auto increment; isi nama kolom (mis. "nim") '
                                       'bila kunci diisi user. Kolom itu harus string/integer.'},
        'fields': {
            'type': 'array', 'minItems': 1,
            'description': 'Daftar kolom. id, created_at, updated_at dibuat otomatis.',
            'items': {
                'type': 'object', 'required': ['name', 'type'], 'additionalProperties': False,
                'properties': {
                    'name': dict(_schema_name(), description='Nama kolom: huruf kecil & _.',
                                 **{'not': {'enum': list(RESERVED_FIELDS)}}),
                    'type': {'enum': list(TYPES), 'description': 'Tipe data kolom.',
                             'enumDescriptions': ['Teks pendek (judul, nama, kode). Batas = panjang 0–256.',
                                                  'Teks panjang (deskripsi). Batas = panjang 0–65535.',
                                                  'Bilangan bulat (stok, tahun). Batas = nilai.',
                                                  'Angka desimal, maks. 2 digit koma (harga). Batas = nilai.',
                                                  'true/false. Tanpa batas, tidak bisa unique.',
                                                  'Tanggal YYYY-MM-DD. Batas = tanggal.',
                                                  'Alamat email. Tanpa batas.',
                                                  'Salah satu pilihan di values. Tanpa batas.',
                                                  'Kata sandi: disimpan ter-hash, tidak tampil di respons. Batas = panjang.']},
                    'nullable': {'type': 'boolean', 'default': False,
                                 'description': 'true = boleh dikosongkan (null).'},
                    'unique': {'type': 'boolean', 'default': False,
                               'description': 'true = tidak boleh ada dua data dengan nilai sama.'},
                    'format': {'enum': list(FORMATS)+[None],
                               'description': 'Khusus string/text: digits, alpha, alpha_num, alpha_dash, '
                                              'uppercase, lowercase, url.'},
                    'default': {'type': ['string', 'number', 'boolean', 'null'],
                                'description': 'Nilai bila kolom tidak dikirim saat POST. Kolom jadi boleh kosong.'},
                    'values': {'type': ['array', 'null'], 'minItems': 1, 'uniqueItems': True,
                               'items': {'type': 'string', 'pattern': '^'+ENUM_VALUE+'$'},
                               'description': 'Khusus enum: daftar pilihan, contoh ["aktif", "cuti"].'},
                    'rules': {
                        'type': 'object', 'additionalProperties': False,
                        'description': 'Batas nilai. null = tanpa batas.',
                        'properties': {
                            'min': {'type': ['number', 'string', 'null'],
                                    'description': 'string: panjang minimal; integer/decimal: nilai minimal; '
                                                   'date: tanggal paling awal "YYYY-MM-DD".'},
                            'max': {'type': ['number', 'string', 'null'],
                                    'description': 'string: panjang maksimal (≤256); integer/decimal: nilai maksimal; '
                                                   'date: tanggal paling akhir "YYYY-MM-DD".'},
                        },
                    },
                },
            },
        },
    },
}
SCHEMA['properties']['tables'] = {
    'type': 'array', 'minItems': 1,
    'description': 'Beberapa tabel; setiap tabel diuji dan direvisi terpisah.',
    'items': {'type': 'object', 'required': ['table', 'fields'], 'additionalProperties': False,
              'properties': {k: v for k, v in SCHEMA['properties'].items() if k != '$schema'}},
}


GUIDE = '''\
Cara mengisi spesifikasi:
  1. File spesifikasi dibuka otomatis (VS Code bila terpasang, selain itu Notepad).
  2. Isi bagian yang bertanda WAJIB; contoh ada di komentar // di setiap baris.
  3. Simpan dengan Ctrl+S — hasil pemeriksaan langsung tampil di terminal ini.
  4. Bila valid, periksa ringkasan lalu jawab y.
  Otomatis: id, created_at, updated_at, nama model & controller, kelima operasi CRUD.
  Contoh lengkap: python -m critic_agent spec --contoh'''
