"""Read-only preflight for BKL-050. Never grants acceptance. Run from a clean checkout."""
import json
import subprocess
import runpy
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

BASE = 'https://maininimassimo-bit.github.io/digital-stargate-manual/data/'
TRACKED_GENERATORS = ('roadmap', 'scientific-platform-status')
WEATHER = 'realtime/allsky-night-weather'
PROJECTIONS = TRACKED_GENERATORS + ('session-package-transfer', 'scientific-session-catalog', WEATHER)


def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()


def remote():
    return git('ls-remote', '--exit-code', 'origin', 'refs/heads/main').split()[0]


def dependencies(roadmap):
    items = [item for wave in roadmap['waves'] for item in wave['items']]
    states = {item['id']: item['status'] for item in items}
    if (len(states) != len(items) or 'BKL-050' not in states
            or roadmap['summary']['total'] != len(items)
            or set(states.values()) - {'active', 'planned', 'completed'}):
        raise ValueError('Inconsistent roadmap inventory')
    return {key: value for key, value in states.items()
            if key != 'BKL-050' and value != 'completed'}


def compare(response, expected):
    mime = response.headers.get('Content-Type', '').partition(';')[0].strip().lower()
    if response.status_code != 200 or mime != 'application/json':
        return False

    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError('Duplicate key')
        return obj

    def canonical(raw):
        return json.dumps(json.loads(raw, object_pairs_hook=unique), sort_keys=True, allow_nan=False)

    return canonical(response.content) == canonical(expected)


def package_review(catalog, transfer):
    # The generator checks manifest paths and hashes. Publication equality alone
    # does not imply that every session in the catalog has a verified receipt.
    ids = [row['sessionId'] for row in catalog['sessions']]
    records = transfer['records']
    if (not ids or len(ids) != len(set(ids)) or len(records) != len(ids)
            or {row['sessionId'] for row in records} != set(ids)):
        raise ValueError('Catalog and transfer inventory differ')
    pending = {}
    for row in records:
        state = row['state']
        total, verified = row['fileCount'], row['verifiedFileCount']
        if (state not in ('VERIFIED', 'INCOMPLETE', 'INVALID', 'UNAVAILABLE')
                or type(total) is not int or type(verified) is not int
                or not 0 <= verified <= total
                or (state == 'VERIFIED' and (not total or total != verified))):
            raise ValueError('Invalid receipt state or count')
        if state != 'VERIFIED':
            pending[row['sessionId']] = state
    return dict(total=len(ids), verified=len(ids) - len(pending), pending=pending)


def document_review(rows, inventory):
    if (not inventory or len(rows) != len(inventory) or {r['path'] for r in rows} != inventory):
        raise ValueError('Incomplete PDF inventory')
    missing = {}
    unmatched = {}
    for row in rows:
        path = row['path']
        public = row['public']
        if public['matched'] is not True or public['outcome'] != 'ok':
            unmatched[path] = public['outcome']
        if 'error_type' in row:
            missing[path] = ['unreadable']
            continue
        issues = [key for key in ('title', 'language', 'struct_tree', 'marked') if row[key] is not True]
        if not row['pages'] or row['pages_with_extractable_text'] != row['pages']:
            issues.append('review_page_text')
        if issues:
            missing[path] = issues
    return dict(total=len(rows), public_matches=len(rows)-len(unmatched),
                publication_issues=unmatched, structural_review=missing)


def collect_documents():
    root = Path('docs')
    tracked = subprocess.check_output(['git', 'ls-files', '-z', '--', 'docs']).decode('utf8')
    paths = [Path(p) for p in tracked.split('\0') if p.lower().endswith('.pdf')]
    baseline = json.loads((root / 'project/evidence/BKL-050-PUBLISHED-PAIRS-2026-12-31.json').read_bytes())
    reviewed = [r['route'] for r in baseline['results'] if r['route'].lower().endswith('.pdf')]
    if len(set(reviewed)) != len(reviewed) or set(reviewed) != {p.relative_to(root).as_posix() for p in paths}:
        raise ValueError('Review changes to the PDF inventory')
    api = runpy.run_path(str(Path(__file__).with_name('audit-bkl050-pdf.py')))
    opener = api['build_opener'](api['NoRedirect']())
    rows = []
    for path in paths:
        if path.resolve() != path.absolute():
            raise ValueError('Linked PDF')
        row = api['inspect_pdf'](path, root)
        row['public'] = api['published_copy'](path, root, opener)
        rows.append(row)
    return rows, set(reviewed)


