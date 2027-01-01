import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from test_foundation import temporary_directory


BOOKS_CONTROLLER = r"""<?php

namespace App\Http\Controllers;

use App\Models\Book;
use Illuminate\Http\Request;
use Illuminate\Validation\Rule;

class BookController extends Controller
{
    public function index()
    {
        return response()->json(['data' => Book::all()], 200);
    }

    public function store(Request $request)
    {
        $validated = $request->validate([
            'title' => ['required', 'string', 'max:80', 'unique:books,title'],
            'pages' => ['required', 'integer', 'min:1'],
        ]);

        return response()->json(['data' => Book::create($validated)], 201);
    }

    public function show(string $id)
    {
        return response()->json(['data' => Book::findOrFail($id)], 200);
    }

    public function update(Request $request, string $id)
    {
        $book = Book::findOrFail($id);
        $validated = $request->validate([
            'title' => ['required', 'string', 'max:80', Rule::unique('books', 'title')->ignore($book)],
            'pages' => ['required', 'integer', 'min:1'],
        ]);
        $book->update($validated);

        return response()->json(['data' => $book->fresh()], 200);
    }

    public function destroy(string $id)
    {
        Book::findOrFail($id)->delete();

        return response()->noContent();
    }
}
"""


BOOKS_INPUT = """// komentar panduan diabaikan
{
  "table": "books",
  "fields": [
    { "name": "title", "type": "string", "unique": true, "rules": { "min": null, "max": 80 } },
    // kolom kedua
    { "name": "pages", "type": "integer", "rules": { "min": 1 } }
  ]
}
"""


def books_file(folder):
    path = Path(folder)/'spec-books.jsonc'
    path.write_text(BOOKS_INPUT, encoding='utf-8')
    return path


def answers():
    # Summary confirmation only; the run confirmation is appended by each test.
    return ['y']


