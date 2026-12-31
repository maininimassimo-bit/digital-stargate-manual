"""Offline checks for the public-document comparison. No network or original edits."""
import runpy
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

audit = runpy.run_path(str(Path(__file__).with_name('audit-bkl050-published-pairs.py')))
rows, routes = audit['read_inventory'](frozen=True)
compare = audit['compare']


class PublishedPairs(unittest.TestCase):
    @patch.object(Path, 'read_bytes', return_value=b'%PDF-fixture')
    def test_pdf(self, read_bytes):
        content = read_bytes.return_value
        row = dict(route='sample.pdf', expected=sha256(content).hexdigest())
        for code, mime, body in [(302, 'application/pdf', content),
                                 (200, 'text/html', content),
                                 (200, 'application/pdf', content + b'x')]:
            self.assertNotEqual(compare(row, routes, code, mime, body), 'ok')
        self.assertEqual(compare(row, routes, 200, 'application/pdf', content), 'ok')
        self.assertEqual(compare(dict(row, expected='0'*64), routes, 200, 'application/pdf', content),
                         'reviewed content changed')

    def test_build(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            pdf = root / 'sample.pdf'
            pdf.write_bytes(b'original')
            route = next(iter(routes))
            page = root / route / 'index.html'
            page.parent.mkdir(parents=True)
            page.write_text('<article><h1>Sample</h1></article>', encoding='utf8')
            builder = audit['builder']
            _, article = builder['extract'](page, builder['BASE'] + route, routes[route])
            sample = [dict(route=route, expected=sha256(article.encode()).hexdigest()),
                      dict(route=pdf.name, expected=sha256(pdf.read_bytes()).hexdigest())]

            def inspect():
                return audit['inspect_build'](root, sample, routes)

            self.assertEqual(inspect()['matched'], 2)
            (root / 'new.pdf').write_bytes(b'next')
            pdf.write_bytes(b'changed')
            page.write_text('<article><h1>Edit</h1></article>', encoding='utf8')
            self.assertEqual(inspect()['changed'], [route, pdf.name])
            self.assertEqual(inspect()['new_pdfs'], ['new.pdf'])
            page.write_text('<div>Missing article</div>', encoding='utf8')
            pdf.unlink()
            self.assertEqual(inspect()['missing'], [pdf.name])
            self.assertEqual(inspect()['unreadable'], [route])

    def test_article(self):
        route = next(iter(routes))
        html = b'<nav>menu</nav><article><h1>Title</h1><p><a href="x">text</a></p></article>'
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
