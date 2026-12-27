"""Verify the reviewed HTML sequence without distributing lab PDFs to CI."""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import unittest

api = runpy.run_path(str(Path(__file__).with_name('audit-bkl050-ups-transcript.py')))
compare = api['compare']
site = Path(sys.argv.pop(1))
evidence = Path(__file__).resolve().parents[2] / 'docs/project/evidence/BKL-050-UPS-TEXT-2026-12-24.json'


class Transcript(unittest.TestCase):
    def test_build(self):
        records = json.loads(evidence.read_bytes())['local_and_public']
        # Keep the December 24 prototype evidence intact. The SMS article
        # was revised independently of the original accessibility study.
        sms = Path(__file__).with_name('bkl050-sms-rev32.json')
        records[0] = json.loads(sms.read_bytes())
        self.assertEqual([r['slug'] for r in records], list(api['DOCS']))
        for record in records:
            slug = record['slug']
            html = (site / 'operations' / slug / 'index.html').read_bytes()
            sections = list(api['article'](html, slug))
            digest = hashlib.sha256(json.dumps(sections, ensure_ascii=False).encode()).hexdigest()
            self.assertEqual(digest, record['articleSHA256'], 'Review prototype alignment for '+slug)
            self.assertEqual(record['pages'], [
                dict(page=i, tokens=len(text), annotations=len(links))
                for i, (text, links) in enumerate(sections, 1)])

    def test_changes(self):
        text = 'Prova 01. Esito: â€”'
        links = ['https://example.org/a', 'https://example.org/b']
        want = (api['tokens'](text), links)
        footer = '\nPagina 1 di 2'
        compare(want, (text.replace(' ', '\n')+footer, links), 1, 2)
        for value in ('Prova 01. Esito:', 'Prova 02. Esito: â€”', 'Esito: â€” Prova 01.',
                      'Prova 01 Esito: â€”', 'Prova 01. Esito: â€” extra'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                compare(want, (value+footer, links), 1, 2)
        for targets in (links[:1], links[::-1], links*2, [links[0], links[1]+'#page=2']):
            with self.subTest(targets=targets), self.assertRaises(ValueError):
                compare(want, (text+footer, targets), 1, 2)
        with self.assertRaises(ValueError):
            compare(want, (text+footer, links), 2, 2)

    def test_comments_and_order(self):
        slug = 'continuita-ups-avvisi-sms'
        body = '<h1>Test</h1><!-- hidden -->' + '<h2>Section</h2>Text'*6
        def sections(content):
            html = '<article><div class="dsg-immersive-page">'+content+'</div></article>'
            return list(api['article'](html.encode(), slug))
        self.assertNotIn('hidden', sections(body)[0][0])
        for extra in ('<ol start="4"><li>Test</li></ol>', '<h2>More</h2>', '<table><tr><td></td></tr></table>'):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                sections(body+extra)


if __name__ == '__main__':
    unittest.main()
