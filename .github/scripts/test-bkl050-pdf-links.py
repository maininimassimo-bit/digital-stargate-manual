"""Synthetic Pages builds for local PDF and HTML pairing checks."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name('audit-bkl050-pdf-links.py')
PDF = 'assets/DSG-Notifiche-SMS.pdf'
ALT = 'operations/continuita-ups-avvisi-sms/'
LINK = f'<a href="{PDF}" tabindex="0">SMS PDF</a>'
HTML = f'<a href="{ALT}" tabindex="0">SMS HTML</a>'


class Alternatives(unittest.TestCase):
    def check(self, body, valid=False, alternative=True):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'assets').mkdir()
            (root / PDF).write_bytes(b'fixture')
            if alternative:
                (root / ALT).mkdir(parents=True)
                (root / ALT / 'index.html').write_text(LINK.replace('assets/', '../../assets/'), encoding='utf8')
            (root / 'index.html').write_text(body, encoding='utf8')
            p = subprocess.run([sys.executable, str(SCRIPT), temp], capture_output=True, text=True)
            self.assertEqual(p.returncode == 0, valid, (body, p.stderr))
            self.assertNotIn('Traceback', p.stderr, p.stderr)

    def test_pair(self):
        self.check(f'<p>{LINK}{HTML}</p>', True)

    def test_only_self_reference(self):
        self.check('<p>No document links</p>')

    def test_only_other_site(self):
        self.check(f'<p>{LINK}{HTML.replace(ALT, "https://example.org/" + ALT)}</p>')

    def test_wrong_document(self):
        self.check(f'<p>{LINK}{HTML.replace(ALT, "operations/collaudo-powerwalker-vevor/")}</p>')

    def test_missing_page(self):
        self.check(f'<p>{LINK}{HTML}</p>', alternative=False)

    def test_separate_context(self):
        self.check(f'<p>{LINK}</p><p>{HTML}</p>')

    def test_hidden_alternative(self):
        self.check(f'<p>{LINK}<span hidden>{HTML}</span></p>')

    def test_hidden_pair(self):
        self.check(f'<p aria-hidden="true">{LINK}{HTML}</p>')

    def test_non_keyboard(self):
        self.check(f'<p>{LINK}{HTML.replace("0", "-1")}</p>')

    def test_duplicate(self):
        self.check(f'<p>{LINK}{HTML}{HTML}</p>')

    def test_same_name_in_another_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'archive').mkdir()
            (root / 'archive/DSG-Notifiche-SMS.pdf').write_bytes(b'another revision')
            (root / ALT).mkdir(parents=True)
            (root / ALT / 'index.html').write_text('Current version', encoding='utf8')
            link = LINK.replace('assets/', 'archive/')
            (root / 'index.html').write_text(f'<p>{link}{HTML}</p>', encoding='utf8')
            result = subprocess.run([sys.executable, str(SCRIPT), temp], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('unknown PDF', result.stderr)

    def test_inert(self):
        self.check(f'<p>{LINK}<span inert>{HTML}</span></p>')

    def test_template(self):
        self.check(f'<template><p>{LINK}{HTML}</p></template>')

    def test_absolute(self):
        base = 'https://maininimassimo-bit.github.io/digital-stargate-manual/'
        self.check(f'<ul><li>{LINK.replace(PDF, base + PDF + "#page=6")}{HTML}</li></ul>', True)


if __name__ == '__main__':
    unittest.main()
