"""Compare tagged laboratory copies before and after pagination."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops
from pypdf import PdfReader
from pypdf.generic import ArrayObject


def bookmarks(doc, items, depth=0):
    for entry in items:
        if isinstance(entry, list):
            yield from bookmarks(doc, entry, depth + 1)
        else:
            yield depth, entry.title, doc.get_destination_page_number(entry), entry.left, entry.top


def links(page):
    for ref in page.get('/Annots', []):
        obj = ref.get_object()
        yield obj['/Subtype'], obj.get('/Contents'), obj.get('/A', {}).get('/URI'), tuple(obj['/Rect'])


def streams(page):
    data = page['/Contents']
    return [s.get_object().get_data() for s in (data if isinstance(data, ArrayObject) else [data])]


def render(path, folder, prefix):
    subprocess.run(['pdftoppm', '-scale-to', '740', '-png', str(path), str(folder / prefix)], check=True)
    return sorted(folder.glob(prefix + '-*.png'), key=lambda p: int(p.stem.split('-')[-1]))


def verify(src, dst, folder):
    old, new = PdfReader(src), PdfReader(dst)
    count = len(old.pages)
    assert count == len(new.pages) and count > 0
    outline = list(bookmarks(old, old.outline))
    assert outline and outline == list(bookmarks(new, new.outline))
    before, after = render(src, folder, 'old'), render(dst, folder, 'new')
    assert len(before) == len(after) == count
    annotations = 0
    for i, (a, b, x, y) in enumerate(zip(old.pages, new.pages, before, after), 1):
        assert (a.mediabox, a.cropbox, a.rotation) == (b.mediabox, b.cropbox, b.rotation)
        assert list(links(a)) == list(links(b))
        annotations += len(list(links(a)))
        with Image.open(x) as original, Image.open(y) as numbered:
            assert original.size == numbered.size
            w, h = original.size
            box = ImageChops.difference(original, numbered).getbbox()
            assert box, (src.name, i, 'invisible')
            l, t, r, bottom = box
            if src.name == 'relazione-v10.pdf':
                assert abs(l - 46 * w / float(a.mediabox.width)) <= 2, (src.name, i, box)
            else:
                assert abs(l + r - w) <= 4, (src.name, i, box)
            assert h - 26 <= t < bottom <= h - 6, (src.name, i, box)
            assert r - l >= 30 and bottom - t >= 5
            assert not ImageChops.invert(original.crop((l-2, t-2, r+2, bottom+2))).getbbox()
        parts = streams(b)
        assert parts[0].strip() == b'q' and parts[1:-1] == streams(a)
        assert parts[-1].strip().startswith(b'Q\n/Artifact <</Type /Pagination /Subtype /Footer>> BDC')
        assert parts[-1].strip().endswith(b'EMC')
        label = f'Pagina {i} di {count}'
        assert f'({label}) Tj'.encode() in parts[-1]
        text = b.extract_text().rstrip()
        assert text.endswith(label) and text[:-len(label)].rstrip() == a.extract_text().rstrip()
    return dict(name=src.name, pages=count, bookmarks=len(outline), annotations=annotations)


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('Assertions required')
    ups = sys.argv[1:2] == ['--ups']
    if ups:
        source, target = map(Path, sys.argv[2:])
        sources = sorted(source.glob('*.pdf'))
        assert {p.stem for p in sources} == {'collaudo-powerwalker-vevor', 'continuita-ups-avvisi-sms'}
    else:
        sessions, lte, target = map(Path, sys.argv[1:])
        sources = sorted(sessions.glob('*.pdf')) + sorted(lte.glob('*.pdf'))
        assert len(sources) == len(set(p.name for p in sources)) == 31
    assert {p.name for p in sources} == {p.name for p in target.glob('*.pdf')}
    results = []
    for path in sources:
        with tempfile.TemporaryDirectory() as tmp:
            results.append(verify(path, target / path.name, Path(tmp)))
    assert sum(row['pages'] for row in results) == (11 if ups else 126)
    print(json.dumps(results))
