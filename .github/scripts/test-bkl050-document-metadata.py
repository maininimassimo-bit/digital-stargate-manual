"""Verify the document descriptions against the headings in the actual Pages HTML."""
import html
import re
import sys
from pathlib import Path
from types import SimpleNamespace as Obj

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from hooks.bts_access import BTS_MAP, BTS_DATA, map_access
from hooks.document_metadata import (ARCHIVE, EDITORIAL, LTE_DEMO, NOT_FOUND, STANDALONE,
                                     archive_entries, description, on_files, on_page_content, standalone_tag)


def fixtures():
    def toc(title, *topics):
        return [Obj(level=1, title=title, children=[Obj(level=2, title=t) for t in topics])]

    headings = toc('Registro delle prove', '1. Primo caso', '2. Secondo caso')
    assert description(headings) == 'Registro delle prove. Il documento include «Primo caso» e «Secondo caso».'
    assert description(toc('Registro delle prove', '2.1 Primo caso', '2.2 Secondo caso'), chapter=True) == description(headings)
    assert not description(headings * 2)
    assert not description(toc('Un titolo lungo', 'Un solo tema'))
    assert not description(toc('Un titolo lungo', 'Primo tema', 'a' * 180))
    for value in ('&lt;img src=x&gt;', 'https://example.test', 'C:\\private', '127.0.0.1',
                  'deadbeefcafebabe', 'user@example.test', 'titolo&quot;incerto'):
        assert not description(toc('Documento di prova', 'Sezione valida', value)), value
    assert ARCHIVE and len(ARCHIVE) == len(set(ARCHIVE.values()))
    example = next(iter(ARCHIVE))
    for pairs in ([(example, 'valid'), (example, 'again')],
                  [('project/../outside.md', 'invalid')], [(example, '<script>')],
                  [(example, ' ')], [(example, 'a' * 171)]):
        try:
            archive_entries(pairs)
        except ValueError:
            continue
        raise AssertionError('Invalid archive metadata accepted')
    for path, meta in [(example, {'description': 'Descrizione locale'}),
                       ('project/test.md', {'description': 'Scelta editoriale'}),
                       ('architecture/test.md', {'description': ''}), ('unlisted/test.md', {}),
                       ('analytics/dashboard.md', {'description': 'Scelta editoriale'})]:
        page = Obj(file=Obj(src_uri=path), toc=headings, meta=meta.copy())
        assert on_page_content('untouched', page=page) == 'untouched' and page.meta == meta


def headings(body, level):
    matches = re.findall(rf'<h{level}\b[^>]*>(.*?)</h{level}>', body, re.S)
    for value in matches:
        value = value.split('<a class="headerlink"')[0]
        yield ' '.join(html.unescape(re.sub('<[^>]*>', '', value)).split()).strip(' .:')



def check_special_pages(site):
    source_dir = Path(__file__).resolve().parents[2] / 'docs'
    for path, text in STANDALONE.items():
        source = (source_dir / path).read_bytes()
        rendered = (site / path).read_bytes()
        if path == BTS_MAP:
            source = map_access(source, (source_dir / BTS_DATA).read_bytes())
            assert rendered.count(b'<h2>') == 19 and rendered.count(b'<dd>') == 133
            assert rendered.count(b'aria-label') == 2
            assert b'Direttrice verso ' in rendered and b'map.panInside(' in rendered
            markers = Path(path).with_name('Mappa-BTS-markers.js')
            assert (site / markers).read_bytes() == (source_dir / markers).read_bytes()
        tag = standalone_tag(text)
        assert rendered.count(tag) == 1 and rendered.replace(tag, b'') == source, path
        assert tag in rendered.partition(b'</head>')[0], path
    lab = 'scientific-transients-lab/index.html'
    assert (site / lab).read_bytes() == (source_dir / lab).read_bytes(), lab
    tags = re.findall(r'<meta name="description" content="([^"]*)"', (site / '404.html').read_text(encoding='utf-8'))
    assert [html.unescape(tag) for tag in tags] == [NOT_FOUND]
    # Explicit source metadata always wins, including single quotes and attribute reordering.
    original = b"<head><title>Test</title><meta content='Original' name='description'></head>"
    fake = Obj(content_bytes=original)
    on_files(Obj(get_file_from_path=lambda path: fake))
    assert fake.content_bytes == original
    for original in (b'<title>Demo</title><meta name="description" content="Original">',
                     b'<title>Incomplete', b'<title>One</title><title>Two</title>'):
        fake = Obj(content_bytes=original)
        on_files(Obj(get_file_from_path=lambda path: fake if path == LTE_DEMO else None))
        assert fake.content_bytes == original
    assert (site / LTE_DEMO).read_bytes().count(standalone_tag(STANDALONE[LTE_DEMO])) == 1
    assert standalone_tag(STANDALONE[LTE_DEMO]) in (site / LTE_DEMO).read_bytes().partition(b'<title>')[0]
    print('PASS: standalone descriptions, unchanged lab, 404 and source precedence')


