"""Exercise omissions and contradictions without changing any source file."""
import json
from pathlib import Path
import runpy
import unittest

from pypdf import PdfReader

audit = runpy.run_path(str(Path(__file__).with_name('audit-bkl050-pdf-equivalence.py')))


class Attribution(unittest.TestCase):
    def test_august_manifest_provenance(self):
        relative = Path('2026/08/2026-08-31_2026-09-01')
        folder = Path('data/sessions') / relative
        metrics = json.loads((folder / 'normalized/session-metrics.json').read_bytes())
        expected = metrics['nina']['acquisition_scope']['manifest_sha256']
        raw = (folder / 'manifest.json').read_bytes()
        match = audit['matches_acquisition_manifest']
        historical = 'fd50fd530535b7fe8c1218588572ac1d9c5649c0971500b1d0b877b836349052'
        self.assertEqual(expected, '6fb820563f9d41076f91a6136582adb24d2522759642d72f32b3ef5d6142c6d0')
        self.assertTrue(match(relative, raw, expected))
        self.assertTrue(match(relative, raw, historical))
        self.assertFalse(match(relative, raw + b' ', historical))
        self.assertFalse(match(relative, raw + b' ', expected))
        self.assertFalse(match(relative, raw, '0' * 64))
        self.assertFalse(match(Path('another'), raw, historical))

    def test_wrapped_profile(self):
        parse = audit['profile_value']
        body = 'Profili PHD2 ABC DEF\nGHI,\nJKL\n\fKPI Valore\nMNO\nCampioni guida validi 4'
        expected = 'ABC DEFGHI, JKLMNO'
        self.assertEqual(parse(body, expected), expected)
        for bad in (body.replace('DEF', 'XYZ'), body.replace('ABC DEF', 'ABCDEF'),
                    body.replace('\f', ''), body + '\n' + body):
            self.assertIsNone(parse(bad, expected))
        self.assertIsNone(parse(body, 'ABC DEF'))

    def test_in_memory_mutations(self):
        root = Path('docs/session-reports')
        pdf = sorted(root.rglob('*.pdf'))[0]
        relative = pdf.parent.relative_to(root)
        folder = Path('data/sessions') / relative
        metrics = json.loads((folder / 'normalized/session-metrics.json').read_text(encoding='utf-8-sig'))
        manifest = (folder / 'manifest.json').read_bytes()
        md = (pdf.parent / 'report-sessione.md').read_text(encoding='utf-8')
        text = audit['normalize'](' '.join(p.extract_text() for p in PdfReader(pdf).pages))
        scope = metrics['nina']['acquisition_scope']
        methods = audit['method_checks']
        self.assertTrue(all(methods(text, md).values()))
        for token in audit['PDF_NOTES']:
            self.assertFalse(methods(text.replace(token, ''), md)['pdf_method_notes'])
        for token in audit['MARKDOWN_NOTES']:
            self.assertFalse(methods(text, md.replace(token, ''))['markdown_method_notes'])
        for token in ('STAR_SATURATED', 'non costituisce Safety Authority', 'informativo'):
            self.assertFalse(methods(text.replace(token, 'BAD'), md)['pdf_method_notes'])
            self.assertFalse(methods(text, md.replace(token, 'BAD'))['markdown_method_notes'])
        self.assertFalse(methods(text + ' Nota: extra', md)['pdf_method_notes'])
        self.assertFalse(methods(text, md + '\\n## Note metodologiche')['markdown_method_notes'])

        def check(a=text, b=md, raw=manifest):
            return audit['scope_checks'](a, b, metrics, raw, relative)

        self.assertTrue(all(check().values()))
        self.assertFalse(check(raw=manifest + b' ')['manifest_match'])
        self.assertFalse(check(a=text.split('Attribuzione temporale')[0])['scope_dates_match'])
        for key, token in [
            ('scope_method_match', scope['method_version']),
            ('scope_dates_match', scope['timezone_id']),
            ('scope_dates_match', scope['start_local']),
            ('scope_dates_match', scope['end_local']),
            ('scope_exclusions_match', 'Avvii LIGHT esterni esclusi:'),
        ]:
            with self.subTest(token=token):
                self.assertFalse(check(a=text.replace(token, 'BAD'))[key])
                self.assertFalse(check(b=md.replace(token, 'BAD'))[key])
        self.assertFalse(check(a=text.replace('RAW conservati.', ''))['retention_wording_match'])
        self.assertFalse(check(b=md.replace('Log originali conservati.', ''))['retention_wording_match'])


if __name__ == '__main__':
    unittest.main()
