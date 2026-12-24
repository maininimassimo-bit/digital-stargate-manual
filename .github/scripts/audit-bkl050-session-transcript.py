"""Verify the current HTML report body against all 27 numbered laboratory copies."""
import hashlib
import json
from pathlib import Path
import runpy
import sys
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from pypdf import PdfReader

tokens = runpy.run_path(str(Path(__file__).with_name('audit-bkl050-ups-transcript.py')))['tokens']
base = 'https://maininimassimo-bit.github.io/digital-stargate-manual/'
site, copies = map(Path, sys.argv[1:])
reports = sorted((site / 'session-reports').glob('*/*/*/report-sessione/index.html'))
if len(reports) != 27 or not __debug__:
    raise ValueError('Expected 27 reports and enabled assertions')
results = []
for html in reports:
    sid = html.parents[1].name
    body = BeautifulSoup(html.read_bytes(), 'html.parser', from_encoding='utf-8').select_one('article .dsg-immersive-page')
    for el in body.select('.headerlink, .dsg-breadcrumb'):
        el.decompose()
    expected = tokens(body.get_text(' ', strip=True))
    links = [urljoin(base + html.relative_to(site).as_posix(), a['href']) for a in body.select('a[href]')]
    file = copies / (sid + '.pdf')
    reader = PdfReader(file)
    actual, annotations = [], []
    assert len(reader.pages) == 2
    for i, page in enumerate(reader.pages, 1):
        content = tokens(page.extract_text())
        assert content[-4:] == tokens(f'Pagina {i} di 2')
        actual.extend(t for t in content[:-4] if t not in ('•', '\u200b'))
        annotations.extend(a.get_object()['/A']['/URI'] for a in page.get('/Annots', []))
    assert actual == expected and annotations == links, sid
    results.append(dict(session=sid, tokens=len(actual), links=len(links),
                        sha256=hashlib.sha256(file.read_bytes()).hexdigest()))
assert len({r['session'] for r in results}) == 27 and sum(r['links'] for r in results) == 3
print(json.dumps(results, indent=2))
