"""Audit local Chrome PDF bookmarks against HTML headings and PDFium glyphs."""
from contextlib import closing
import json
from pathlib import Path
import sys
import unicodedata
import pypdfium2 as pdf
from pypdf import PdfReader


def entries(items, level=1):
    for item in items:
        if isinstance(item, list):
            yield from entries(item, level + 1)
        else:
            yield level, item


def normalize(title):
    return ' '.join(unicodedata.normalize('NFC', title).split())


def inspect(source, candidate, baseline):
    expected = json.loads((source / (candidate.stem + '.headings.json')).read_text(encoding='utf8'))
    doc = PdfReader(candidate)
    actual = list(entries(doc.outline))
    assert len(actual) == len(expected) > 1, candidate
    assert [level for level, _ in actual].count(1) == 1
    offsets = []
    with pdf.PdfDocument(candidate) as rendered, pdf.PdfDocument(baseline) as original:
        assert len(rendered) == len(original)
        for i in range(len(rendered)):
            with closing(rendered[i]) as current, closing(original[i]) as old:
                assert current.get_size() == old.get_size()
                assert current.render(scale=1).to_pil().tobytes() == old.render(scale=1).to_pil().tobytes()
        for (level, dest), (depth, title) in zip(actual, expected):
            assert level == depth and normalize(dest.title) == normalize(title), (candidate, dest.title, title)
            index = doc.get_destination_page_number(dest)
            assert dest.typ == '/XYZ' and 0 <= index < len(rendered)
            with closing(rendered[index]) as page, closing(page.get_textpage()) as text:
                hits = text.search(dest.title, match_case=True)
                positions = []
                while (match := hits.get_next()) is not None:
                    left, _, _, top = text.get_charbox(match[0])
                    positions.append(max(abs(dest.left - left), abs(dest.top - top)))
                assert positions and min(positions) <= 5, (candidate, title, index, positions)
                offsets.append(min(positions))
    return dict(document=candidate.stem, headings=len(actual), pages=len(doc.pages),
                previous_bookmarks=len(list(entries(PdfReader(baseline).outline))),
                max_offset_pt=round(max(offsets), 3))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    source, target, previous = map(Path, sys.argv[1:])
    names = {p.name for p in target.glob('*.pdf')}
    assert len(names) in (4, 27) or names == {'collaudo-powerwalker-vevor.pdf', 'continuita-ups-avvisi-sms.pdf'}
    assert names == {p.name for p in previous.glob('*.pdf')}
    assert names == {p.name for p in source.glob('*.pdf')}
    print(json.dumps([inspect(source, target / n, previous / n) for n in sorted(names)], indent=2))
