"""Synthetic preflight boundaries. No network or edits."""
import runpy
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
        self.raw = dict(revision='a', exact_match=True, tracked_raw=1)
        self.live = dict.fromkeys(audit['PROJECTIONS'], True)

    def report(self):
        return evaluate('a', self.plan, self.raw, self.live)

    def test_separate_findings(self):
        self.assertEqual(self.report()['findings'], [])
        self.items[1]['status'] = 'planned'
        self.assertEqual(self.report()['open_items'], {'new': 'planned'})
        self.items[1]['status'] = 'active'
        self.raw['exact_match'] = False
        self.live['roadmap'] = False
        self.assertEqual(self.report()['findings'],
                         ['open_roadmap_dependencies', 'raw_integrity', 'published_projection'])

    def test_invalid_inventory(self):
        for item in [dict(id='new', status='unexpected'), self.items[0]]:
            self.items[1] = item
            with self.assertRaises(ValueError):
                self.report()

    def test_missing_evidence(self):
        with self.assertRaises(ValueError):
            evaluate('b', self.plan, self.raw, self.live)
        self.live.pop('roadmap')
        with self.assertRaises(ValueError):
            self.report()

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
