"""Verify the document descriptions against the headings in the actual Pages HTML."""
import html
import re
import sys
from pathlib import Path
from types import SimpleNamespace as Obj

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from hooks.document_metadata import ARCHIVE, EDITORIAL, archive_entries, description, on_page_content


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


def check(site):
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
        if page.name == 'index':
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
