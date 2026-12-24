"""Negative controls on the first table. No HTML or PDF file is modified."""
from contextlib import closing
from pathlib import Path
import runpy
import sys

from bs4 import BeautifulSoup
import pypdfium2 as pdfium

verify = runpy.run_path(str(Path(__file__).with_name('audit-bkl050-lte-print.py')))['verify_grid']
if not __debug__:
    raise ValueError('Assertions required')
site, numbered = map(Path, sys.argv[1:])
source = site / 'operations/lte-manciano-2026-12-17/profili/index.html'
group = BeautifulSoup(source.read_bytes(), 'html.parser', from_encoding='utf-8').select_one('article details:has(table)')
headers = [c.get_text(strip=True) for c in group.select('thead th')]
rows = [[c.get_text(strip=True) for c in tr.select('th,td')] for tr in group.select('tbody tr')][:27]
caption = group.select_one('caption').get_text(strip=True) + ' · campioni 1–27'


class Shift:
    def __init__(self, text, marker, dx, dy):
        self.text = text
        self.index = text.get_text_range().index(marker)
        self.dx, self.dy = dx, dy

    def __getattr__(self, name):
        return getattr(self.text, name)

    def get_charbox(self, index):
        box = self.text.get_charbox(index)
        if index != self.index:
            return box
        x, y, right, top = box
        return x+self.dx, y+self.dy, right+self.dx, top+self.dy


with pdfium.PdfDocument(numbered / 'profili.pdf') as doc, closing(doc[1]) as page, closing(page.get_textpage()) as text:
    assert verify(text, page, rows, headers, caption) == 216
    for name, candidate, values, labels, title in [
        ('missing row', text, rows[:-1], headers, caption),
        ('swapped rows', text, rows[::-1], headers, caption),
        ('number changed', text, [['9,999', *rows[0][1:]], *rows[1:]], headers, caption),
        ('header order', text, rows, headers[::-1], caption),
        ('range', text, rows, headers, caption+'0'),
        ('header shift', Shift(text, 'Distanza (km)', 138, 0), rows, headers, caption),
        ('column shift', Shift(text, '0,000 ', 138, 0), rows, headers, caption),
        ('row shift', Shift(text, '0,000 ', 0, -21), rows, headers, caption),
    ]:
        try:
            verify(candidate, page, values, labels, title)
        except AssertionError:
            print('Rejected', name)
        else:
            raise AssertionError('Accepted '+name)
