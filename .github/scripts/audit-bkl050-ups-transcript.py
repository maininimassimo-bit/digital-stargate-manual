"""Compare local UPS lab PDFs with the article text and links of a Pages build."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urljoin

from bs4 import BeautifulSoup

BASE = 'https://maininimassimo-bit.github.io/digital-stargate-manual/operations/'
DOCS = {'continuita-ups-avvisi-sms': (6, 0, 0), 'collaudo-powerwalker-vevor': (5, 60, 3)}


def tokens(text):
    return re.findall(r'\w+|[^\s\w]', unicodedata.normalize('NFKC', text))


def article(html, slug):
    pages, blanks, numbered = DOCS[slug]
    soup = BeautifulSoup(html, 'html.parser', from_encoding='utf-8')
    articles = soup.select('article .dsg-immersive-page')
    if len(articles) != 1:
        raise ValueError('Article count')
    body = articles[0]
    for anchor in body.select('.headerlink'):
        anchor.decompose()
    headings = body.select('h2')
    cells = [c for c in body.select('td') if not c.get_text(strip=True)]
    items = body.select('ol li')
    if len(body.select('ol')) != int(bool(numbered)) or body.select('ol[start], ol[reversed], ol[type], li[value]'):
        raise ValueError('Review list numbering')
    if (len(headings), len(cells), len(items)) != (pages, blanks, numbered):
        raise ValueError('Review changed sections, blank fields or numbering')
    for cell in cells:
        cell.string = '\u2014'
    for i, item in enumerate(items, 1):
        item.insert(0, f'{i}. ')
    if blanks:
        headings[-1].insert_after(' Il trattino lungo indica un campo da compilare. ')
    body.select_one('h1').insert_after(' Prototipo locale per verifica di accessibilit\u00e0. Uso operativo escluso. ')
    groups = [[]]
    for child in list(body.children):
        if any(child is heading for heading in headings[1:]):
            groups.append([])
        groups[-1].append(child)
    if len(groups) != pages:
        raise ValueError('Section boundaries')
    for group in groups:
        section = soup.new_tag('section')
        for child in group:
            section.append(child)
        yield (tokens(section.get_text(' ', strip=True)),
               [urljoin(BASE + slug + '/', a['href']) for a in section.select('a[href]')])


def compare(expected, actual, index, total):
    text, links = expected
    rendered, annotations = actual
    if tokens(rendered) != text + tokens(f'Pagina {index} di {total}'):
        raise ValueError(f'Text or order mismatch on page {index}')
    if annotations != links:
        raise ValueError(f'Link mismatch on page {index}')
    return dict(page=index, tokens=len(text), annotations=len(links))


def check(site, folder, slug):
    from pypdf import PdfReader
    html = (site / 'operations' / slug / 'index.html').read_bytes()
    path = folder / (slug + '.pdf')
    reader = PdfReader(path)
    expected = list(article(html, slug))
    if len(reader.pages) != len(expected):
        raise ValueError('Page count')
    digest = hashlib.sha256(json.dumps(expected, ensure_ascii=False).encode()).hexdigest()
    results = []
    for i, (page, section) in enumerate(zip(reader.pages, expected), 1):
        links = [a.get_object()['/A']['/URI'] for a in page.get('/Annots', [])]
        results.append(compare(section, (page.extract_text(), links), i, len(expected)))
    return dict(slug=slug, articleSHA256=digest, pdf_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), pages=results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site', type=Path)
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    print(json.dumps([check(args.site, args.folder, slug) for slug in DOCS], indent=2))
