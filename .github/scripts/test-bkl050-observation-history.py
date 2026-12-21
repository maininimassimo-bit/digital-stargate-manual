"""Offline checks for BKL-050 workflow log extraction and aggregation."""
import json
import runpy
import unittest
from pathlib import Path

history = runpy.run_path(str(Path(__file__).with_name('bkl050-observation-history.py')))


def fixture():
    return [dict(route=route, elapsed_ms=30, sample_at='2026-12-20T09:00:00+00:00',
                 final_url=history['BASE']+route.lstrip('/'), status=200, ok=True,
                 html=True, content_marker=True, canonical_match=True, page_match=True,
                 heading=True, complete=True, hsts=True, csp_header=False, referrer_header=False)
            for route in history['ROUTES']]


def log(rows):
    report = json.dumps(dict(scope='Public static HTML GET, test', rows=rows), indent=2)
    return '\n'.join('compare\tUNKNOWN STEP\t2026-12-20T09:00:00Z '+line for line in report.splitlines())


class History(unittest.TestCase):
    def test_extract(self):
        rows = fixture()
        self.assertEqual(history['extract'](log(rows)), rows)
        for bad in ['', log(rows)[:-1], log(rows)+'\n'+log(rows), log(rows[:-1]),
                    log(rows[::-1]), log(rows[:3]+[rows[0]])]:
            with self.assertRaises(ValueError):
                history['extract'](bad)

    def test_invalid_sample(self):
        for key, value in [('status', 404), ('ok', False), ('elapsed_ms', -1), ('elapsed_ms', True),
                           ('heading', False), ('page_match', False), ('complete', False),
                           ('final_url', 'https://example.org'), ('sample_at', 'invalid'), ('hsts', None)]:
            rows = fixture()
            rows[1][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                history['extract'](log(rows))

    def test_feeds(self):
        def encode(rows):
            return '\n'.join('compare\tUNKNOWN STEP\t2026-12-21T07:00:00Z BKL050_JSON_GET ' +
                             json.dumps(row) for row in rows)

        rows = [dict(path=p, utc='2026-12-21T07:00:00.123Z', status=200, outcome='ok', elapsed_ms=2)
                for p in history['FEEDS']]
        extract = history['extract_feeds']
        combined = encode(rows)+'\n'+log(fixture())
        self.assertEqual(extract(combined), rows)
        self.assertEqual(history['extract'](combined), fixture())
        for bad in ['', encode(rows[:-1]), encode(rows[::-1]), encode(rows+rows),
                    encode(rows).replace('compare\t', 'unrelated\t'), encode(rows)[:-1]]:
            with self.assertRaises(ValueError):
                extract(bad)
        for key, value in [('status', 503), ('status', 200.0), ('outcome', 'invalid_json'),
                           ('utc', '2026-12-21T07:00:00.123'), ('utc', '2026-13-21T07:00:00.123Z'),
                           ('elapsed_ms', -1), ('elapsed_ms', True), ('path', 'other')]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                extract(encode([rows[0], dict(rows[1], **{key: value}), rows[2]]))
        result = history['summary']([dict(sample_at='2026-12-21T07:00:00+00:00', elapsed_ms=2)], html=False)
        self.assertNotIn('headers', result)
        self.assertIsNone(result['longest_gap_s'])

    def test_summary(self):
        rows = [dict(fixture()[0], sample_at=f'2026-12-20T09:{i:02d}:00+00:00', elapsed_ms=i)
                for i in [*range(19), 30]]
        result = history['summary'](rows[::-1])
        self.assertEqual((result['median_ms'], result['p95_ms'], result['max_ms']), (9.5, 18, 30))
        self.assertEqual(result['longest_gap_s'], 720)
        self.assertEqual(result['headers']['hsts'], 20)
        with self.assertRaises(ValueError):
            history['summary'](rows+rows)


if __name__ == '__main__':
    unittest.main()
