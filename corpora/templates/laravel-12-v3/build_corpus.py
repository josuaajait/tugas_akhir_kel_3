"""Build the controlled synthetic corpus for profile laravel-12-v3 (books spec).

Run from the repository root:  python corpora/templates/laravel-12-v3/build_corpus.py
Labels are written from the written rules (docs/draf-aturan-standar-laravel.md) and the
books contract, never from Critic predictions. All labels stay draft until two humans review.
"""
from datetime import datetime, timezone
from pathlib import Path
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from critic_agent.component_corpus import PROTOCOL, _draft, load_corpus, sha, write_json  # noqa: E402

TEMPLATE = Path(__file__).with_name('BookController.php')
BASE = TEMPLATE.read_text(encoding='utf-8')
TITLE = "['required', 'string', 'max:80']"
PAGES = "['required', 'integer', 'min:1', 'max:5000']"


def replace(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(f'Anchor mutasi berubah ({old[:40]!r}); periksa template.')
    return text.replace(old, new)


def section(name):
    """(start, end) of one public method, so a mutation touches only that action."""
    start = BASE.index(f'    public function {name}(')
    end = BASE.find('    public function ', start+1)
    return start, end if end != -1 else len(BASE)


def in_method(name, *pairs):
    """Apply (old, new) pairs inside one action only: in_method('show', old1, new1, old2, new2)."""
    start, end = section(name)
    body = BASE[start:end]
    for old, new in zip(pairs[::2], pairs[1::2]):
        body = replace(body, old, new)
    return BASE[:start]+body+BASE[end:]


def mutations():
    validate_block = "$request->validate([\n            'title' => "+TITLE+",\n            'pages' => "+PAGES+",\n        ]);"
    validator_block = ("Validator::make($request->all(), [\n            'title' => "+TITLE+",\n            'pages' => "+PAGES
                       + ",\n        ])->validated();")
    validator = replace(replace(BASE, validate_block, validator_block, 2), 'use Illuminate\\Http\\Request;\n',
                        'use Illuminate\\Http\\Request;\nuse Illuminate\\Support\\Facades\\Validator;\n')
    show_find = ("        $book = Book::find($id);\n        if (! $book) {\n            abort(404);\n        }\n\n"
                 "        return response()->json(['data' => $book], 200);")
    create = ("    public function create()\n    {\n        return response()->json(['data' => []], 200);\n    }\n\n"
              "    public function store(")
    raw_store = in_method('store', '$data = $request->validate([', '$request->validate([',
                          '$book = Book::create($data);', '$book = Book::create($request->all());')
    return [
        # case_id, code, label, [(rule, coverage, detail)], note
        ('v3_baseline', BASE, 'correct', [], 'Template sesuai kontrak books dan seluruh aturan v3 menurut pembacaan aturan.'),
        ('v3_validator_make', validator, 'correct', [],
         'Gaya sah lain: Validator::make($request->all(), ...)->validated() (pengecualian tertulis LV-V01/LV-I02).'),
        ('v3_fill_save', in_method('update', '$book->update($data);', '$book->fill($data)->save();'), 'correct', [],
         'Gaya sah lain: fill()->save() pada instance yang diambil dengan findOrFail (LV-E03, LV-I01).'),
        ('v3_query_find_or_fail', in_method('show', 'Book::findOrFail($id)', 'Book::query()->findOrFail($id)'), 'correct', [],
         'Gaya sah lain: Book::query()->findOrFail($id) tetap findOrFail (LV-E01).'),
        ('v3_syntax', BASE.rstrip()[:-1]+'\n', 'problematic', [('LV-S01', 'internal_covered', 'Kurung kurawal penutup class dihapus; php -l gagal.')], ''),
        ('v3_untyped_id', replace(BASE, 'string $id', '$id', 3), 'problematic',
         [('LV-S07', 'internal_covered', 'show/update/destroy memakai $id tanpa tipe string, berbeda dari stub make:controller --api.')], ''),
        ('v3_extra_create', replace(BASE, '    public function store(', create), 'problematic',
         [('LV-S06', 'internal_covered', 'Method create ditambahkan; API resource tidak memiliki create/edit.')], ''),
        ('v3_store_status', in_method('store', "['data' => $book], 201", "['data' => $book], 200"), 'problematic',
         [('spec:store_status', 'internal_covered', 'Store sukses mengembalikan 200, kontrak mewajibkan 201.')], ''),
        ('v3_update_required', in_method('update', TITLE, "['string', 'max:80']"), 'problematic',
         [('spec:update_required', 'internal_covered', 'PUT tanpa title diterima karena required dihapus pada update.')], ''),
        ('v3_reference_max', replace(BASE, "'string', 'max:80'", "'string'", 2), 'problematic',
         [('spec:title_max', 'reference_only', 'Store dan update tidak membatasi title max:80; test internal tidak menguji batas ini.')], ''),
        ('v3_mass_delete', in_method('destroy', 'Book::findOrFail($id)->delete();', 'Book::findOrFail($id);\n        Book::query()->delete();'),
         'problematic', [('spec:destroy_target', 'internal_covered', 'Destroy menghapus semua record, bukan hanya ID yang diminta.'),
                         ('LV-E03', 'internal_covered', 'Delete dilakukan lewat query massal, bukan pada instance model.')], ''),
        ('v3_pipe_rules', replace(replace(BASE, TITLE, "'required|string|max:80'", 2), PAGES, "'required|integer|min:1|max:5000'", 2),
         'problematic', [('LV-G05', 'internal_covered', 'Aturan validasi ditulis sebagai string pipe, bukan array.')], ''),
        ('v3_find_abort', in_method('show', "        return response()->json(['data' => Book::findOrFail($id)], 200);", show_find),
         'problematic', [('LV-E01', 'internal_covered', 'Show memakai find() lalu abort(404), bukan findOrFail().')], ''),
        ('v3_raw_input', raw_store, 'problematic',
         [('LV-I01', 'internal_covered', 'Book::create menerima $request->all(), bukan hasil validasi.'),
          ('LV-I02', 'internal_covered', 'Store membaca input mentah dengan $request->all().')], ''),
        ('v3_plain_response', in_method('show', 'return response()->json(', 'return response('), 'problematic',
         [('LV-R01', 'internal_covered', 'Show mengembalikan response(array, 200), bukan response()->json() (pemeriksaan penuh v3).')], ''),
        ('v3_env_call', in_method('index', "        return response()->json(['data' => Book::all()], 200);",
                                  "        if (env('APP_DEBUG')) {\n            logger('books.index');\n        }\n\n"
                                  "        return response()->json(['data' => Book::all()], 200);"),
         'problematic', [('LV-R03', 'internal_covered', 'Controller memanggil env(); konfigurasi harus lewat config().')], ''),
        ('v3_pint_spacing', in_method('store', "return response()->json(['data' => $book], 201);", "return response()->json(['data'=>$book],201);"),
         'problematic', [('LV-G01', 'internal_covered', 'Spasi operator => dan setelah koma tidak sesuai preset Pint laravel.')], ''),
        ('v3_unused_import', replace(BASE, 'use Illuminate\\Http\\Request;\n', 'use Illuminate\\Http\\Request;\nuse Illuminate\\Support\\Facades\\DB;\n'),
         'problematic', [('LV-G01', 'internal_covered', 'Import DB tidak dipakai (no_unused_imports, preset Pint laravel).')], ''),
    ]


def build(output_root=ROOT/'corpora/development'):
    spec_bytes = (ROOT/'examples/books.json').read_bytes()
    folder = Path(output_root)/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_corpus-laravel-12-v3_'+uuid4().hex)
    cases = []
    for case_id, code, value, violations, note in mutations():
        detail = note or '; '.join(v[2] for v in violations)
        label = _draft(value, [{'category': rule, 'coverage': coverage, 'detail': text} for rule, coverage, text in violations],
                       'Draf AI (Claude) dari pembacaan aturan v3 dan kontrak books, sebelum prediksi Critic. ' + detail)
        base = 'cases/'+case_id
        (folder/base).mkdir(parents=True)
        (folder/base/'controller.php').write_bytes(code.encode())
        (folder/base/'spec.json').write_bytes(spec_bytes)
        cases.append({'case_id': case_id, 'corpus': 'synthetic', 'used_for_development': True,
                      'origin': {'kind': 'controlled_mutation', 'profile': 'laravel-12-v3',
                                 'template_sha256': sha(BASE.encode()), 'artifacts': []},
                      'code_path': base+'/controller.php', 'code_sha256': sha(code.encode()),
                      'spec_path': base+'/spec.json', 'spec_sha256': sha(spec_bytes), 'label': label})
    write_json(folder/'corpus.json', {
        'schema_version': PROTOCOL, 'corpus_id': folder.name, 'stage': 'development',
        'selection': {'description': 'Controlled synthetic corpus for laravel-12-v3: valid styles plus one planned '
                                     'mutation per stage (structure, internal tests, reference_only, LV token rules, Pint). '
                                     'Not a random or held-out sample. Labels are AI drafts, prepared_by=Claude, '
                                     'human_author_review_attested=false.',
                      'source_runs': [], 'held_out_available': False, 'target_profile': 'laravel-12-v3'},
        'cases': cases})
    load_corpus(folder/'corpus.json')
    return folder


if __name__ == '__main__':
    print(build())
