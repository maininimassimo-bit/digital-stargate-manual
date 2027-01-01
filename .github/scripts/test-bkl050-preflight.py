"""Synthetic preflight boundaries. No network or edits."""
import json
import runpy
import shutil
from contextlib import chdir
from tempfile import TemporaryDirectory
import unittest
from pathlib import Path
from types import SimpleNamespace

audit = runpy.run_path(str(Path(__file__).with_name('audit-bkl050-preflight.py')))
evaluate = audit['evaluate']
compare = audit['compare']


class Preflight(unittest.TestCase):
    def setUp(self):
        self.items = [{'id': 'BKL-050', 'status': 'active'}, {'id': 'new', 'status': 'completed'}]
        self.plan = {'waves': [{'items': self.items}], 'summary': {'total': 2}}
        self.catalog = {'sessions': [{'sessionId': 'one'}]}
        self.record = dict(sessionId='one', state='VERIFIED', fileCount=2, verifiedFileCount=2)
        self.transfer = {'records': [self.record]}
        self.raw = dict(revision='a', exact_match=True, tracked_raw=1, manifest_scope_drift_sessions=0)
        self.pdf = dict(path='a.pdf', title=True, language=True, struct_tree=True, marked=True,
                        pages=2, pages_with_extractable_text=2, public=dict(matched=True, outcome='ok'))
        self.documents = ([self.pdf], {'a.pdf'})
        self.weather = dict(omitted=[], awaiting_csv=[])
        self.live = dict.fromkeys(audit['PROJECTIONS'], True)

    def report(self):
        return evaluate('a', self.plan, self.raw, self.live, self.catalog, self.transfer, self.documents, self.weather)

    def test_weather_gaps_independent_of_publication(self):
        for field in ('omitted', 'awaiting_csv'):
            self.weather[field] = ['20261215']
            self.assertEqual(self.report()['findings'], ['weather_source_gap'])
            self.weather[field] = []
        self.live[audit['WEATHER']] = False
        self.assertEqual(self.report()['findings'], ['published_projection'])

    def test_weather_replacement_summary_is_not_sample_evidence(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / 'data/allsky-night-weather'
            folder.mkdir(parents=True)
            project = audit['weather_projection']
            with self.assertRaises(ValueError):
                project(root)
            sample = dict(start='19:00', end='05:59', partial=False,
                          seconds=dict(Clear=39595, Cloudy=0, Overcast=0),
                          min=1, max=2, humidity=70, wind=3)
            (folder / '20261214.json').write_text(json.dumps(sample))
            for maximum in (None, 999, 2):
                if maximum:
                    (folder / '20261215.json').write_text(json.dumps(dict(sample, max=maximum)))
                data, review = project(root)
                self.assertEqual(review['awaiting_csv'], ['20261215'])
                self.assertEqual(review['omitted'], ['20261215'] if maximum == 999 else [])
                self.assertEqual('20261215' in json.loads(data)['nights'], maximum == 2)

    def test_separate_findings(self):
        self.assertEqual(self.report()['findings'], [])
        self.items[1]['status'] = 'planned'
        self.assertEqual(self.report()['open_items'], {'new': 'planned'})
        self.items[1]['status'] = 'active'
        self.raw['exact_match'] = False
        self.live['roadmap'] = False
        self.assertEqual(self.report()['findings'],
                         ['open_roadmap_dependencies', 'raw_integrity', 'published_projection'])

    def test_manifest_scope_independent_of_bytes(self):
        self.raw['manifest_scope_drift_sessions'] = 1
        self.assertEqual(self.report()['findings'], ['manifest_scope'])
        for invalid in [-1, True, None]:
            self.raw['manifest_scope_drift_sessions'] = invalid
            with self.assertRaises(ValueError):
                self.report()

    def test_document_coverage(self):
        self.pdf['public'] = dict(matched=False, outcome='wrong_mime')
        self.assertEqual(self.report()['findings'], ['pdf_publication'])
        self.pdf.update(struct_tree=False, pages_with_extractable_text=1)
        self.assertEqual(self.report()['findings'], ['pdf_publication', 'pdf_structure_review'])
        self.assertEqual(self.report()['documents']['structural_review']['a.pdf'],
                         ['struct_tree', 'review_page_text'])
        self.pdf['error_type'] = 'PdfReadError'
        self.assertEqual(self.report()['documents']['structural_review']['a.pdf'], ['unreadable'])

    def test_document_inventory(self):
        for docs in [([], set()), ([], {'a.pdf'}), ([self.pdf]*2, {'a.pdf'}), ([self.pdf], {'b.pdf'})]:
            self.documents = docs
            with self.assertRaises(ValueError):
                self.report()

    def test_invalid_inventory(self):
        for item in [dict(id='new', status='unexpected'), self.items[0]]:
            self.items[1] = item
            with self.assertRaises(ValueError):
                self.report()

    def test_missing_evidence(self):
        with self.assertRaises(ValueError):
            evaluate('b', self.plan, self.raw, self.live, self.catalog, self.transfer, self.documents, self.weather)
        self.live.pop('roadmap')
        with self.assertRaises(ValueError):
            self.report()

    def test_publication_is_not_verification(self):
        for state in ['INCOMPLETE', 'INVALID', 'UNAVAILABLE']:
            self.record.update(state=state, verifiedFileCount=0)
            report = self.report()
            self.assertEqual(report['findings'], ['session_packages'])
            self.assertEqual(report['packages']['pending'], {'one': state})
            self.assertEqual(report['packages']['verified'], 0)

    def test_receipt_inventory(self):
        for records in [[], [self.record, self.record], [dict(self.record, sessionId='other')],
                        [dict(self.record, state='unexpected')], [dict(self.record, verifiedFileCount=1)],
                        [dict(self.record, verifiedFileCount=True)], [dict(self.record, fileCount=0)]]:
            self.transfer['records'] = records
            with self.assertRaises(ValueError):
                self.report()

    def test_clean_checkout_and_stale_copy(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            module = Path('.github/scripts/session-package-transfer.mjs')
            (root / module).parent.mkdir(parents=True)
            shutil.copyfile(module, root / module)
            data = root / 'docs/data'
            data.mkdir(parents=True)
            catalog = dict(sessions=[dict(sessionId='2026-07-14_2026-07-15')])
            (data / 'scientific-session-catalog.json').write_text(json.dumps(catalog), encoding='utf8')
            output = data / 'session-package-transfer.json'
            with chdir(root):
                first = audit['transfer_bytes']()
                self.assertEqual(json.loads(first)['records'][0]['state'], 'UNAVAILABLE')
                self.assertFalse(output.exists())
                output.write_bytes(b'stale')
                self.assertEqual(audit['transfer_bytes'](), first)
                self.assertEqual(output.read_bytes(), b'stale')

    def test_public_json(self):
        r = SimpleNamespace(content=b'{"n":1}', headers={'Content-Type':'application/json'}, status_code=200)
        self.assertTrue(compare(r, b'{ "n": 1 }'))
        self.assertFalse(compare(r, b'{"n":true}'))
        r.status_code = 302
        self.assertFalse(compare(r, r.content))
        r.status_code = 200
        r.content = b'{"n":0,"n":1}'
        with self.assertRaises(ValueError):
            compare(r, b'{"n":1}')


if __name__ == '__main__':
    unittest.main()
