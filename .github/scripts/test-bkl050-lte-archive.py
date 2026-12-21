"""Check published LTE transcripts. Use --pdf locally to repeat the pypdf comparison."""
from hashlib import sha256
from pathlib import Path
import json
import re
import sys
import xml.etree.ElementTree as ET

folder = Path("operations/lte-manciano-2026-12-17")
evidence = Path("docs/project/evidence/BKL-050-LTE-ARCHIVE-2026-12-18.json")
documents = {
    "audit-v11": ("Audit-router-2026-12-17.pdf", 6, 6, 14),
    "relazione-v10": ("Relazione-tecnica.pdf", 6, 7, 31),
    "riepilogo-v10": ("Riepilogo-tecnico.pdf", 3, 5, 13),
}


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def compact(text):
    return "".join(text.split())


def verify(site, compare_pdf):
    results = {}
    for slug, (name, pages, tables, links) in documents.items():
        pdf = Path("docs") / folder / name
        html = (site / folder / slug / "index.html").read_text(encoding="utf-8")
        section = ET.fromstring(re.search(r'<section data-lte-transcript="true">.*?</section>', html, re.S)[0])
        sources = ET.fromstring(re.search(r'<ul data-lte-links="true">.*?</ul>', html, re.S)[0])
        regions = section.findall('div')
        assert len(regions) == tables, slug
        cells = []
        for region in regions:
            table = region.find('table')
            assert region.get('role') == 'region' and region.get('tabindex') == '0'
            assert table.findtext('caption') == region.get('aria-label') and region.get('aria-label')
            table.remove(table.find('caption'))
            headers = table.findall('thead/tr/th')
            assert headers and all(h.get('scope') == 'col' for h in headers)
            rows = table.findall('tbody/tr')
            assert rows
            key = 1 if headers[0].text == 'Priorità' else 0
            if key:
                assert headers[1].text == 'Azione proposta'
                assert len({row[key].text for row in rows}) == len(rows)
                assert [h.get('id') for h in headers] == [f'action-col-{i}' for i in range(3)]
                for n, row in enumerate(rows):
                    assert row[key].get('id') == f'action-row-{n}'
                    for i in (0, 2):
                        assert row[i].get('headers') == f'action-col-{i} action-row-{n}'
            for row in rows:
                assert len(row) == len(headers)
                assert row[key].tag == 'th' and row[key].get('scope') == 'row'
                assert all(c.tag == 'td' for i, c in enumerate(row) if i != key)
            cells.append([[c.text for c in row] for row in table.iter('tr')])
        text = compact(''.join(section.itertext()))
        addresses = [(int(li.text.split()[1]), li.find('a').get('href')) for li in sources]
        assert len(addresses) == links
        if compare_pdf:
            from pypdf import PdfReader
            original = PdfReader(pdf)
            assert len(original.pages) == pages
            body, target = [], []
            for n, page in enumerate(original.pages, 1):
                lines = page.extract_text().splitlines()
                assert lines[0].startswith('Digital StarGate  |  Manciano')
                body.extend(lines[1:])
                target.extend((n, a.get_object()['/A']['/URI']) for a in page.get('/Annots', []))
            assert compact(''.join(body)) == text, slug
            assert target == addresses, slug
        results[slug] = dict(pdf=sha256(pdf.read_bytes()).hexdigest(), pages=pages,
                             tables=tables, links=links, characters=len(text), body=digest(text),
                             targets=digest(json.dumps(addresses)), cells=digest(json.dumps(cells)))
    return results


def check_generated_headers(site):
    for route, label in [(folder / 'Audit-router-2026-12-17', 'Proposte per approvazione'),
                         (Path('analytics/dashboard'), 'Ore di integrazione per target')]:
        html = (site / route / 'index.html').read_text(encoding='utf-8')
        matches = re.findall(r'<table aria-label="' + re.escape(label) + r'".*?</table>', html, re.S)
        assert len(matches) == 1, route
        table = ET.fromstring(matches[0])
        columns = table.findall('thead/tr/th')
        rows = table.findall('tbody/tr')
        assert columns and rows
        for row in rows:
            if len(row) == 1 and row[0].get('class') == 'dsg-empty-cell':
                assert row[0].get('colspan') == str(len(columns))
                continue
            assert len(row) == len(columns)
            assert row[1].tag == 'th' and row[1].get('scope') == 'row'
            for i, cell in enumerate(row):
                if i == 1:
                    continue
                assert cell.tag == 'td' and columns[i].get('scope') == 'col'
                refs = [columns[i].get('id'), row[1].get('id')]
                assert all(ref and html.count(f' id="{ref}"') == 1 for ref in refs)
                assert cell.get('headers', '').split() == refs, (route, i)
    print('PASS: LTE action and dashboard target header associations')


if __name__ == '__main__':
    check_generated_headers(Path(sys.argv[1]))
    data = verify(Path(sys.argv[1]), '--pdf' in sys.argv)
    if '--pdf' in sys.argv and '--record' in sys.argv:
        evidence.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    assert data == json.loads(evidence.read_text(encoding='utf-8'))
    print('PASS: 3 LTE documents, 15 pages, 18 tables, 58 link annotations')
