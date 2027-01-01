"""Verify the LTE action table against the archived PDF and both textual sources."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from bs4 import BeautifulSoup
import pymupdf

SOURCE = Path('docs/operations/lte-manciano-2026-12-17/Audit-router-2026-12-17.pdf')
R7 = '66b2248c076f70f461bc28e795f5e3b28ded0a7d722c4d23ff0752c906dcef09'
R8 = '959ccc021513faeeac3026ad5c4672d2fd9fb51ef249d5ce264ce284343708d6'


def rows(page):
    table, = [t for t in page.find_tables().tables if t.col_count == 3]
    return table.extract()


def normalize(table):
    # Collapse line wrapping but keep word boundaries, accents and punctuation.
    return [[' '.join(cell.split()) for cell in row] for row in table]


def historical():
    grouped = []
    with pymupdf.open(SOURCE) as original:
        for line in rows(original[4]):
            if line[0]:
                grouped.append(line)
            else:
                grouped[-1] = [a + ' ' + b for a, b in zip(grouped[-1], line, strict=True)]
    source = normalize(grouped)
    assert source[0] == ['Priorità', 'Azione proposta', 'Verifica e condizioni']
    assert [r[0] for r in source[1:]] == ['P1'] * 3 + ['P2'] * 4 + ['P3']
    html = BeautifulSoup(SOURCE.with_name('audit-v11.md').read_text('utf8'), 'html.parser')
    table = html.select_one('#action-col-0').find_parent('table')
    transcript = [[c.get_text() for c in r.find_all(['td', 'th'])] for r in table.select('tr')]
    assert normalize(transcript) == source
    markdown = SOURCE.with_suffix('.md').read_text('utf8').splitlines()
    actions = [line.strip('| ').split('|') for line in markdown if re.match(r'^\| P[123] ', line)]
    assert normalize(actions) == source[1:]
    return [[action, priority, check] for priority, action, check in source]


def links(page):
    # The PDF writer can renumber indirect objects when replacing a stream.
    return [{k: v for k, v in link.items() if k != 'xref'} for link in page.get_links()]


def compare(r7, r8):
    expected = historical()
    pages = []
    with pymupdf.open(r7) as before, pymupdf.open(r8) as after:
        assert len(before) == len(after) == 5 and before.get_toc() == after.get_toc()
        old = normalize(rows(before[3]))
        assert old[0][1] == 'Prior ità'
        old[0][1] = 'Priorità'
        assert old == expected
        assert normalize(rows(after[3])) == expected
        for i in range(5):
            a, b = before[i], after[i]
            assert a.rect == b.rect and links(a) == links(b)
            if i != 3:
                assert a.get_text() == b.get_text()
            hashes = []
            for page in (a, b):
                pix = page.get_pixmap(dpi=144)
                if i == 3:
                    pix.set_rect(pymupdf.IRect(583, 314, 649, 381), (255, 255, 255))
                hashes.append(sha256(pix.samples).hexdigest())
            assert hashes[0] == hashes[1], i
            pages.append(dict(page=i+1, comparedRGB=hashes[0], links=len(a.get_links())))
    assert sha256(r7.read_bytes()).hexdigest() == R7 and sha256(r8.read_bytes()).hexdigest() == R8
    return dict(r7=R7, r8=R8, original=sha256(SOURCE.read_bytes()).hexdigest(), dpi=144,
                excludedPage4=[583, 314, 649, 381], pages=pages,
                actionHashes=[sha256(json.dumps(row, ensure_ascii=False).encode()).hexdigest()
                              for row in expected[1:]])


if __name__ == '__main__':
    print(json.dumps(compare(*map(Path, sys.argv[1:]))))
