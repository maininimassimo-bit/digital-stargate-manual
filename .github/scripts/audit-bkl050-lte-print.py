"""Read-only comparison of four numbered LTE prototypes with a fresh print export."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

from bs4 import BeautifulSoup
import pypdfium2 as pdfium
from pypdf import PdfReader


def compact(value):
    return re.sub(r'\s|[•\u200b]', '', unicodedata.normalize('NFKC', value))


def verify_grid(text, page, expected, headers, caption):
    # The A3 template uses equal-width columns, starting at approximately 48 pt.
    source = text.get_text_range()
    assert len(source) == text.count_chars()
    lines = list(re.finditer(r'(?m)^\d+,\d{3} .+', source))
    assert len(lines) == len(expected) == 27
    prefix = source[:lines[0].start()]
    assert prefix.count(caption) == 1
    offset = prefix.index(caption) + len(caption)
    width, height = page.get_size()
    assert abs(width - 1191) < 2 and abs(height - 842) < 2
    assert len(headers) in (8, 10)
    step = 1099 / len(headers)
    labels = [''] * len(headers)
    for i in range(offset, len(prefix)):
        if prefix[i].isspace():
            continue
        left, bottom, right, top = text.get_charbox(i)
        col = int((left - 45) // step)
        assert 0 <= col < len(headers) and right < 45 + (col + 1) * step
        labels[col] += prefix[i]
    assert labels == [compact(h) for h in headers], (labels, headers)
    previous = height
    for line, row in zip(lines, expected):
        assert line.group().split() == row and len(row) == len(headers)
        boxes = []
        for j, value in enumerate(re.finditer(r'\S+', line.group())):
            start = line.start() + value.start()
            for k in range(start, start + len(value.group())):
                left, bottom, right, top = text.get_charbox(k)
                assert 45 + j * step <= left < right < 45 + (j + 1) * step
                assert 28 < bottom < top < previous
                boxes.append((bottom, top))
        assert max(t for _, t in boxes) - min(b for b, _ in boxes) < 15
        previous = min(b for b, _ in boxes)
    return sum(map(len, expected))


def profiles(html, source):
    groups = BeautifulSoup(html, 'html.parser', from_encoding='utf-8').select('article details:has(table)')
    total = 0
    with pdfium.PdfDocument(source) as doc:
        assert len(groups) == 19 and len(doc) == 58
        for n, group in enumerate(groups):
            heads = [c.get_text(strip=True) for c in group.select('thead th')]
            rows = [[c.get_text(strip=True) for c in tr.select('th,td')] for tr in group.select('tbody tr')]
            assert len(rows) == 81
            for part in range(3):
                start = part * 27
                caption = group.select_one('caption').get_text(strip=True) + f' · campioni {start+1}–{start+27}'
                with closing(doc[1 + n * 3 + part]) as page:
                    with closing(page.get_textpage()) as text:
                        total += verify_grid(text, page, rows[start:start+27], heads, caption)
    assert total == 12474
    return total


def audit(site, raw, numbered):
    results = []
    for slug, count in [('audit-v11', 5), ('profili', 58), ('relazione-v10', 6), ('riepilogo-v10', 3)]:
        path = numbered / (slug + '.pdf')
        doc = PdfReader(path)
        assert len(doc.pages) == count
        content, annotations = [], []
        for i, page in enumerate(doc.pages, 1):
            text = page.extract_text().rstrip()
            footer = f'Pagina {i} di {count}'
            assert text.endswith(footer)
            content.append(text[:-len(footer)])
            for ref in page.get('/Annots', []):
                item = ref.get_object()
                assert item['/Subtype'] == '/Link'
                annotations.append([item['/A']['/URI'], item['/Contents']])
        body = compact(''.join(content))
        assert body == compact((raw / (slug + '.txt')).read_text('utf8')), slug
        assert annotations == json.loads((raw / (slug + '.json')).read_bytes()), slug
        result = dict(document=slug, pages=count, characters=len(body), links=len(annotations),
                      sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        if slug == 'profili':
            html = site / 'operations/lte-manciano-2026-12-17/profili/index.html'
            result['gridCells'] = profiles(html.read_bytes(), path)
        results.append(result)
    return results


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 4:
        raise ValueError('Use SITE FRESH_EXPORT NUMBERED with assertions enabled')
    print(json.dumps(audit(*map(Path, sys.argv[1:])), indent=2))
