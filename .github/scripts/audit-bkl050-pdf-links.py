"""Verify local PDF references and their adjacent HTML alternatives in a Pages build."""
from collections import Counter
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urljoin, urlsplit
from bs4 import BeautifulSoup

root = Path(sys.argv[1]).resolve()
base = 'https://maininimassimo-bit.github.io/digital-stargate-manual/'
alternatives = {
    'DSG-Notifiche-SMS.pdf': 'operations/continuita-ups-avvisi-sms/',
    'DSG-Collaudo-PowerWalker-VEVOR.pdf': 'operations/collaudo-powerwalker-vevor/',
}
for pdf, slug in [('Audit-router-2026-12-17', 'audit-v11'), ('Profili-DEM-Fresnel', 'profili'),
                  ('Relazione-tecnica', 'relazione-v10'), ('Riepilogo-tecnico', 'riepilogo-v10')]:
    alternatives[pdf + '.pdf'] = 'operations/lte-manciano-2026-12-17/' + slug + '/'


def resolve(page, href):
    url = urlsplit(urljoin(base + page, href))
    clean = url._replace(fragment='', query='').geturl()
    return unquote(clean[len(base):]) if clean.startswith(base) else ''


counts = Counter()
seen = set()
issues = []
pages = list(root.rglob('*.html'))
for path in pages:
    content = path.read_bytes()
    if not re.search(rb'\.pdf', content, re.I):
        continue
    page = path.relative_to(root).as_posix()
    for link in BeautifulSoup(content, 'html.parser', from_encoding='utf-8').select('a[href]'):
        pdf = resolve(page, link['href'])
        if not pdf.lower().endswith('.pdf'):
            continue
        seen.add(pdf)
        name = Path(pdf).name
        if pdf.startswith('session-reports/'):
            alt = str(Path(pdf).parent.as_posix()) + '/report-sessione/'
        else:
            alt = alternatives[name]
        assert (root / pdf).is_file() and (root / alt / 'index.html').is_file(), (page, pdf, alt)
        if link.get('tabindex') != '0':
            issues.append((page, name, 'PDF tab order'))
        if page == alt + 'index.html':
            counts['self'] += 1
            continue
        group = link.find_parent(['tr', 'p', 'li'])
        matches = [a for a in group.select('a[href]') if resolve(page, a['href']) == alt] if group else []
        if len(matches) != 1 or matches[0].get('tabindex') != '0':
            issues.append((page, name, 'HTML alternative or tab order'))
        counts['paired'] += 1
assert seen == {p.relative_to(root).as_posix() for p in root.rglob('*.pdf')} and seen
print(len(pages), 'HTML', len(seen), 'PDF', dict(counts), 'issues', len(issues))
if issues:
    raise SystemExit(str(issues[:12]))
