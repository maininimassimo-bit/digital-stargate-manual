"""Verify the recovery link on each published route in the historical external-link audit."""
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
from urllib.parse import urljoin

base = 'https://example.test/digital-stargate-manual/'
guide = 'project/BKL-050-SEO-ASSESSMENT-2026-12-17/'
inventory = Path('docs/project/evidence/BKL-050-EXTERNAL-2026-12-31.json')


class Links(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.guides = []
        self.inside = False
        self.ids = []
        self.feed(path.read_text(encoding='utf8'))
        self.close()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if 'id' in values:
            self.ids.append(values['id'])
        if tag == 'nav' and 'data-source-guide' in values:
            assert values.get('aria-label') == 'Consultazione delle fonti'
            self.inside = True
        if tag == 'a' and 'href' in values:
            self.links.append(values['href'])
            if self.inside:
                assert values.get('tabindex') == '0'
                self.guides.append(values['href'])

    def handle_endtag(self, tag):
        if tag == 'nav':
            self.inside = False


site = Path(sys.argv[1])
rows = [r for r in json.loads(inventory.read_bytes())['results'] if 'eur-lex.europa.eu' not in r['url']]
routes = {ref['route'] for row in rows for ref in row['references']}
assert len(rows) == 6 and len(routes) == 5
assert Links(site / guide / 'index.html').ids.count('fonti-alternative') == 1
for route in sorted(routes):
    page = Links(site / route / 'index.html')
    assert len(page.guides) == 1 and urljoin(base + route, page.guides[0]) == base + guide + '#fonti-alternative', route
    for row in rows:
        for ref in row['references']:
            if ref['route'] == route:
                assert page.links.count(row['url']) == ref['occurrences'], route
    print(route, 'PASS')
assert not Links(site / 'index.html').guides
