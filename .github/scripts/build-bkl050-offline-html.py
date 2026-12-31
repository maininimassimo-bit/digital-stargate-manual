"""Assemble offline HTML companions for the frozen r6 laboratory PDFs."""
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import sys
from urllib.parse import urljoin, urlsplit
from zipfile import ZipFile, ZIP_DEFLATED

from bs4 import BeautifulSoup

BASE = 'https://maininimassimo-bit.github.io/digital-stargate-manual/'
ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / 'docs/project/evidence'
CSS = """
body{margin:auto;padding:1rem;max-width:68rem;font:1rem/1.6 system-ui,sans-serif;
color:#11283c;background:white;overflow-wrap:anywhere}
a{color:#064a91;text-underline-offset:.2em}
a:focus-visible,summary:focus-visible,[tabindex]:focus-visible{outline:3px solid #912600;outline-offset:2px}
nav,header{background:#edf6fb;padding:1rem;border-left:.3rem solid #116487}
h1,h2,h3{line-height:1.25;color:#113e61}
li{margin-block:.65rem}
ul,ol{padding-left:1.5rem}
[role=region]{overflow-x:auto;margin-block:1rem;padding:.25rem}
table{width:100%;border-collapse:collapse;overflow-wrap:normal}
th,td{border:1px solid #718497;padding:.45rem;text-align:left;vertical-align:top}
th,caption{background:#edf6fb;font-weight:bold}
summary{cursor:pointer;font-weight:bold;padding:.5rem}
"""
NOTICE = "Copia di laboratorio per la revisione BKL-050. Uso operativo escluso."


def page(title, body):
    return ('<!doctype html><html lang="it"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta name="referrer" content="no-referrer">'
            '<title>' + escape(title) + ' · Digital StarGate</title>'
            '<link rel="stylesheet" href="lettura.css"><body>' + body + '</body></html>')


def extract(path, address, pdf):
    soup = BeautifulSoup(path.read_bytes(), 'html.parser')
    article, = soup.select('article')
    for el in article.select('nav,.headerlink'):
        el.decompose()
    title = article.h1.get_text(' ', strip=True)
    allowed = set('article div section h1 h2 h3 p ol ul li code strong a details summary '
                  'table caption thead tbody tr th td'.split())
    for el in [article, *article.find_all()]:
        if el.name not in allowed:
            raise ValueError(el.name)
        el.attrs = {k:v for k,v in el.attrs.items() if k in
                    ('id','headers','scope','role','aria-label','href','tabindex')}
        if el.name == 'a':
            link = urljoin(address, el['href'])
            if urlsplit(link).scheme != 'https':
                raise ValueError(link)
            el['href'] = link
            el['tabindex'] = '0'
    for i, table in enumerate(article.select('table'), 1):
        region = table.parent
        if region.get('role') != 'region':
            region = table.wrap(soup.new_tag('div', role='region'))
        region['tabindex'] = '0'
        if not region.get('aria-label'):
            region['aria-label'] = 'Tabella ' + str(i) + ' · ' + title
    nav = ('<header>' + NOTICE + '</header><nav><a tabindex="0" href="index.html">Indice</a> · '
           '<a tabindex="0" href="' + pdf + '">PDF r6 locale</a> · '
           '<a tabindex="0" href="' + escape(address) + '">HTML online</a></nav>'
           '<p>I collegamenti nel documento richiedono Internet. Per scorrere una tabella '
           'larga usa Tab per selezionarla e le frecce orizzontali per spostarti.</p>')
    return title, page(title, nav + '<main>' + str(article) + '</main>')


def build(site, source, output):
    if output.is_relative_to(ROOT):
        raise ValueError('Use an external destination')
    def inventory(name):
        return json.loads((EVIDENCE / ('BKL-050-' + name + '-2026-12-30.json')).read_bytes())['results']
    routes = {x['file']:x['html']['route'] for x in inventory('R5-READERS')}
    checks = {x['file']:x['sha256'] for x in inventory('R6-CELLS')}
    if len(checks) != 33 or checks.keys() != routes.keys():
        raise ValueError('Inventory mismatch')
    files = {'lettura.css': CSS}
    items = []
    with ZipFile(source) as bundle:
        for pdf in sorted(checks, key=lambda x:(x[0].isdigit(), x)):
            data = bundle.read(pdf)
            if sha256(data).hexdigest() != checks[pdf]:
                raise ValueError(pdf)
            files[pdf] = data
            local = pdf[:-4] + '.html'
            title, files[local] = extract(site/routes[pdf]/'index.html', BASE+routes[pdf], pdf)
            items.append('<li><a tabindex="0" href="' + local + '">' + escape(title) + '</a></li>')
    files['index.html'] = page('33 documenti offline', '<main><h1>33 documenti offline</h1>'
        '<header>' + NOTICE + '</header><p>Estrai tutta la cartella e apri index.html. '
        'Seleziona un titolo per leggere il documento HTML senza rete. '
        'Ogni pagina contiene anche il collegamento al PDF locale. '
        'Per consultare le tabelle con Chrome usa la versione HTML.</p><ol>' +
        ''.join(items) + '</ol></main>')
    with ZipFile(output, 'x', compression=ZIP_DEFLATED) as result:
        for name, content in files.items():
            result.writestr(name, content)


if __name__ == '__main__':
    build(*(Path(x).resolve() for x in sys.argv[1:]))
