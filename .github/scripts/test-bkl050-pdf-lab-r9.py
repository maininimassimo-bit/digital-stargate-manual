"""Check r9 against both pinned inputs and the independent HTML and UIA runs."""
import json
from hashlib import sha256
from pathlib import Path
import runpy
import sys
import pymupdf

scripts = Path(__file__).parent
inputs = runpy.run_path(str(scripts / 'build-bkl050-pdf-lab-r9.py'))['INPUTS']
links = runpy.run_path(str(scripts / 'test-bkl050-pdf-lab-r8.py'))['links']


def verify(audit, profiles, directory, html_report, uia_report):
    html = json.loads(html_report.read_bytes())
    uia = json.loads(uia_report.read_bytes())
    assert uia['strict'] and html['firefox'] == uia['version']
    assert len(html['results']) == len(uia['results']) == 33
    assert len({d['file'] for d in uia['results']}) == 33
    assert sum(d['cells'] for d in uia['results']) == 12130
    for doc, grid in zip(html['results'], uia['results'], strict=True):
        assert doc['file'] == grid['file'] and doc['cell'] == grid['cells']
        assert not doc['differences'] and not grid['issues'] and not grid['wordIssues']
        assert doc['expectedWords'] == grid['observedWords'], grid['file']
    result = []
    for name, original, key in zip(inputs, (audit, profiles), ('audit', 'profiles'), strict=True):
        candidate = directory / name
        assert sha256(original.read_bytes()).hexdigest() == inputs[name]
        assert sha256(candidate.read_bytes()).hexdigest() == uia[key]
        digest = sha256()
        with pymupdf.open(original) as a, pymupdf.open(candidate) as b:
            assert len(a) == len(b) and a.get_toc() == b.get_toc()
            for i in range(len(a)):
                left, right = a[i], b[i]
                assert left.rect == right.rect and left.get_text() == right.get_text()
                assert links(left) == links(right)
                pixels = left.get_pixmap(dpi=144).samples
                assert pixels == right.get_pixmap(dpi=144).samples, (name, i+1)
                digest.update(pixels)
            result.append(dict(file=name, pages=len(a), rgb144=digest.hexdigest()))
    return result


if __name__ == '__main__':
    print(json.dumps(verify(*map(Path, sys.argv[1:]))))
