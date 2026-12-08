"""Build the controlled synthetic corpus for profile laravel-12-v4 (books spec).

Run from the repository root:  python corpora/templates/laravel-12-v4/build_corpus.py
Reuses the v3 mutation code unchanged and relabels it with rubric v4.1 (only wajib rules and the
spec contract make a controller problematic; saran rules and Pint do not), then adds mutations for
wajib rules the v3 corpus did not exercise. Labels come from the rubric text and the books contract,
never from Critic predictions, and stay draft until two humans review.
"""
from datetime import datetime, timezone
import importlib.util
from pathlib import Path
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from critic_agent.component_corpus import PROTOCOL, _draft, load_corpus, sha, write_json  # noqa: E402

_spec = importlib.util.spec_from_file_location('v3_corpus', ROOT/'corpora/templates/laravel-12-v3/build_corpus.py')
v3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v3)
BASE, TITLE, PAGES, replace, in_method = v3.BASE, v3.TITLE, v3.PAGES, v3.replace, v3.in_method

SARAN = 'Pelanggaran ini berstatus saran di rubrik v4.1, sehingga tidak membuat controller bermasalah.'
# v3 case -> (v4 label, wajib/spec violations kept, note). Violations of saran rules are dropped from the label.
RELABEL = {
    'v3_baseline': ('correct', [], ''), 'v3_validator_make': ('correct', [], ''),
    'v3_fill_save': ('correct', [], ''), 'v3_query_find_or_fail': ('correct', [], ''),
    'v3_syntax': ('problematic', ['LV-S01'], ''),
    'v3_untyped_id': ('correct', [], 'LV-S07 (signature tanpa string). '+SARAN),
    'v3_extra_create': ('correct', [], 'LV-S06 (method create). '+SARAN),
    'v3_store_status': ('problematic', ['spec:store_status'], ''),
    'v3_update_required': ('problematic', ['spec:update_required'], ''),
    'v3_reference_max': ('problematic', ['spec:title_max'], ''),
    'v3_mass_delete': ('problematic', ['spec:destroy_target'], 'LV-E03 juga dilanggar, tetapi berstatus saran.'),
    'v3_pipe_rules': ('correct', [], 'LV-G05 (string pipe). '+SARAN),
    'v3_find_abort': ('correct', [], 'LV-E01 (find + abort). '+SARAN),
    'v3_raw_input': ('correct', [], 'LV-I01/LV-I02 ($request->all() setelah validasi berjalan). '+SARAN
                     + ' Validasi tetap berjalan sebelum simpan, jadi LV-V01 inti patuh.'),
    'v3_plain_response': ('correct', [], 'LV-R01 (response(array)). '+SARAN+' Laravel tetap mengirim JSON.'),
    'v3_env_call': ('problematic', ['LV-R03'], ''),
    'v3_pint_spacing': ('correct', [], 'LV-G01 (Pint). '+SARAN),
    'v3_unused_import': ('correct', [], 'LV-G01 (Pint). '+SARAN),
}


def new_mutations():
    store_validate = ("$data = $request->validate([\n            'title' => "+TITLE+",\n            'pages' => "+PAGES
                      + ",\n        ]);\n        $book = Book::create($data);")
    not_run = ("Validator::make($request->all(), [\n            'title' => "+TITLE+",\n            'pages' => "+PAGES
               + ",\n        ]);\n        $book = Book::create($request->all());")
    unused_validator = replace(in_method('store', store_validate, not_run), 'use Illuminate\\Http\\Request;\n',
                               'use Illuminate\\Http\\Request;\nuse Illuminate\\Support\\Facades\\Validator;\n')
    return [
        ('v4_debug_dump', in_method('store', '        $book = Book::create($data);',
                                    "        if ($request->boolean('debug')) {\n            dump($data);\n        }\n"
                                    '        $book = Book::create($data);'),
         'problematic', [('LV-R02', 'internal_covered', 'dump() di store (cabang debug yang tidak dilewati test perilaku).')], ''),
        ('v4_private_show', replace(BASE, '    public function show(', '    private function show('),
         'problematic', [('LV-S05', 'internal_covered', 'Action show private; Laravel hanya me-route method public (bagian public, wajib).')], ''),
        ('v4_missing_rule', in_method('store', "            'pages' => "+PAGES+",\n", ''),
         'problematic', [('LV-V02', 'internal_covered', 'Aturan validasi store tidak memuat field pages.'),
                         ('spec:store_pages', 'internal_covered', 'pages tidak ikut disimpan sehingga store gagal/tidak sesuai kontrak.')], ''),
        ('v4_validator_not_run', unused_validator, 'problematic',
         [('LV-V01', 'internal_covered', 'Validator::make dibuat tetapi tidak dijalankan; input mentah disimpan (bagian inti, K-4).'),
          ('spec:store_validation', 'internal_covered', 'Payload invalid tidak ditolak 422.')], ''),
        ('v4_wrong_class', replace(BASE, 'class BookController ', 'class BooksController '),
         'problematic', [('LV-S03', 'internal_covered', 'Nama class BooksController, spesifikasi meminta BookController.')], ''),
    ]


def cases():
    for case_id, code, _label, violations, _note in v3.mutations():
        label, keep, note = RELABEL[case_id]
        kept = [v for v in violations if v[0] in keep]
        assert len(kept) == len(keep), case_id
        yield 'v4_'+case_id[3:], code, label, kept, note
    yield from new_mutations()


def build(output_root=ROOT/'corpora/development'):
    spec_bytes = (ROOT/'examples/books.json').read_bytes()
    folder = Path(output_root)/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_corpus-laravel-12-v4_'+uuid4().hex)
    rows = []
    for case_id, code, value, violations, note in cases():
        detail = '; '.join(v[2] for v in violations) + (' ' if violations and note else '') + note
        label = _draft(value, [{'category': rule, 'coverage': coverage, 'detail': text} for rule, coverage, text in violations],
                       'Draf AI (Claude) dari rubrik v4.1 dan kontrak books, sebelum prediksi Critic. ' + detail)
        base = 'cases/'+case_id
        (folder/base).mkdir(parents=True)
        (folder/base/'controller.php').write_bytes(code.encode())
        (folder/base/'spec.json').write_bytes(spec_bytes)
        rows.append({'case_id': case_id, 'corpus': 'synthetic', 'used_for_development': True,
                     'origin': {'kind': 'controlled_mutation', 'profile': 'laravel-12-v4',
                                'template_sha256': sha(BASE.encode()), 'artifacts': []},
                     'code_path': base+'/controller.php', 'code_sha256': sha(code.encode()),
                     'spec_path': base+'/spec.json', 'spec_sha256': sha(spec_bytes), 'label': label})
    write_json(folder/'corpus.json', {
        'schema_version': PROTOCOL, 'corpus_id': folder.name, 'stage': 'development',
        'selection': {'description': 'Controlled synthetic corpus for laravel-12-v4: the 18 v3 mutations relabelled with '
                                     'rubric v4.1 (saran rules and Pint no longer make a controller problematic) plus 5 '
                                     'mutations of wajib rules (R02, S05 public, V02, V01 inti, S03). Not a random or '
                                     'held-out sample. Labels are AI drafts, prepared_by=Claude, '
                                     'human_author_review_attested=false.',
                      'source_runs': [], 'held_out_available': False, 'target_profile': 'laravel-12-v4'},
        'cases': rows})
    load_corpus(folder/'corpus.json')
    return folder


if __name__ == '__main__':
    print(build())