def check_ztf_links(site):
    api = 'https://irsa.ipac.caltech.edu/docs/program_interface/ztf_api.html'
    dr6 = 'https://irsa.ipac.caltech.edu/data/ZTF/docs/releases/dr06/src/dr06.html'
    cases = [('complete-frozen-cohort', api, '#cutouts', ''),
             ('final-dark-control', api, '#cutouts', ''),
             ('frozen-recovery', api, '#cutouts', ''),
             ('gaussian-seeing-sensitivity', dr6, '#caveats', '#10'),
             ('irsa-center-psf', dr6, '#fileproducts', '#8')]
    for slug, base, old, new in cases:
        folder = f'project/bkl046-ztf-m20-{slug}-20261208'
        body = (site / folder / 'index.html').read_text(encoding='utf8')
        assert f'href="{base}{old}"' not in body and f'href="{base}{new}"' in body, slug
        anchor = f'<a href="{base}{old}">IRSA</a>'
        code = f'<code>{base}{old}</code>'
        page = Obj(file=Obj(src_uri=folder + '/README.md'), meta={'description': 'Local'})
        expected = anchor.replace(base + old, base + new) + code
        assert on_page_content(anchor + code, page=page) == expected
        page.file.src_uri = 'project/other.md'
        assert on_page_content(anchor + code, page=page) == anchor + code
    print('PASS: five IRSA destinations, scoped to dossier anchors')


def check_aavso_links(site):
    old = 'https://archive.aavso.org/index.php/how-report-new-variable-star-discoveries'
    new = 'https://archive.aavso.org/how-report-new-variable-star-discoveries/'
    for name in ('S1-FEASIBILITY-AND-CONTRACT', 'SCIENTIFIC-TRANSIENT-CANDIDATES'):
        slug = f'project/BKL-051-{name}-2026-10-07'
        body = (site / slug / 'index.html').read_text(encoding='utf8')
        assert f'href="{old}"' not in body and body.count(f'href="{new}"') == 1, slug
        anchor = f'<a href="{old}">AAVSO</a>'
        unchanged = f'<code>{old}</code><a href="{old}#other">Other</a>'
        page = Obj(file=Obj(src_uri=slug + '.md'), meta={'description': 'Local'})
        assert on_page_content(anchor + unchanged, page=page) == anchor.replace(old, new) + unchanged
        page.file.src_uri = 'project/other.md'
        assert on_page_content(anchor + unchanged, page=page) == anchor + unchanged
    print('PASS: two scoped AAVSO anchors')


