"""Offline checks for the public-document comparison. No network or original edits."""
import runpy
import unittest
from hashlib import sha256
from pathlib import Path

audit = runpy.run_path(str(Path(__file__).with_name('audit-bkl050-published-pairs.py')))
rows, routes = audit['read_inventory']()
compare = audit['compare']


class PublishedPairs(unittest.TestCase):
    def test_pdf(self):
        row = next(r for r in rows if r['route'].endswith('.pdf'))
        content = (Path('docs') / row['route']).read_bytes()
        for code, mime, body in [(302, 'application/pdf', content),
                                 (200, 'text/html', content),
                                 (200, 'application/pdf', content + b'x')]:
            self.assertNotEqual(compare(row, routes, code, mime, body), 'ok')
        self.assertEqual(compare(row, routes, 200, 'application/pdf', content), 'ok')
        self.assertEqual(compare(dict(row, expected='0'*64), routes, 200, 'application/pdf', content),
                         'reviewed content changed')

    def test_article(self):
        route = next(iter(routes))
        html = b'<nav>menu</nav><article><h1>Title</h1><p><a href="x">text</a></p></article>'
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as work:
            page = Path(work) / 'index.html'
            page.write_bytes(html)
            builder = audit['builder']
            _, article = builder['extract'](page, builder['BASE'] + route, routes[route])
        row = dict(route=route, expected=sha256(article.encode()).hexdigest())
        for body, result in [(html.replace(b'menu', b'other'), 'ok'),
                             (html.replace(b'text', b'edit'), 'reviewed content changed'),
                             (html.replace(b'"x"', b'"y"'), 'reviewed content changed')]:
            self.assertEqual(compare(row, routes, 200, 'text/html; charset=UTF-8', body), result)


if __name__ == '__main__':
    unittest.main()
