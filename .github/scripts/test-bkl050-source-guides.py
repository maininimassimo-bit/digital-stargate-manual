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
        self.section = False
        self.alternatives = []
        self.feed(path.read_text(encoding='utf8'))
        self.close()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag in ('h1', 'h2'):
            self.section = values.get('id') == 'fonti-alternative'
        if 'id' in values:
            self.ids.append(values['id'])
        if tag == 'nav' and 'data-source-guide' in values:
            assert values.get('aria-label') == 'Consultazione delle fonti'
            self.inside = True
        if tag == 'a' and 'href' in values:
            self.links.append(values['href'])
            if self.section and values['href'].startswith('https://'):
                assert values.get('tabindex') == '0'
                self.alternatives.append(values['href'])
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
sources = Links(site / guide / 'index.html')
assert sources.ids.count('fonti-alternative') == 1
snapshot = json.loads(inventory.with_name('BKL-050-SOURCE-IDENTITY-2027-01-01.json').read_bytes())
expected = [item['url'] for item in snapshot['direct'][6:]] + [snapshot['chromeFollowup']['NASA']['url']]
assert len(set(expected)) == 5
for url in expected:
    assert sources.alternatives.count(url) == 1, url
for route in sorted(routes):
    page = Links(site / route / 'index.html')
    assert len(page.guides) == 1 and urljoin(base + route, page.guides[0]) == base + guide + '#fonti-alternative', route
    for row in rows:
        for ref in row['references']:
            if ref['route'] == route:
                assert page.links.count(row['url']) == ref['occurrences'], route
    print(route, 'PASS')
assert not Links(site / 'index.html').guides
