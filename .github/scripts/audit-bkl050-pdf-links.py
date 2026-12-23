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
    'assets/DSG-Notifiche-SMS.pdf': 'operations/continuita-ups-avvisi-sms/',
    'assets/DSG-Collaudo-PowerWalker-VEVOR.pdf': 'operations/collaudo-powerwalker-vevor/',
}
for pdf, slug in [('Audit-router-2026-12-17', 'audit-v11'), ('Profili-DEM-Fresnel', 'profili'),
                  ('Relazione-tecnica', 'relazione-v10'), ('Riepilogo-tecnico', 'riepilogo-v10')]:
    folder = 'operations/lte-manciano-2026-12-17/'
    alternatives[folder + pdf + '.pdf'] = folder + slug + '/'


def resolve(page, href):
    url = urlsplit(urljoin(base + page, href))
    clean = url._replace(fragment='', query='').geturl()
    return unquote(clean[len(base):]) if clean.startswith(base) else ''


def available(link):
    # Static markup only. CSS visibility and actual focus are exercised in browsers.
    return link.get('tabindex') == '0' and not any(
        tag.has_attr('hidden') or tag.has_attr('inert') or
        tag.get('aria-hidden', '').strip().lower() == 'true' or tag.name == 'template'
        for tag in (link, *link.parents)
    )


counts = Counter()
paired = set()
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
        if pdf.startswith('session-reports/') and name == f'Report_Sessione_{Path(pdf).parent.name}.pdf':
            alt = str(Path(pdf).parent.as_posix()) + '/report-sessione/'
        else:
            alt = alternatives.get(pdf)
            if not alt:
                issues.append((page, pdf, 'unknown PDF, register its alternative'))
                continue
        if not (root / pdf).is_file() or not (root / alt / 'index.html').is_file():
            issues.append((page, pdf, 'missing document or alternative', alt))
            continue
        if not available(link):
            issues.append((page, name, 'PDF hidden or outside expected tab order'))
        if page == alt + 'index.html':
            counts['self'] += 1
            continue
        group = link.find_parent(['tr', 'p', 'li'])
        matches = [a for a in group.select('a[href]') if resolve(page, a['href']) == alt] if group else []
        if len(matches) != 1 or not available(matches[0]):
            issues.append((page, name, 'HTML alternative or tab order'))
        elif available(link):
            paired.add(pdf)
        counts['paired'] += 1
inventory = {p.relative_to(root).as_posix() for p in root.rglob('*.pdf')}
if not inventory:
    issues.append('empty PDF inventory')
for pdf in sorted(inventory - paired):
    issues.append((pdf, 'no independent entry with a keyboard-accessible HTML alternative'))
print(len(pages), 'HTML', len(seen), 'PDF', dict(counts), 'issues', len(issues))
if issues:
    raise SystemExit(str(issues[:12]))
