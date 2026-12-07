import unittest

from critic_agent.code_report import locate, render_attempt

CODE = """<?php

class BookController extends Controller
{
    public function show(string $id)
    {
        $book = Book::find($id);
        return response()->json(['data' => $book]);
    }

    public function destroy(string $id)
    {
        $book = Book::find($id);
    }
}
"""

E01 = 'Load the record with Model::findOrFail($id).'


class CodeReportTests(unittest.TestCase):
    def test_locate_uses_line_then_method_then_pint_diff(self):
        lines = CODE.splitlines()
        self.assertEqual(locate({'location': {'line': 7}}, lines), [7])
        self.assertEqual(locate({'location': {'method': 'destroy'}}, lines), [11])
        self.assertEqual(locate({'location': {'class': 'BookController'}}, lines), [])
        diff = '--- a\n+++ b\n@@ -6,3 +6,4 @@\n         $book = Book::find($id);\n-        return x;\n+\n+        return x;\n'
        self.assertEqual(locate({'location': {'pint_rule': 'r'}, 'evidence': diff}, lines), [7])
        self.assertEqual(locate({'location': {'line': 99}}, lines), [])

    def test_findings_are_printed_under_their_lines_and_repeats_are_shortened(self):
        entry = {'dynamic_status': 'FAILED_INTERNAL', 'style_status': 'FAILED_STYLE',
                 'dynamic': {'summary': {'passed': 13, 'total': 14}},
                 'findings': [
                     {'source': 'laravel', 'check': 'LV-E01', 'location': {'method': 'show', 'line': 7},
                      'explanation': E01, 'evidence': 'find'},
                     {'source': 'laravel', 'check': 'LV-E01', 'location': {'method': 'destroy', 'line': 13},
                      'explanation': E01, 'evidence': 'find'},
                     {'source': 'dynamic', 'location': {'method': 'destroy'},
                      'explanation': 'Pemeriksaan perilaku destroy gagal pada test_destroy.',
                      'evidence': 'Expected response status code [204] but received 200.'},
                     {'source': 'laravel', 'check': 'LV-G01',
                      'location': {'class': 'BookController', 'pint_rule': 'blank_line_before_statement'},
                      'explanation': 'Pint', 'evidence': '@@ -8,1 +8,2 @@\n-        return x;\n+\n+        return x;'},
                     {'source': 'dynamic', 'location': {'test': 'test_index_lists'},
                      'explanation': 'Pemeriksaan perilaku controller gagal.', 'evidence': 'failed'},
                 ]}
        text = render_attempt('Revisi 1', entry, CODE)
        lines = text.splitlines()
        self.assertIn('Revisi 1 — hasil Qwen: test internal 13/14 lulus, Pint tidak sesuai, 5 temuan', lines[0])
        index = next(i for i, line in enumerate(lines) if '7 |         $book = Book::find($id);' in line)
        self.assertTrue(lines[index].startswith(' >'))
        self.assertIn(f'[LV-E01] {E01}', lines[index+1])
        self.assertIn('[LV-E01] sama seperti baris 7', text)
        self.assertIn('bukti: Expected response status code [204] but received 200.', text)
        self.assertIn('format baris ini tidak sesuai Laravel Pint', text)
        self.assertIn('Laravel Pint akan mengubah format (1 aturan): blank_line_before_statement — baris 8', text)
        self.assertIn('Temuan untuk controller secara umum:', text)
        self.assertIn('(test_index_lists)', text)

    def test_passing_attempt_and_missing_code(self):
        passed = render_attempt('Percobaan awal', {'dynamic_status': 'PASSED_INTERNAL', 'findings': [],
                                                   'dynamic': {'summary': {'passed': 14, 'total': 14}}}, CODE)
        self.assertIn('14/14 lulus', passed)
        self.assertIn('✓ Tidak ada temuan', passed)
        missing = render_attempt('Revisi 2', {'dynamic_status': 'skipped', 'findings': [
            {'source': 'format', 'location': {'response': 'model'}, 'explanation': 'Tidak ada blok PHP.',
             'evidence': 'teks'}]}, None)
        self.assertIn('Qwen tidak menghasilkan satu blok kode PHP', missing)
        self.assertIn('[FORMAT] Tidak ada blok PHP.', missing)


if __name__ == '__main__':
    unittest.main()