def check_iau_link(site):
    slug = 'project/BKL-051-S1-EPOCH-MODEL-2026-10-08'
    old = 'https://iauarchive.eso.org/public/themes/measuring/'
    new = 'https://syrte.obspm.fr/IAU_resolutions/Res_IAU2012_B2.pdf'
    body = (site / slug / 'index.html').read_text(encoding='utf8')
    assert old not in body and body.count(f'href="{new}"') == 1, slug
    assert 'IAU B2 (2012, PDF, 105 KiB)' in body and '149597870.7 km' in body
    anchor = f'<a href="{old}">AU</a>'
    unchanged = f'<code>{old}</code><a href="{old}#other">Other</a>'
    page = Obj(file=Obj(src_uri=slug + '.md'), meta={'description': 'Local'})
    result = on_page_content(anchor + unchanged, page=page)
    assert result.startswith(f'<a href="{new}">IAU B2') and result.endswith('AU</a>' + unchanged)
    page.file.src_uri = 'project/other.md'
    assert on_page_content(anchor + unchanged, page=page) == anchor + unchanged
    print('PASS: scoped IAU resolution and unchanged value')


def check_distinct_titles(site):
    cases = (
        ('analytics/dashboard', 'analytics/dashboard-integrated', 'Guida alla Executive Observatory Dashboard'),
        ('architecture/scientific-assets/BKL-031-F3-A2-D5-CurrentSetupAssignment-Approval-and-Promotion',
         'project/BKL-031-F3-A2-D5-CURRENT-SETUP-ASSIGNMENT-APPROVAL-2026-09-15',
         'BKL-031 F3-A2-D5 | Esito approvazione CurrentSetupAssignment'),
        ('project/BKL-036-CLOSURE-2026-09-18', 'project/BKL-036-CLOSURE-2026-09-19',
         'BKL-036 | Chiusura del 19 settembre 2026'),
    )
    for original, related, expected in cases:
        titles = []
        for slug in (original, related):
            head = (site / slug / 'index.html').read_text('utf8').partition('</head>')[0]
            values = re.findall(r'<title>(.*?)</title>', head, re.S)
            assert len(values) == 1 and values[0].strip(), slug
            titles.append(html.unescape(values[0]).strip())
        assert titles[0] != titles[1] and titles[1] == expected + ' - Digital StarGate', titles
    print('PASS: three distinct pairs of browser titles')


def check(site):
    check_distinct_titles(site)
    check_iau_link(site)
    check_aavso_links(site)
    check_ztf_links(site)
    check_special_pages(site)
    seen = {}
    counts = {}
    for folder in ('architecture', 'project', 'chapters', 'developer', 'operations',
                   'releases', 'session-reports', 'ui'):
        count = 0
        for path in sorted((site / folder).rglob('*.html')):
            body = path.read_text(encoding='utf-8')
            tags = re.findall(r'<meta name="description" content="([^"]*)"', body)
            if not any('. Il documento include «' in tag for tag in tags):
                continue
            assert len(tags) == 1, path
            value = html.unescape(tags[0])
            assert len(value) <= 170 and value not in seen, (path, seen.get(value))
            seen[value] = path
            title, topics = value.split('. Il documento include ', 1)
            assert title in set(headings(body, 1)), path
            sections = list(headings(body, 2))
            names = re.findall('«([^»]+)»', topics)
            assert 2 <= len(names) <= 3, path
            for name in names:
                assert any(section.endswith(name) for section in sections), (path, name)
            count += 1
        counts[folder] = count
    assert all(counts.values()), counts
    for source, expected in {**EDITORIAL, **ARCHIVE}.items():
        page = Path(source).with_suffix('')
        if page.name in ('index', 'README'):
            page = page.parent
        target = site / page / 'index.html'
        tags = re.findall(r'<meta name="description" content="([^"]*)"', target.read_text(encoding='utf-8'))
        assert len(tags) == 1 and html.unescape(tags[0]) == expected, source
        assert expected not in seen and len(expected) <= 170, source
        seen[expected] = target
    print('Editorial descriptions verified:', len(EDITORIAL), 'archive:', len(ARCHIVE))
    print('Descriptions verified against rendered headings:', counts)
    for sample in ('architecture/reviews/ARB-012-C04-Closure-Readiness-Re-Review/index.html',
                   'project/BKL-050-SEO-ASSESSMENT-2026-12-17/index.html'):
        assert site / sample in seen.values(), sample


if __name__ == '__main__':
    fixtures()
    check(Path(sys.argv[1]))
