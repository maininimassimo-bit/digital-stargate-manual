"""Compare live Pages documents with the reviewed December 31 inventory. Run from repo root."""
import argparse
import json
import runpy
import sys
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote


builder = runpy.run_path(str(Path(__file__).with_name('build-bkl050-offline-html.py')))
evidence = builder['EVIDENCE']


def read_inventory(*, frozen=False):
    baseline = json.loads((evidence / 'BKL-050-PUBLISHED-PAIRS-2026-12-31.json').read_bytes())
    lab = json.loads((evidence / 'BKL-050-R5-READERS-2026-12-30.json').read_bytes())
    routes = {row['html']['route']: row['file'] for row in lab['results']}
    rows = baseline['results']
    originals = ({r['route'] for r in rows if r['route'].endswith('.pdf')} if frozen else
                 {p.relative_to('docs').as_posix() for p in Path('docs').rglob('*.pdf')})
    for row in rows:
        path = Path(row['route'])
        if path.anchor or '..' in path.parts or path.as_posix() != row['route'].removesuffix('/'):
            raise ValueError('Expected relative document route')
    if (len(rows) != 66 or len(originals) != 33 or len(routes) != 33 or
            len(set(routes.values())) != 33 or {r['route'] for r in rows} != originals | set(routes)):
        raise ValueError('Inventory changed. Review document coverage before refreshing the baseline.')
    # Preserve the original inventory and apply only the reviewed Analytics refresh.
    review = json.loads((evidence / 'BKL-050-AUGUST-PDF-REVIEW-2026-12-31.json').read_bytes())
    original, = (row for row in rows if row['route'] == review['route'])
    if (original['expected'] != review['original'] or
            review['published'] != 'e22e538234ef6c67889f987ab2f54f4ee147a81bce71edf88b735209030f096d'):
        raise ValueError('Unexpected August PDF revision')
    original['expected'] = review['published']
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


def inspect_build(site, rows, routes):
    if not site.is_dir():
        raise ValueError('Build directory missing')
    expected = {row['route'] for row in rows if row['route'] not in routes}
    found = {p.relative_to(site).as_posix() for p in site.rglob('*.pdf')}
    report = {'matched': 0, 'missing': [], 'changed': [], 'unreadable': [],
              'new_pdfs': sorted(found - expected)}
    for row in rows:
        route = row['route']
        path = site / route
        if route in routes:
            path = path / 'index.html'
        if not path.resolve().is_relative_to(site.resolve()):
            raise ValueError('Document outside build directory')
        if not path.is_file():
            report['missing'].append(route)
            continue
        try:
            if route in routes:
                _, article = builder['extract'](path, builder['BASE'] + route, routes[route])
                content = article.encode('utf-8')
            else:
                content = path.read_bytes()
        except (ValueError, KeyError, AttributeError, OSError):
            report['unreadable'].append(route)
            continue
        if sha256(content).hexdigest() != row['expected']:
            report['changed'].append(route)
        else:
            report['matched'] += 1
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review-build', type=Path, help='Advisory offline comparison of a Pages build')
    args = parser.parse_args()
    if args.review_build:
        report = inspect_build(args.review_build, *read_inventory(frozen=True))
        print(json.dumps(report, indent=2))
        if any(report[key] for key in ('missing', 'changed', 'unreadable', 'new_pdfs')):
            print('::warning::BKL-050 document review required. See the comparison above.')
        return 0

    import requests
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
