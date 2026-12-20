"""Verify rendered report text, KPI tables and links without editing historical sources."""
import argparse
from html.parser import HTMLParser
from pathlib import Path

from markdown import markdown


class ReportBlocks(HTMLParser):
    """Read report blocks from the first H1 to the end of the article."""
    def __init__(self):
        super().__init__()
        self.started = False
        self.done = False
        self.block = None
        self.blocks = []
        self.permalink = False

    def handle_starttag(self, tag, attrs):
        if self.done:
            return
        if tag == 'h1':
            self.started = True
        if not self.started:
            return
        if tag == 'a' and 'headerlink' in (dict(attrs).get('class') or '').split():
            self.permalink = True
        if tag in ('h1', 'h2', 'h3', 'p', 'li', 'td', 'th'):
            assert self.block is None, f'Unexpected nested report block {tag}'
            self.block = tag
            self.text = []

    def handle_data(self, data):
        if self.block and not self.permalink:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag == 'a':
            self.permalink = False
        if tag == 'article' and self.started:
            self.done = True
        if tag == self.block:
            kind = 'cell' if tag in ('td', 'th') else tag
            self.blocks.append((kind, ' '.join(''.join(self.text).split())))
            self.block = None


def blocks(html):
    parser = ReportBlocks()
    parser.feed(html)
    parser.close()
    assert parser.blocks and parser.block is None, 'Empty or incomplete report'
    return parser.blocks


def compare_content(source, html):
    expected = blocks(markdown(source.read_text(encoding='utf-8-sig'), extensions=['tables']))
    actual = blocks(html)
    assert actual == expected, f'Report text, structure or order differs: {source}'
    return len(actual)


class Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self.table = None
        self.row = None
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == 'table':
            self.table = []
        elif tag == 'tr' and self.table is not None:
            self.row = []
        elif tag in ('td', 'th') and self.row is not None:
            self.cell = {'tag': tag, 'scope': dict(attrs).get('scope'), 'text': '', 'links': []}
        elif tag == 'a' and self.cell is not None:
            self.cell['links'].append(dict(attrs))

    def handle_data(self, data):
        if self.cell is not None:
            self.cell['text'] += data

    def handle_endtag(self, tag):
        if tag in ('td', 'th') and self.cell is not None:
            self.cell['text'] = ' '.join(self.cell['text'].split())
            self.row.append(self.cell)
            self.cell = None
        elif tag == 'tr' and self.row is not None:
            self.table.append(self.row)
            self.row = None
        elif tag == 'table' and self.table is not None:
            self.tables.append(self.table)
            self.table = None


LTE_ALTERNATIVES = {
    'Relazione-tecnica.pdf': 'relazione-v10/',
    'Audit-router-2026-12-17.pdf': 'audit-v11/',
    'Riepilogo-tecnico.pdf': 'riepilogo-v10/',
    'Profili-DEM-Fresnel.pdf': 'profili/',
}


def verify_lte_links(html):
    parser = Tables()
    parser.feed(html)
    rows = [[link.get('href') for cell in row for link in cell['links']]
            for table in parser.tables for row in table]
    for pdf, alternative in LTE_ALTERNATIVES.items():
        matches = [row for row in rows if pdf in row]
        assert len(matches) == 1, f'Missing or duplicate PDF row: {pdf}'
        links = matches[0]
        assert links.count(pdf) == links.count(alternative) == 1, pdf
        assert links.index(alternative) < links.index(pdf), pdf
        assert set(links).intersection(LTE_ALTERNATIVES.values()) == {alternative}, pdf


def verify_lte(site, docs):
    folder = Path('operations/lte-manciano-2026-12-17')
    verify_lte_links((site / folder / 'index.html').read_text(encoding='utf-8'))
    for pdf, alternative in LTE_ALTERNATIVES.items():
        assert (site / folder / alternative / 'index.html').is_file(), alternative
        assert (site / folder / pdf).read_bytes() == (docs / folder / pdf).read_bytes(), pdf
    print('PASS: four LTE PDF files and corresponding HTML alternatives in their index rows')


