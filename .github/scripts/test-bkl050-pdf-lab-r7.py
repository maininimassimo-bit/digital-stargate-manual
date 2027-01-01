"""Verify the sole r7 lab change, including placement and independent raster checks."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import pymupdf

lab = runpy.run_path(str(Path(__file__).with_name('build-bkl050-pdf-lab-r7.py')))


def words(page, move):
    result = Counter()
    for x, y, right, bottom, text, *_ in page.get_text('words'):
        if move and 155 < y < 469 and 46 < x < 325:
            shift = 327 * .75 if x < 80 else -45 * .75
            x += shift
            right += shift
        result[text, *(round(n, 2) for n in (x, y, right, bottom))] += 1
    return result


def compare(original, candidate):
    hashes = [sha256(p.read_bytes()).hexdigest() for p in (original, candidate)]
    assert hashes == [lab['digest'], '66b2248c076f70f461bc28e795f5e3b28ded0a7d722c4d23ff0752c906dcef09']
    pages = []
    with pymupdf.open(original) as a, pymupdf.open(candidate) as b:
        assert len(a) == len(b) == 5 and a.get_toc() == b.get_toc()
        for i in range(len(a)):
            before, after = a[i], b[i]
            assert before.rect == after.rect
            assert words(before, i == 3) == words(after, False), i
            assert before.get_links() == after.get_links()
            if i != 3:
                assert before.get_text() == after.get_text()
            pixels = []
            for page in (before, after):
                pix = page.get_pixmap(dpi=144)
                if i == 3:
                    # Exclude only the two reordered columns and their borders.
                    pix.set_rect(pymupdf.IRect(90, 309, 652, 942), (255, 255, 255))
                pixels.append(sha256(pix.samples).hexdigest())
            assert pixels[0] == pixels[1], i
            pages.append(dict(page=i+1, words=len(before.get_text('words')),
                              links=len(before.get_links()), comparedRGB=pixels[0]))
    return dict(original=hashes[0], candidate=hashes[1], dpi=144, pages=pages)


if __name__ == '__main__':
    print(json.dumps(compare(*map(Path, sys.argv[1:]))))
