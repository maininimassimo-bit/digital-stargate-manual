"""Exercise omissions and contradictions without changing any source file."""
import json
from pathlib import Path
import runpy
import unittest

from pypdf import PdfReader

audit = runpy.run_path(str(Path(__file__).with_name('audit-bkl050-pdf-equivalence.py')))


class Attribution(unittest.TestCase):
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
