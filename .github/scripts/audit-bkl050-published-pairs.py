"""Compare live Pages documents with the reviewed December 31 inventory. Run from repo root."""
import json
import runpy
import sys
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote

import requests

builder = runpy.run_path(str(Path(__file__).with_name('build-bkl050-offline-html.py')))
evidence = builder['EVIDENCE']


def read_inventory():
    baseline = json.loads((evidence / 'BKL-050-PUBLISHED-PAIRS-2026-12-31.json').read_bytes())
    lab = json.loads((evidence / 'BKL-050-R5-READERS-2026-12-30.json').read_bytes())
    routes = {row['html']['route']: row['file'] for row in lab['results']}
    originals = {p.relative_to('docs').as_posix() for p in Path('docs').rglob('*.pdf')}
    rows = baseline['results']
    if (len(rows) != 66 or len(originals) != 33 or len(routes) != 33 or
            len(set(routes.values())) != 33 or {r['route'] for r in rows} != originals | set(routes)):
        raise ValueError('Inventory changed. Review document coverage before refreshing the baseline.')
    return rows, routes


def compare(row, routes, status, content_type, data):
    route = row['route']
    html = route in routes
    mime = 'text/html' if html else 'application/pdf'
    if status != 200 or content_type.split(';')[0].strip().lower() != mime:
        return 'unexpected HTTP status or type'
    if html:
        with TemporaryDirectory() as work:
            page = Path(work) / 'index.html'
            page.write_bytes(data)
            _, article = builder['extract'](page, builder['BASE'] + route, routes[route])
            data = article.encode('utf-8')
    elif data != (Path('docs') / route).read_bytes():
        return 'published PDF differs from checkout'
    if sha256(data).hexdigest() != row['expected']:
        return 'reviewed content changed'
    return 'ok'


def main():
    rows, routes = read_inventory()

    def check(row):
        route = row['route']
        try:
            response = requests.get(builder['BASE'] + quote(route), timeout=45, allow_redirects=False)
            result = compare(row, routes, response.status_code,
                             response.headers.get('Content-Type', ''), response.content)
        except Exception as error:
            result = type(error).__name__
        return route, result

    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(check, rows))
    failures = [(route, result) for route, result in results if result != 'ok']
    print(json.dumps({'checked': len(results), 'failures': failures}, indent=2))
    return int(bool(failures))


if __name__ == '__main__':
    sys.exit(main())