def evaluate(revision, roadmap, raw, published, catalog, transfer, documents, weather):
    if (raw['revision'] != revision or type(raw['exact_match']) is not bool
            or raw['tracked_raw'] <= 0 or set(published) != set(PROJECTIONS)):
        raise ValueError('Missing or inconsistent evidence')
    drift = raw['manifest_scope_drift_sessions']
    if type(drift) is not int or drift < 0:
        raise ValueError('Invalid manifest scope count')
    pdf = document_review(*documents)
    pending = dependencies(roadmap)
    packages = package_review(catalog, transfer)
    blockers = []
    if pending:
        blockers.append('open_roadmap_dependencies')
    if not raw['exact_match']:
        blockers.append('raw_integrity')
    if drift:
        blockers.append('manifest_scope')
    if pdf['publication_issues']:
        blockers.append('pdf_publication')
    if pdf['structural_review']:
        blockers.append('pdf_structure_review')
    if packages['pending']:
        blockers.append('session_packages')
    if weather['omitted'] or weather['awaiting_csv']:
        blockers.append('weather_source_gap')
    if not all(value is True for value in published.values()):
        blockers.append('published_projection')
    return dict(revision=revision, open_items=pending, packages=packages, weather=weather, documents=pdf, raw=raw, published=published,
                findings=blockers, scope='Indicators only. No PDF/UA, WCAG, Q10 or Owner acceptance decision.')


def weather_projection(root):
    generator = runpy.run_path(str(Path(__file__).with_name('generate-allsky-night-weather.py')))
    nights, csv_keys, omitted = generator['collect_nights'](root)
    if not nights:
        raise ValueError('Empty weather catalog')
    # Q3-WX-01 still needs samples if the historical JSON changes or disappears.
    evidence = dict(nights=len(nights), csv_nights=len(csv_keys), omitted=omitted,
                    awaiting_csv=sorted({'20261215'} - csv_keys))
    return json.dumps({'schema_version': 1, 'nights': nights}, allow_nan=False).encode(), evidence


def transfer_bytes():
    # The transfer file is ignored by Git and written only during the Pages build.
    # Run the same projection in memory, even when a stale local copy exists.
    script = """
        import {readFile} from 'node:fs/promises';
        import {projectCatalogPackages} from './.github/scripts/session-package-transfer.mjs';
        const catalog = JSON.parse(await readFile('docs/data/scientific-session-catalog.json', 'utf8'));
        process.stdout.write(JSON.stringify(await projectCatalogPackages('.', catalog)));
    """
    return subprocess.check_output(['node', '--input-type=module', '-e', script])


def main():
    revision = git('rev-parse', 'HEAD')
    if git('status', '--porcelain', '--untracked-files=no') or revision != remote():
        raise ValueError('Use a clean checkout at current main')
    for projection in TRACKED_GENERATORS:
        subprocess.run(['node', f'.github/scripts/generate-{projection}.mjs', '--check'],
                       check=True, stdout=sys.stderr)
    check = subprocess.run([sys.executable, '.github/scripts/audit-bkl050-raw-integrity.py'],
                           stdout=subprocess.PIPE)
    raw = json.loads(check.stdout)
    if check.returncode != int(not raw['exact_match']):
        raise ValueError('Unexpected RAW audit status')
    weather_data, weather = weather_projection(Path.cwd())
    published = {}
    local = {}
    for projection in PROJECTIONS:
        name = projection + '.json'
        data = (weather_data if projection == WEATHER
                else transfer_bytes() if projection == 'session-package-transfer'
                else (Path('docs/data') / name).read_bytes())
        local[projection] = json.loads(data)
        response = requests.get(BASE + name, timeout=30, allow_redirects=False)
        published[projection] = compare(response, data)
    report = evaluate(revision, local['roadmap'], raw, published,
                      local['scientific-session-catalog'], local['session-package-transfer'], collect_documents(), weather)
    if remote() != revision or git('rev-parse', 'HEAD') != revision or git('status', '--porcelain', '--untracked-files=no'):
        raise ValueError('Revision changed during collection')
    report['checked_utc'] = datetime.now(timezone.utc).isoformat()
    print(json.dumps(report, indent=2))
    return int(bool(report['findings']))


if __name__ == '__main__':
    try:
        result = main()
    except (OSError, ValueError, KeyError, TypeError, requests.RequestException, subprocess.CalledProcessError) as error:
        print('Incomplete preflight:', error, file=sys.stderr)
        result = 2
    sys.exit(result)
