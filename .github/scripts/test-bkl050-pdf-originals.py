"""Exercise editorial guards on in-memory alterations only."""
from pathlib import Path
import runpy
import sys

from pypdf import PdfReader

audit = runpy.run_path(str(Path(__file__).with_name('audit-bkl050-pdf-originals.py')))
directory = Path(sys.argv[1])


def rejected(check, *args):
    try:
        check(*args)
    except ValueError:
        return
    raise AssertionError('Alteration accepted')


def text(path):
    return [page.extract_text() for page in PdfReader(path).pages]


name = '2026-08-15_2026-08-16'
original = text(audit['DOCS'] / 'session-reports/2026/08' / name / ('Report_Sessione_'+name+'.pdf'))
candidate = text(directory / (name+'.pdf'))
session = audit['session']
assert session(original, candidate)['observations'] == 2
for needle in ['YELLOW', 'Autofocus falliti esplicitamente: 1', '19:00:00', 'Avvii LIGHT esterni esclusi:']:
    damaged = [p.replace(needle, 'X') for p in candidate]
    assert damaged != candidate
    rejected(session, original, damaged)

reader = PdfReader(audit['SPECIAL']['profili.pdf'])
pages = text(directory / 'profili.pdf')
assert len(audit['profiles'](reader, pages)) == 19
for needle, changed in [('0,194 ', '0,196 '), ('143,18 ', '143,28 '),
                        ('800 MHz F1', '900 MHz F1'), ('Str. della Macchia', 'Altro sito')]:
    damaged = pages.copy()
    damaged[1] = damaged[1].replace(needle, changed, 1)
    assert damaged != pages
    rejected(audit['profiles'], reader, damaged)
print('PASS: split observations and 19 profiles, eight alterations rejected')