class SpecInputTests(unittest.TestCase):
    def problems(self, text):
        from critic_agent.spec_input import SpecProblems, load_user_text
        with self.assertRaises(SpecProblems) as caught:
            load_user_text(text)
        return caught.exception

    def contract(self, data):
        from critic_agent.spec_input import to_contract
        return to_contract(data)

    def error(self, data):
        from critic_agent.spec import SpecError
        with self.assertRaises(SpecError) as caught:
            self.contract(data)
        return str(caught.exception)

    def test_names_are_derived_from_table_and_can_be_overridden(self):
        from critic_agent.spec_input import default_names
        self.assertEqual(default_names('books'), ('Book', 'BookController'))
        self.assertEqual(default_names('categories'), ('Category', 'CategoryController'))
        self.assertEqual(default_names('boxes'), ('Box', 'BoxController'))
        self.assertEqual(default_names('inventory_items'), ('InventoryItem', 'InventoryItemController'))
        self.assertEqual(default_names('makanan'), ('Makanan', 'MakananController'))
        field = [{'name': 'name', 'type': 'string'}]
        spec = self.contract({'table': 'people', 'model_name': 'Person', 'fields': field})
        self.assertEqual((spec['model'], spec['controller']), ('Person', 'PersonController'))

    def test_template_has_one_block_per_column_and_every_blank_has_its_line(self):
        from critic_agent.spec_input import build_template, format_problems
        template = build_template(3)
        self.assertIn('Kolom 3 dari 3', template)
        self.assertNotIn('Kolom 4', template)
        error = self.problems(template)
        lines = template.splitlines()
        messages = [message for _, message in error.problems]
        self.assertEqual(len(messages), 7)  # table + 3 x (name, type)
        report = format_problems(error)
        for number in range(len(lines)):
            if '"table": ""' in lines[number]:
                self.assertIn(f'baris {number+1}: table: belum diisi', report)
                self.assertIn(f'> {number+1} | '+lines[number].rstrip(), report)
        self.assertEqual(report.count('fields[3].name: belum diisi'), 1)

    def test_harmless_slips_are_tolerated(self):
        from critic_agent.spec_input import load_user_text
        spec = load_user_text('{ "table": " books ", "fields": [ { "name": " title ", "type": "String", '
                              '"rules": { "max": 80, }, }, ], }')
        self.assertEqual(spec['fields'], [{'name': 'title', 'type': 'string', 'rules': ['required', 'string', 'max:80']}])

    def test_syntax_errors_name_the_line_and_show_code(self):
        from critic_agent.spec_input import format_problems
        cases = [
            ('{\n  "table": "books"\n  "fields": []\n}', 2, 'Kurang tanda koma'),
            ("{\n  \"table\": 'books',\n  \"fields\": []\n}", 2, 'kutip dua'),
            ('{\n  "table": "books,\n  "fields": []\n}', 2, 'belum ditutup'),
            ('{\n  "table": books,\n  "fields": []\n}', 2, 'diapit tanda kutip'),
            ('{\n  "table": "a",\n  "table": "b"\n}', 3, 'dua kali'),
        ]
        for text, line, message in cases:
            with self.subTest(text=text):
                report = format_problems(self.problems(text))
                self.assertIn(f'baris {line}:', report)
                self.assertIn(message, report)
                self.assertIn(f'> {line} | '+text.splitlines()[line-1], report)

    def test_comment_markers_inside_strings_are_data(self):
        from critic_agent.spec_input import parse_text
        self.assertEqual(parse_text('{"a": "http://x", /* c */ "b": 1} // c')[0], {'a': 'http://x', 'b': 1})

    def test_planned_keys_are_rejected_not_silently_ignored(self):
        message = self.error({'table': 'books', 'soft_deletes': True,
                              'fields': [{'name': 'title', 'type': 'string', 'hidden': True}]})
        self.assertIn('soft_deletes: belum didukung', message)
        self.assertIn('fields[1].hidden: belum didukung', message)
        self.assertIn('key tidak dikenal', self.error({'table': 'books', 'feilds': []}))

    def test_all_types_convert_to_laravel_rules(self):
        spec = self.contract({'table': 'students', 'fields': [
            {'name': 'nis', 'type': 'string', 'unique': True, 'rules': {'min': 5, 'max': 20}},
            {'name': 'score', 'type': 'decimal', 'nullable': True, 'rules': {'min': 0, 'max': 99.5}},
            {'name': 'active', 'type': 'boolean'},
            {'name': 'born', 'type': 'date', 'rules': {'min': '2000-01-01', 'max': '2015-12-31'}},
            {'name': 'mail', 'type': 'email', 'unique': True},
            {'name': 'status', 'type': 'enum', 'values': ['aktif', 'cuti', 'lulus']}]})
        self.assertEqual([f['rules'] for f in spec['fields']], [
            ['required', 'string', 'min:5', 'max:20', 'unique:students,nis'],
            ['nullable', 'numeric', 'min:0', 'max:99.5'],
            ['required', 'boolean'],
            ['required', 'date_format:Y-m-d', 'after_or_equal:2000-01-01', 'before_or_equal:2015-12-31'],
            ['required', 'email', 'unique:students,mail'],
            ['required', 'in:aktif,cuti,lulus']])

    def test_primary_key_format_default_password_and_text(self):
        from critic_agent.prompts import build_prompt
        from critic_agent.spec_input import summary
        spec = self.contract({'table': 'mahasiswa', 'primary_key': 'nim', 'fields': [
            {'name': 'nim', 'type': 'string', 'format': 'alpha_num', 'rules': {'min': 5, 'max': 12}},
            {'name': 'bio', 'type': 'text', 'rules': {'max': 2000}},
            {'name': 'sandi', 'type': 'password', 'rules': {'min': 8}},
            {'name': 'status', 'type': 'enum', 'values': ['aktif', 'cuti'], 'default': 'aktif'}]})
        self.assertEqual(spec['primary_key'], 'nim')
        self.assertEqual([f['rules'] for f in spec['fields']], [
            ['required', 'string', 'alpha_num:ascii', 'min:5', 'max:12', 'unique:mahasiswa,nim'],
            ['required', 'string', 'max:2000'],
            ['required', 'string', 'min:8'],
            ['nullable', 'in:aktif,cuti']])
        self.assertEqual(spec['fields'][3]['default'], 'aktif')
        self.assertIn('Primary key: nim', summary(spec))
        prompt = build_prompt(spec)
        for text in ('primary key is the field "nim"', 'Hash::make', 'may be omitted on POST'):
            self.assertIn(text, prompt)
        message = self.error({'table': 'mahasiswa', 'primary_key': 'kode', 'fields': [
            {'name': 'nim', 'type': 'decimal', 'format': 'digits', 'default': 1.234},
            {'name': 'sandi', 'type': 'password', 'unique': True, 'default': 'x'},
            {'name': 'kode_x', 'type': 'string', 'format': 'digits', 'default': '12a'},
            {'name': 'web', 'type': 'string', 'format': 'url', 'rules': {'max': 50}}]})
        for expected in ('fields[1].format: hanya untuk', 'fields[1].default: harus angka', 'fields[2].unique: tidak dipakai',
                         'fields[2].default: password', 'fields[3].default: tidak sesuai format "digits"',
                         'fields[4].rules.max: format url', 'primary_key: "kode" bukan nama kolom'):
            self.assertIn(expected, message)
        self.assertIn('primary key harus', self.error({'table': 'mahasiswa', 'primary_key': 'aktif', 'fields': [
            {'name': 'aktif', 'type': 'boolean'}]}))

    def test_new_type_mistakes_are_reported(self):
        message = self.error({'table': 'students', 'fields': [
            {'name': 'active', 'type': 'boolean', 'unique': True, 'rules': {'max': 1}},
            {'name': 'born', 'type': 'date', 'rules': {'min': '2020-02-30'}},
            {'name': 'price', 'type': 'decimal', 'rules': {'min': 0.125}},
            {'name': 'status', 'type': 'enum', 'values': ['a b']},
            {'name': 'kind', 'type': 'enum'},
            {'name': 'code', 'type': 'string', 'values': ['x'], 'nullable': 'ya'}]})
        for expected in ('fields[1].unique: boolean', 'fields[1].rules.max: type "boolean" tidak memakai',
                         'fields[2].rules.min: untuk date', 'fields[3].rules.min: untuk decimal',
                         'fields[4].values: setiap pilihan', 'fields[5].values: wajib untuk enum',
                         'fields[6].values: hanya dipakai', 'fields[6].nullable: harus true atau false'):
            self.assertIn(expected, message)
        self.assertIn('Minimal satu kolom harus wajib', self.error(
            {'table': 'notes', 'fields': [{'name': 'body', 'type': 'string', 'nullable': True}]}))

    def test_type_bounds_duplicates_and_bad_names_are_reported(self):
        message = self.error({'table': 'Data Buku', 'fields': [
            {'name': 'title', 'type': 'float'},
            {'name': 'pages', 'type': 'integer', 'rules': {'min': 10, 'max': 2}},
            {'name': 'pages', 'type': 'integer'}, {'name': 'id', 'type': 'integer'},
            {'name': 'Nama Lengkap', 'type': 'string', 'unique': 'ya'}]})
        self.assertIn('contoh "data_buku"', message)
        self.assertIn('"float" tidak dikenal', message)
        self.assertIn('min (10) lebih besar dari max (2)', message)
        self.assertIn('sudah dipakai', message)
        self.assertIn('dibuat otomatis', message)
        self.assertIn('contoh "nama_lengkap"', message)
        self.assertIn('unique: harus true atau false', message)

    def test_harness_limits_point_at_the_field(self):
        from critic_agent.spec_input import format_problems
        text = '{\n "table": "items",\n "fields": [\n  {"name": "code", "type": "integer", "unique": true,\n' \
               '   "rules": {"min": 1, "max": 3}}\n ]\n}'
        report = format_problems(self.problems(text))
        self.assertIn('domain minimal lima', report)
        self.assertIn('baris 4:', report)
        many = self.contract({'table': 'items', 'fields': [
            {'name': f'c{number}', 'type': 'integer'} for number in range(45)]})
        self.assertEqual(len(many['fields']), 45)
        from critic_agent.resources import render_resource, resource_contract
        wide = self.contract({'table': 'records', 'fields': [
            {'name': f'f{n}', 'type': 'string' if n % 2 else 'integer', 'unique': n % 5 == 0,
             'rules': {'min': 1, 'max': 40 if n % 2 else 900}} for n in range(30)]})
        contract = resource_contract(wide)
        self.assertEqual(contract['internal_tests'], 8+2*30)
        for role, values in contract['fixtures'].items():
            self.assertEqual(len(values), 30, role)
        self.assertTrue(render_resource(wide))

    def test_spec_command_prints_template_example_and_schema_is_valid(self):
        from critic_agent.spec_input import SCHEMA, load_user_text, parse_text
        result = subprocess.run([sys.executable, '-m', 'critic_agent', 'spec', '--kolom', '2'],
                                capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(parse_text(result.stdout)[0]['fields']), 2)
        result = subprocess.run([sys.executable, '-m', 'critic_agent', 'spec', '--contoh'],
                                capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(load_user_text(result.stdout)['model'], 'Book')
        self.assertEqual(SCHEMA['properties']['fields']['items']['properties']['type']['enum'], ['string', 'text', 'integer', 'decimal', 'boolean', 'date', 'email', 'enum', 'password'])


TWO_TABLES_INPUT = """{
  "tables": [
    { "table": "books", "fields": [ { "name": "title", "type": "string", "unique": true, "rules": { "max": 80 } },
                                    { "name": "pages", "type": "integer", "rules": { "min": 1 } } ] },
    // tabel kedua
    { "table": "members", "fields": [ { "name": "email", "type": "email", "unique": true } ] }
  ]
}
"""


class MultiTableSpecTests(unittest.TestCase):
    def test_tables_block_gives_one_contract_per_table_and_single_stays_a_list_of_one(self):
        from critic_agent.spec_input import load_user_specs
        specs = load_user_specs(TWO_TABLES_INPUT)
        self.assertEqual([(s['resource'], s['controller']) for s in specs],
                         [('books', 'BookController'), ('members', 'MemberController')])
        self.assertIn('unique:members,email', specs[1]['fields'][0]['rules'])
        self.assertEqual([s['resource'] for s in load_user_specs(BOOKS_INPUT)], ['books'])

    def test_problems_name_the_table_and_point_at_its_line(self):
        from critic_agent.spec_input import SpecProblems, format_problems, load_user_specs
        broken = TWO_TABLES_INPUT.replace('"type": "email"', '"type": "mail"')
        with self.assertRaises(SpecProblems) as caught:
            load_user_specs(broken)
        rendered = format_problems(caught.exception)
        self.assertIn('baris 6: Tabel 2: fields[1].type', rendered)
        for text, message in ((TWO_TABLES_INPUT.replace('"members"', '"books"'), 'sudah ditulis'),
                              ('{ "tables": [] }', 'minimal satu tabel'),
                              ('{ "table": "x", "tables": [ { "table": "y", "fields": [ { "name": "a", '
                               '"type": "string" } ] } ] }', 'tidak dipakai bersama')):
            with self.subTest(message=message), self.assertRaises(SpecProblems) as caught:
                load_user_specs(text)
            self.assertIn(message, str(caught.exception))

    def test_multi_table_template_parses_into_tables_with_their_columns(self):
        from critic_agent.interactive import _columns
        from critic_agent.spec_input import build_template, parse_text
        self.assertEqual(_columns('3, 4'), [3, 4])
        data = parse_text(build_template([2, 3]))[0]
        self.assertEqual([len(table['fields']) for table in data['tables']], [2, 3])
        self.assertIn('fields', parse_text(build_template([2]))[0])


class InteractiveTests(unittest.TestCase):
    def collect(self, values, **kwargs):
        from critic_agent.interactive import collect_spec
        messages = []
        supplied = iter(values)
        [spec], _ = collect_spec(read=lambda prompt: next(supplied), write=messages.append, **kwargs)
        return spec, messages

    def test_collects_user_fields_into_reusable_contract(self):
        with temporary_directory() as tmp:
            spec, messages = self.collect(answers(), spec_file=books_file(tmp))
        self.assertEqual(spec['resource'], 'books')
        self.assertEqual(spec['model'], 'Book')
        self.assertEqual(spec['controller'], 'BookController')
        self.assertEqual(spec['fields'], [
            {'name': 'title', 'type': 'string',
             'rules': ['required', 'string', 'max:80', 'unique:books,title']},
            {'name': 'pages', 'type': 'integer', 'rules': ['required', 'integer', 'min:1']},
        ])
        self.assertEqual(spec['operations']['destroy'], {'success_status': 204, 'not_found_status': 404})
        self.assertTrue(any('BookController' in m for m in messages))

    def test_column_count_is_asked_first_and_validated(self):
        opened = []
        values = iter(['abc', '0', '2', 'batal'])
        messages = []
        from critic_agent.interactive import collect_spec
        with self.assertRaises(EOFError):
            collect_spec(read=lambda prompt: next(values), write=messages.append,
                         open_file=lambda path: opened.append(path) or True)
        text = '\n'.join(messages)
        self.assertIn('Masukkan angka', text)
        self.assertIn('Minimal 1', text)
        content = opened[0].read_text(encoding='utf-8')
        self.assertIn('Kolom 2 dari 2', content)
        self.assertTrue((opened[0].parent/'spesifikasi.schema.json').is_file())
        self.assertFalse(list(opened[0].parent.glob('CONTOH*')))

    def test_enter_mode_detects_unsaved_file_then_accepts_saved_one(self):
        opened = []
        prompts = []

        def read(prompt):
            prompts.append(prompt)
            step = len(prompts)
            if step == 1:
                return '2'                     # columns
            if step == 2:
                return ''                      # not saved yet -> unchanged template
            if step == 3:
                opened[0].write_text(BOOKS_INPUT, encoding='utf-8')
                return ''
            if step == 4:
                return 'n'                     # summary wrong
            if step == 5:
                return ''                      # still unchanged
            if step == 6:
                opened[0].write_text(BOOKS_INPUT+'\n', encoding='utf-8')
                return ''
            return 'y'

        from critic_agent.interactive import collect_spec
        messages = []
        [spec], source = collect_spec(read=read, write=messages.append,
                                    open_file=lambda path: opened.append(path) or True)
        self.assertEqual(spec['model'], 'Book')
        self.assertEqual(source, BOOKS_INPUT+'\n')
        text = '\n'.join(messages)
        self.assertEqual(text.count('perubahan belum tersimpan'), 2)
        self.assertIn('Ctrl+S', text)

    def test_live_mode_checks_each_save_and_shows_line_and_code(self):
        opened = []
        saves = iter([
            '{\n  "table": "makanan",\n  "fields": [\n    { "name": "nama", "type": "teks" }\n  ]\n}\n',
            '{\n  "table": "makanan",\n  "fields": [\n    { "name": "nama", "type": "string", "unique": true,\n'
            '      "rules": { "min": 0, "max": 50 } }\n  ]\n}\n',
        ])

        def wait(path, signature):
            path.write_text(next(saves), encoding='utf-8')
            return ('saved', signature)

        from critic_agent.interactive import collect_spec
        messages = []
        values = iter(['1', 'y'])
        [spec], _ = collect_spec(read=lambda prompt: next(values), write=messages.append, wait=wait,
                               open_file=lambda path: opened.append(path) or True)
        text = '\n'.join(messages)
        self.assertIn('Menunggu file disimpan', text)
        self.assertIn('Disimpan — 1 masalah', text)
        self.assertIn('baris 4: fields[1].type: "teks" tidak dikenal', text)
        self.assertIn('> 4 |     { "name": "nama", "type": "teks" }', text)
        self.assertIn('Disimpan — valid ✓', text)
        self.assertEqual((spec['model'], spec['controller']), ('Makanan', 'MakananController'))
        self.assertEqual(spec['fields'][0]['rules'], ['required', 'string', 'min:0', 'max:50', 'unique:makanan,nama'])

    def test_watch_file_returns_after_a_settled_save(self):
        from critic_agent.interactive import _signature, watch_file
        with temporary_directory() as tmp:
            path = Path(tmp)/'spec.jsonc'
            path.write_text('a', encoding='utf-8')
            before = _signature(path)
            calls = []

            def sleep(seconds):
                calls.append(seconds)
                if len(calls) == 2:
                    path.write_text('changed', encoding='utf-8')

            self.assertEqual(watch_file(path, before, sleep=sleep), _signature(path))

    def test_repeated_identical_problems_are_reported_in_one_short_line(self):
        saves = iter([
            '{"table": "books", "fields": [{"name": "", "type": ""}]}',
            '{"table": "books",  "fields": [{"name": "", "type": ""}]}',
            '{"table": "books", "fields": [{"name": "title", "type": "string"}]}',
        ])

        def wait(path, signature):
            path.write_text(next(saves), encoding='utf-8')
            return ('saved', signature)

        from critic_agent.interactive import collect_spec
        messages = []
        values = iter(['1', 'y'])
        collect_spec(read=lambda prompt: next(values), write=messages.append, wait=wait,
                     open_file=lambda path: True)
        reports = [m for m in messages if 'Disimpan' in m]
        self.assertIn('2 masalah:', reports[0])
        self.assertRegex(reports[1], r'masih 2 masalah yang sama \(baris 1\)\.$')
        self.assertNotIn('\n', reports[1])
        self.assertIn('valid ✓', reports[2])
        self.assertEqual(sum('Menunggu file disimpan' in m for m in messages), 2)

    def test_prerequisites_are_checked_before_the_spec_is_filled(self):
        from critic_agent.interactive import ensure_prerequisites
        down = {'ready': False, 'checks': {'python': {'ok': True}, 'php': {'ok': True},
                                           'docker': {'ok': False, 'detail': 'npipe missing'},
                                           'ollama': {'ok': False, 'detail': 'refused'},
                                           'qwen': {'ok': False, 'detail': 'n/a'}}}
        up = {'ready': True, 'checks': {'python': {'ok': True}, 'php': {'ok': True}, 'docker': {'ok': True},
                                        'ollama': {'ok': True, 'detail': ['qwen2.5:7b-instruct']},
                                        'qwen': {'ok': True}}}
        messages = []
        with patch('critic_agent.interactive.doctor', side_effect=[down, up]):
            ensure_prerequisites('qwen2.5:7b-instruct', read=lambda prompt: '', write=messages.append)
        text = '\n'.join(messages)
        self.assertIn('Docker Desktop', text)
        self.assertIn('Ollama', text)
        self.assertNotIn('ollama pull', text)  # model is not checked while Ollama is down
        self.assertIn('Prasyarat siap', text)
        with patch('critic_agent.interactive.doctor', return_value=down):
            with self.assertRaises(EOFError):
                ensure_prerequisites('m', read=lambda prompt: 'batal', write=lambda text: None)
            result = ensure_prerequisites('m', read=lambda prompt: 'lanjut', write=messages.append)
        self.assertFalse(result['ready'])

    def test_start_with_precheck_stops_before_files_when_cancelled(self):
        from critic_agent.interactive import start_interactive
        down = {'ready': False, 'checks': {'docker': {'ok': False, 'detail': 'npipe missing'}}}
        with temporary_directory() as tmp, patch('critic_agent.interactive.doctor', return_value=down), \
                patch('builtins.input', side_effect=['batal']):
            result = start_interactive(Path(tmp)/'sessions', write=lambda text: None, precheck=True)
        self.assertEqual(result['status'], 'CANCELLED')
        self.assertFalse((Path(tmp)/'sessions').exists())

    def test_batal_cancels_at_the_column_question(self):
        from critic_agent.interactive import collect_spec
        with self.assertRaises(EOFError):
            collect_spec(read=lambda prompt: 'batal', write=lambda text: None)

    def test_batal_cancels(self):
        from critic_agent.interactive import collect_spec
        values = iter(['1', 'batal'])
        with self.assertRaises(EOFError):
            collect_spec(read=lambda prompt: next(values), write=lambda text: None)

    def test_decline_confirmation_has_no_files_or_model_calls(self):
        from critic_agent.interactive import start_interactive
        with temporary_directory() as tmp, patch('builtins.input', side_effect=answers()+['n']):
            result = start_interactive(Path(tmp)/'sessions', write=lambda text: None,
                                       spec_file=books_file(tmp))
            self.assertEqual(result['status'], 'CANCELLED')
            self.assertFalse((Path(tmp)/'sessions').exists())

    def test_eof_and_interrupt_cancel_without_traceback(self):
        from critic_agent.cli import main
        for error in (EOFError, KeyboardInterrupt):
            with self.subTest(error=error), temporary_directory() as tmp:
                with patch('builtins.input', side_effect=error), contextlib.redirect_stderr(io.StringIO()), \
                        contextlib.redirect_stdout(io.StringIO()) as output:
                    code = main(['start', '--no-editor', '--output', str(Path(tmp)/'sessions')])
                self.assertEqual(code, 130)
                self.assertEqual(json.loads(output.getvalue())['status'], 'CANCELLED')
                self.assertFalse((Path(tmp)/'sessions').exists())

    def test_real_terminal_input_can_cancel_without_a_spec_file(self):
        with temporary_directory() as tmp:
            spec = books_file(tmp)
            output = Path(tmp)/'sessions'
            result = subprocess.run([sys.executable, '-m', 'critic_agent', 'start', '--output', str(output),
                                     '--spec-file', str(spec)],
                                    input='\n'.join(answers()+['n'])+'\n', capture_output=True,
                                    text=True, encoding='utf-8')
            self.assertEqual(result.returncode, 130, result.stderr)
            self.assertEqual(json.loads(result.stdout)['status'], 'CANCELLED')
            self.assertIn('BookController', result.stderr)
            self.assertFalse(output.exists())

    def test_start_help_and_invalid_configuration_before_input(self):
        result = subprocess.run([sys.executable, '-m', 'critic_agent', 'start', '--help'],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        from critic_agent.cli import main
        with patch('builtins.input', side_effect=AssertionError('must not prompt')), \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(['start', '--temperature', 'nan']), 2)


class StartExecutionTests(unittest.TestCase):
    def ready(self):
        return {'ready': True, 'checks': {
            'python': {'ok': True}, 'php': {'ok': True}, 'docker': {'ok': True},
            'ollama': {'ok': True, 'detail': ['qwen2.5:7b-instruct']}, 'qwen': {'ok': True},
        }}

    def test_environment_failure_preserves_spec_and_stops_before_build(self):
        from critic_agent.interactive import start_interactive
        with temporary_directory() as tmp, patch('builtins.input', side_effect=answers()+['y']), \
                patch('critic_agent.interactive.doctor', return_value={'ready': False, 'checks': {
                    'docker': {'ok': False, 'detail': 'endpoint unavailable'}}}):
            result = start_interactive(Path(tmp), write=lambda text: None, spec_file=books_file(tmp))
            self.assertEqual(result['status'], 'ERROR')
            self.assertEqual(result['stage'], 'prerequisites')
            folder = Path(result['session_directory'])
            self.assertEqual(json.loads((folder/'spec.json').read_text())['resource'], 'books')
            self.assertEqual(json.loads((folder/'session.json').read_text())['status'], 'ERROR')
            self.assertFalse((folder/'runs').exists())

    def test_build_failure_is_archived_without_model_generation(self):
        from critic_agent.interactive import start_interactive
        with temporary_directory() as tmp:
            build = Path(tmp)/'failed-build'
            build.mkdir()
            (build/'build_result.json').write_text(json.dumps({'status': 'ERROR', 'detail': 'build failed'}))
            with patch('builtins.input', side_effect=answers()+['y']), \
                    patch('critic_agent.interactive.doctor', return_value=self.ready()), \
                    patch('critic_agent.interactive.prepare_base', return_value='critic-laravel:dev'), \
                    patch('critic_agent.interactive.build_resource', return_value=build):
                result = start_interactive(Path(tmp)/'sessions', write=lambda text: None,
                                            spec_file=books_file(tmp))
            self.assertEqual(result['status'], 'ERROR')
            self.assertEqual(result['stage'], 'build_resource')
            self.assertEqual(result['build_directory'], str(build.resolve()))
            self.assertFalse((Path(result['session_directory'])/'runs').exists())

    def test_readiness_failure_stops_before_loop(self):
        self.execute(readiness={'status': 'ERROR', 'reason': 'reference_not_ready'}, expected='ERROR')

    def test_ready_runs_real_loop_and_retains_terminal_status(self):
        self.execute(readiness={'status': 'READY', 'image_id': 'sha256:'+'a'*64}, expected='BELUM LOLOS')

    def test_success_requires_actual_dynamic_pass_and_exposes_final_code(self):
        self.execute(readiness={'status': 'READY', 'image_id': 'sha256:'+'a'*64}, expected='LOLOS')

    def test_interrupt_during_model_call_records_terminal_loop_and_location(self):
        from critic_agent.cli import main
        from critic_agent.resources import ResourceDockerRunner
        with temporary_directory() as tmp:
            folder = Path(tmp)
            build = folder/'built'
            build.mkdir()
            (build/'build_result.json').write_text(json.dumps({'status': 'BUILT'}))
            with patch('builtins.input', side_effect=answers()+['y']), \
                    patch('critic_agent.interactive.doctor', return_value=self.ready()), \
                    patch('critic_agent.interactive.prepare_base', return_value='critic-laravel:dev'), \
                    patch('critic_agent.interactive.build_resource', return_value=build), \
                    patch.object(ResourceDockerRunner, 'check_reference', return_value={
                        'status': 'READY', 'image_id': 'sha256:'+'a'*64}), \
                    patch('critic_agent.ollama.OllamaClient.generate', side_effect=KeyboardInterrupt), \
                    contextlib.redirect_stdout(io.StringIO()) as output, \
                    contextlib.redirect_stderr(io.StringIO()):
                code = main(['start', '--output', str(folder/'sessions'), '--profile', 'spec-v1',
                             '--spec-file', str(books_file(folder))])
            self.assertEqual(code, 130)
            result = json.loads(output.getvalue())
            self.assertEqual(result['status'], 'CANCELLED')
            run = Path(result['run_directory'])
            for name in ('history.json', 'run_manifest.json'):
                saved = json.loads((run/name).read_text())
                self.assertEqual(saved['status'], 'ERROR')
                self.assertEqual(saved['stop_reason'], 'user_cancelled')
            self.assertTrue((run/'attempts/0/prompt.txt').is_file())
            self.assertIn('dibatalkan', json.loads((run/'attempts/0/result.json').read_text())['error'])

    def test_laravel_profile_requires_pint_and_rules_for_lolos(self):
        self.execute(readiness={'status': 'READY', 'image_id': 'sha256:'+'a'*64}, expected='LOLOS',
                     profile='laravel-12-v1')

    def test_laravel_profile_pint_violation_is_not_lolos(self):
        self.execute(readiness={'status': 'READY', 'image_id': 'sha256:'+'a'*64}, expected='BELUM LOLOS',
                     profile='laravel-12-v1', style={'status': 'FAILED_STYLE', 'image_id': 'sha256:'+'c'*64,
                                                     'fixers': ['blank_line_before_statement'], 'diff': '+'})

    def test_two_tables_run_separate_loops_and_overall_status_is_the_worst(self):
        from critic_agent.cli import main
        from critic_agent.resources import ResourceDockerRunner
        from test_static import GOOD
        with temporary_directory() as tmp:
            folder = Path(tmp)
            build = folder/'built'
            build.mkdir()
            (build/'build_result.json').write_text(json.dumps({'status': 'BUILT'}))
            spec_file = folder/'two.jsonc'
            spec_file.write_text(TWO_TABLES_INPUT, encoding='utf-8')
            built = []
            # Qwen answers BookController both times: books passes, members fails its static contract.
            with patch('builtins.input', side_effect=answers()+['y']), \
                    patch('critic_agent.interactive.doctor', return_value=self.ready()), \
                    patch('critic_agent.interactive.prepare_base', return_value='critic-laravel:dev'), \
                    patch('critic_agent.interactive.build_resource',
                          side_effect=lambda spec, *a, **k: built.append(spec['resource']) or build), \
                    patch.object(ResourceDockerRunner, 'check_reference', return_value={
                        'status': 'READY', 'image_id': 'sha256:'+'a'*64}), \
                    patch.object(ResourceDockerRunner, 'check_candidate', return_value={
                        'status': 'PASSED_INTERNAL', 'image_id': 'sha256:'+'a'*64,
                        'summary': {'total': 12, 'passed': 12, 'failure': 0, 'error': 0, 'skipped': 0}}), \
                    patch('critic_agent.ollama.OllamaClient.generate', return_value={
                        'done': True, 'response': GOOD.replace('ProductController', 'BookController')}), \
                    contextlib.redirect_stdout(io.StringIO()) as output, \
                    contextlib.redirect_stderr(io.StringIO()):
                code = main(['start', '--output', str(folder/'sessions'), '--max-revisions', '0',
                             '--profile', 'spec-v1', '--spec-file', str(spec_file)])
            result = json.loads(output.getvalue())
            self.assertEqual(built, ['books', 'members'])
            self.assertEqual((code, result['status']), (1, 'BELUM LOLOS'))
            self.assertEqual([(t['table'], t['status']) for t in result['tables']],
                             [('books', 'LOLOS'), ('members', 'BELUM LOLOS')])
            session = Path(result['session_directory'])
            self.assertEqual(len(json.loads((session/'spec.json').read_text())), 2)
            for table in result['tables']:
                run = Path(table['run_directory'])
                self.assertEqual(run.parent, session/'tables'/table['table']/'runs')
                self.assertEqual(json.loads((run/'spec.json').read_text())['resource'], table['table'])
                self.assertTrue(table['history'])
            self.assertTrue((session/'tables'/'members'/'readiness.json').is_file())

    def test_each_unfinished_iteration_waits_for_user_approval(self):
        from critic_agent.interactive import start_interactive
        from critic_agent.resources import ResourceDockerRunner
        # answers after the attempts -> (model calls, stop reason, session status)
        cases = [(['y'], 1, 'user_stopped', 'BELUM LOLOS'), (['x', 'n', 'y'], 2, 'user_stopped', 'BELUM LOLOS'),
                 (['n', 'n'], 3, 'max_revisions', 'BELUM LOLOS'), ([EOFError], 1, 'user_cancelled', 'CANCELLED')]
        for replies, calls, reason, status in cases:
            with self.subTest(replies=replies), temporary_directory() as tmp:
                folder = Path(tmp)
                build = folder/'built'
                build.mkdir()
                (build/'build_result.json').write_text(json.dumps({'status': 'BUILT'}))
                responses = [{'done': True, 'response': f'No PHP code {n}.'} for n in range(3)]
                with patch('builtins.input', side_effect=answers()+['y']+replies) as asked, \
                        patch('critic_agent.interactive.doctor', return_value=self.ready()), \
                        patch('critic_agent.interactive.prepare_base', return_value='critic-laravel:dev'), \
                        patch('critic_agent.interactive.build_resource', return_value=build), \
                        patch.object(ResourceDockerRunner, 'check_reference', return_value={
                            'status': 'READY', 'image_id': 'sha256:'+'a'*64}), \
                        patch('critic_agent.ollama.OllamaClient.generate', side_effect=responses) as model, \
                        contextlib.redirect_stderr(io.StringIO()):
                    result = start_interactive(folder/'sessions', write=lambda text: None, max_revisions=2,
                                               profile='spec-v1', spec_file=books_file(folder),
                                               approve_iterations=True)
                self.assertEqual((model.call_count, asked.call_count), (calls, 2+len(replies)))
                self.assertEqual(result['status'], status)
                for name in ('history.json', 'run_manifest.json'):
                    saved = json.loads((Path(result['run_directory'])/name).read_text())
                    self.assertEqual((saved['stop_reason'], saved['revision_count']), (reason, calls-1))

    def execute(self, *, readiness, expected, profile='spec-v1', style=None):
        from critic_agent.interactive import start_interactive
        from critic_agent.pint import PintRunner
        from critic_agent.resources import ResourceDockerRunner
        from test_static import GOOD
        compliant = BOOKS_CONTROLLER if profile == 'laravel-12-v1' else GOOD.replace('ProductController', 'BookController')
        response = compliant if expected == 'LOLOS' or style else 'No PHP code was produced.'
        style = style or {'status': 'PASSED_STYLE', 'image_id': 'sha256:'+'c'*64, 'fixers': [], 'diff': ''}
        # External Docker and model are controlled; real orchestrator creates immutable attempt archives.
        with temporary_directory() as tmp:
            folder = Path(tmp)
            build = folder/'built'
            build.mkdir()
            (build/'build_result.json').write_text(json.dumps({'status': 'BUILT'}))
            with patch('builtins.input', side_effect=answers()+['y']), \
                    patch('critic_agent.interactive.doctor', return_value=self.ready()), \
                    patch('critic_agent.interactive.prepare_base', return_value='critic-laravel:dev'), \
                    patch('critic_agent.interactive.build_resource', return_value=build), \
                    patch.object(ResourceDockerRunner, 'check_reference', return_value=readiness), \
                    patch.object(ResourceDockerRunner, 'check_candidate', return_value={
                        'status': 'PASSED_INTERNAL', 'image_id': 'sha256:'+'a'*64,
                        'summary': {'total': 12, 'passed': 12, 'failure': 0, 'error': 0, 'skipped': 0}}), \
                    patch('critic_agent.interactive.prepare_pint', return_value='critic-pint:dev'), \
                    patch.object(PintRunner, 'check', return_value=style), \
                    patch('critic_agent.ollama.OllamaClient.generate', return_value={
                        'done': True, 'response': response}):
                if expected == 'LOLOS':
                    from critic_agent.cli import main
                    with contextlib.redirect_stdout(io.StringIO()) as output, \
                            contextlib.redirect_stderr(io.StringIO()):
                        exit_code = main(['start', '--output', str(folder/'sessions'), '--max-revisions', '0',
                                          '--profile', profile, '--spec-file', str(books_file(folder))])
                    self.assertEqual(exit_code, 0)
                    result = json.loads(output.getvalue())
                    self.assertEqual(result['history'][0]['passed'], 12)
                    self.assertTrue(Path(result['final_controller']).is_file())
                else:
                    messages = []
                    result = start_interactive(folder/'sessions', write=messages.append, max_revisions=0,
                                               profile=profile, spec_file=books_file(folder))
                    if expected != 'ERROR':
                        shown = chr(10).join(messages)
                        self.assertIn('Percobaan awal — hasil Qwen', shown)
            self.assertEqual(result['status'], expected)
            saved = json.loads((Path(result['session_directory'])/'session.json').read_text())
            self.assertEqual(saved['status'], expected)
            self.assertTrue(saved['image'].startswith('critic-interactive-'))
            if expected != 'ERROR':
                run = Path(result['run_directory'])
                self.assertEqual(json.loads((run/'spec.json').read_text())['fields'][0]['name'], 'title')
                self.assertTrue((run/'attempts/0/response.json').is_file())
                self.assertEqual(result['stop_reason'], 'all_checks_passed' if expected == 'LOLOS' else 'max_revisions')
                if expected == 'LOLOS':
                    self.assertTrue((run/'final_controller.php').is_file())


class BasePreparationTests(unittest.TestCase):
    def test_start_build_only_chmods_copied_files_and_keeps_the_contract(self):
        from critic_agent import typed_resources
        from critic_agent.interactive import build_resource
        from critic_agent.spec_input import load_user_specs
        render = typed_resources.render_resource
        for spec in load_user_specs(TWO_TABLES_INPUT):  # one legacy spec, one typed spec
            with self.subTest(table=spec['resource']), temporary_directory() as tmp:
                def execute(command, **kwargs):
                    data = {'Id': 'sha256:'+'a'*64, 'Config': {'Entrypoint': ['php', '/opt/critic-entrypoint.php']}}
                    return subprocess.CompletedProcess(command, 0, json.dumps(data).encode(), b'')

                folder = build_resource(spec, Path(tmp), execute=execute)
                result = json.loads((folder/'build_result.json').read_text())
                dockerfile = (folder/'context'/'Dockerfile').read_text()
                self.assertEqual(result['status'], 'BUILT')
                self.assertEqual(result['contract_sha256'], typed_resources.resource_contract(spec)['contract_sha256'])
                self.assertNotIn('a+rX /opt/harness ', dockerfile)
                for line in dockerfile.splitlines():
                    if line.startswith('COPY '):  # every copied path is still made readable
                        self.assertIn(' '+line.split()[-1].rstrip('/'), dockerfile.split('RUN chmod', 1)[1])
        self.assertIs(typed_resources.render_resource, render)

    def test_existing_base_is_reused_and_missing_base_gets_owned_tag(self):
        from critic_agent.interactive import prepare_base
        for exists in (True, False):
            with self.subTest(exists=exists), temporary_directory() as tmp:
                commands = []

                def execute(command, **kwargs):
                    commands.append(command)
                    status = 0 if exists or command[1] == 'build' else 1
                    return subprocess.CompletedProcess(command, status, b'output', b'detail')

                with patch('critic_agent.interactive.bounded_run', side_effect=execute):
                    image = prepare_base(Path(tmp), timeout=600, write=lambda text: None)
                records = [json.loads(path.read_text()) for path in Path(tmp).glob('*.json')]
                self.assertEqual(records[0]['timeout_seconds'], 600)
                if exists:
                    self.assertEqual(image, 'critic-laravel:dev')
                    self.assertEqual(len(commands), 1)
                else:
                    self.assertTrue(image.startswith('critic-interactive-base-'))
                    self.assertEqual(commands[-1][1:4], ['build', '--tag', image])
                    self.assertTrue((Path(tmp)/'base-build.stdout.log').is_file())

    def test_failed_and_timed_out_base_builds_preserve_command_output(self):
        from critic_agent.interactive import prepare_base
        from critic_agent.sandbox import SandboxError
        for timeout in (False, True):
            with self.subTest(timeout=timeout), temporary_directory() as tmp:
                def execute(command, **kwargs):
                    if command[1] == 'build' and timeout:
                        raise subprocess.TimeoutExpired(command, 600, output=b'partial', stderr=b'timeout detail')
                    return subprocess.CompletedProcess(command, 1, b'partial', b'failed')

                with patch('critic_agent.interactive.bounded_run', side_effect=execute):
                    with self.assertRaises((SandboxError, subprocess.TimeoutExpired)):
                        prepare_base(Path(tmp), timeout=600, write=lambda text: None)
                self.assertEqual((Path(tmp)/'base-build.stdout.log').read_bytes(), b'partial')
                record = json.loads((Path(tmp)/'base-build.json').read_text())
                self.assertTrue('error' in record or record['exit_code'] == 1)

    def test_mysql_layer_builds_on_session_base_with_owned_tag(self):
        from critic_agent.interactive import prepare_mysql
        from critic_agent.sandbox import SandboxError
        for status in (0, 1):
            with self.subTest(status=status), temporary_directory() as tmp:
                commands = []

                def execute(command, **kwargs):
                    commands.append(command)
                    return subprocess.CompletedProcess(command, status, b'output', b'detail')

                with patch('critic_agent.interactive.bounded_run', side_effect=execute):
                    if status:
                        with self.assertRaises(SandboxError):
                            prepare_mysql(Path(tmp), 'base:dev', timeout=600, write=lambda text: None)
                        continue
                    image = prepare_mysql(Path(tmp), 'base:dev', timeout=600, write=lambda text: None)
                self.assertTrue(image.startswith('critic-interactive-mysql-'))
                self.assertEqual(commands[0][:6], ['docker', 'build', '--tag', image, '--build-arg', 'BASE_IMAGE=base:dev'])
                self.assertEqual(Path(commands[0][-1]).name, 'mysql')

    def test_mysql_dockerfile_keeps_base_entrypoint_and_marks_database(self):
        # build_resource rejects bases whose entrypoint differs; the MySQL layer must inherit it.
        dockerfile = (Path(__file__).resolve().parents[1]/'harness'/'mysql'/'Dockerfile').read_text(encoding='utf-8')
        self.assertNotIn('ENTRYPOINT', dockerfile)
        self.assertIn('LABEL org.critic.database="mysql"', dockerfile)
        self.assertIn('USER 10001:10001', dockerfile.splitlines()[-1])


if __name__ == '__main__':
    unittest.main()
