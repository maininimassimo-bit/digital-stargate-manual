"""Audit descriptions and local article links in the published ZTF and DECam dossiers."""
import sys
import re
import html
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, unquote
from functools import lru_cache
import json
root = Path(sys.argv[1]).resolve()

class Links(HTMLParser):

    def __init__(self):
        super().__init__()
        self.article = False
        self.ids = set()
        self.links = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'article':
            self.article = True
        if 'id' in a:
            self.ids.add(a['id'])
        if self.article and tag == 'a' and ('href' in a):
            self.links.append(a['href'])

    def handle_endtag(self, tag):
        if tag == 'article':
            self.article = False

@lru_cache(None)
def page(p):
    l = Links()
    l.feed(p.read_text('utf8'))
    return l

def dossier(name):
    return name.startswith(('project/bkl046-ztf-', 'project/bkl046-conoscenza-decam-mgc-20261210/'))
files = sorted(root.rglob('*.html'))
rows = [p.relative_to(root).as_posix() for p in files if dossier(p.relative_to(root).as_posix())]
if not all((any((name.startswith(prefix) for name in rows)) for prefix in ('project/bkl046-ztf-', 'project/bkl046-conoscenza-decam-mgc-20261210/'))):
    raise SystemExit('Missing dossier')
descriptions = []
for path in files:
    with path.open(encoding='utf8') as stream:
        head = stream.read(32000)
    tags = re.findall('<meta name="description" content="([^"]*)"', head)
    if len(tags) == 1 and tags[0].strip():
        descriptions.append(html.unescape(tags[0]))
total = anchors = external = 0
issues = []
for row in rows:
    p = root / row
    for link in page(p).links:
        u = urlsplit(urljoin('https://local.invalid/' + row, link))
        if u.hostname != 'local.invalid':
            external += 1
            continue
        q = (root / unquote(u.path).lstrip('/')).resolve()
        assert q.is_relative_to(root)
        if q.is_dir():
            q /= 'index.html'
        total += 1
        if not q.is_file():
            issues.append([row, link, 'file'])
        elif u.fragment and q.suffix == '.html':
            anchors += 1
            if unquote(u.fragment) not in page(q).ids:
                issues.append([row, link, 'id'])
print(json.dumps(dict(html=len(files), descriptions=len(descriptions), distinct=len(set(descriptions)), pages=len(rows), internal=total, anchors=anchors, externalSkipped=external, issues=issues), indent=2))
if issues or not total or (not anchors):
    raise SystemExit('Check local dossier links')