def verify(site, docs):
    reports = sorted((docs / 'session-reports').rglob('report-sessione.md'))
    assert reports, 'No session reports found'
    affected = {f'2026-07-{day}_2026-07-{day+1}' for day in (14, 15, 16)}
    assert affected <= {source.parent.name for source in reports}
    assessment = site / 'project/BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17/index.html'
    fragment = 'q3-raw-01-sessioni-di-luglio'
    assert assessment.read_text(encoding='utf-8').count(f'id="{fragment}"') == 1
    compared = 0
    for source in reports:
        path = site / source.relative_to(docs).with_suffix('') / 'index.html'
        parser = Tables()
        html = path.read_text(encoding='utf-8')
        flagged = source.parent.name in affected
        assert html.count('data-session-raw-review') == int(flagged), path
        if flagged:
            start = html.index('<div role="note" data-session-raw-review>')
            assert html.index('</h1>') < start < html.index('<table aria-label="KPI'), path
            note = html[start:html.index('</div>', start)]
            assert 'non coincidono con quelle del manifest' in note
            assert 'conversione dei terminatori di riga' in note
            href = note.split('<a tabindex="0" href="')[1].split('"')[0]
            target, anchor = href.split('#')
            assert (path.parent / target / 'index.html').resolve() == assessment.resolve()
            assert anchor == fragment
        compared += compare_content(source, html)
        assert blocks(html)[0] == ('h1', f'Report sessione {source.parent.name}'), path
        assert html.count(f'<table aria-label="KPI della sessione {source.parent.name}">') == 1, path
        assert html.count('class="dsg-breadcrumb"') == 1, path
        assert html.index('class="dsg-breadcrumb"') < html.index('<h1'), path
        assert f'<span aria-current="page">Report sessione {source.parent.name}</span>' in html, path
        parser.feed(html)
        matches = [t for t in parser.tables if t and [c['text'] for c in t[0]] == ['KPI', 'Valore']]
        assert len(matches) == 1, f'Missing or duplicate KPI table: {path}'
        table = matches[0]
        assert all(c['tag'] == 'th' and c['scope'] == 'col' for c in table[0]), path
        for row in table[1:]:
            assert len(row) == 2, path
            assert row[0]['tag'] == 'th' and row[0]['scope'] == 'row', path
            assert row[1]['tag'] == 'td', path
        expected = []
        for line in source.read_text(encoding='utf-8').splitlines():
            if line.startswith('|'):
                cells = [x.strip() for x in line.strip('|').split('|')]
                if len(cells) == 2 and cells[0] != 'KPI' and not set(cells[0]) <= {'-', ':'}:
                    expected.append(cells)
        assert [[c['text'] for c in row] for row in table[1:]] == expected, f'KPI values differ: {path}'
    index = Tables()
    html = (site / 'session-reports/index.html').read_text(encoding='utf-8')
    assert html.count('data-session-format-note') == 1
    assert (site / 'project/BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17/index.html').is_file()
    index.feed(html)
    matches = [t for t in index.tables if t and t[0][0]['text'] == 'Sessione' and t[0][-1]['text'] == 'PDF']
    assert len(matches) == 1, 'Missing report index table'
    table = matches[0]
    assert all(c['tag'] == 'th' and c['scope'] == 'col' for c in table[0])
    assert table[0][3]['text'] == 'HTML'
    sessions = set()
    for row in table[1:]:
        session = row[0]['text']
        assert row[0]['tag'] == 'th' and row[0]['scope'] == 'row', session
        folder = docs / 'session-reports' / session[:4] / session[5:7] / session
        for cell, filename, label in (
            (row[3], 'report-sessione.md', f'Apri report HTML sessione {session}'),
            (row[4], f'Report_Sessione_{session}.pdf', f'PDF sessione {session}'),
        ):
            if (folder / filename).is_file():
                assert len(cell['links']) == 1 and cell['links'][0]['aria-label'] == label, session
                assert cell['links'][0].get('tabindex') == '0', session
                destination = 'report-sessione/' if filename.endswith('.md') else filename
                href = f'{session[:4]}/{session[5:7]}/{session}/{destination}'
                assert cell['links'][0]['href'] == href, session
                target = site / 'session-reports' / href
                if filename.endswith('.pdf'):
                    assert target.read_bytes() == (folder / filename).read_bytes(), session
                else:
                    assert (target / 'index.html').is_file(), session
            else:
                assert not cell['links'] and cell['text'] == '—', session
        assert session not in sessions, f'Duplicate session index row: {session}'
        sessions.add(session)
    assert {source.parent.name for source in reports} <= sessions, 'Unlisted HTML report'
    print(f'PASS: {compared} ordered blocks, {len(reports)} report HTML KPI tables and descriptive paired report links, explicit headers, source values unchanged')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', type=Path, default=Path('site'))
    parser.add_argument('--docs', type=Path, default=Path('docs'))
    args = parser.parse_args()
    verify(args.site, args.docs)
    verify_lte(args.site, args.docs)


if __name__ == '__main__':
    main()
