"""Read-only preflight for BKL-050. Never grants acceptance. Run from a clean checkout."""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

BASE = 'https://maininimassimo-bit.github.io/digital-stargate-manual/data/'
PROJECTIONS = ('roadmap', 'scientific-platform-status', 'session-package-transfer')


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


def evaluate(revision, roadmap, raw, published):
    if (raw['revision'] != revision or type(raw['exact_match']) is not bool
            or raw['tracked_raw'] <= 0 or set(published) != set(PROJECTIONS)):
        raise ValueError('Missing or inconsistent evidence')
    pending = dependencies(roadmap)
    blockers = []
    if pending:
        blockers.append('open_roadmap_dependencies')
    if not raw['exact_match']:
        blockers.append('raw_integrity')
    if not all(value is True for value in published.values()):
        blockers.append('published_projection')
    return dict(revision=revision, open_items=pending, raw=raw, published=published,
                findings=blockers, scope='Preflight only. No Q10 or Owner acceptance decision.')


def main():
    revision = git('rev-parse', 'HEAD')
    if git('status', '--porcelain', '--untracked-files=no') or revision != remote():
        raise ValueError('Use a clean checkout at current main')
    for projection in PROJECTIONS:
        subprocess.run(['node', f'.github/scripts/generate-{projection}.mjs', '--check'],
                       check=True, stdout=sys.stderr)
    check = subprocess.run([sys.executable, '.github/scripts/audit-bkl050-raw-integrity.py'],
                           stdout=subprocess.PIPE)
    raw = json.loads(check.stdout)
    if check.returncode != int(not raw['exact_match']):
        raise ValueError('Unexpected RAW audit status')
    published = {}
    for projection in PROJECTIONS:
        name = projection + '.json'
        response = requests.get(BASE + name, timeout=30, allow_redirects=False)
        published[projection] = compare(response, (Path('docs/data') / name).read_bytes())
    report = evaluate(revision, json.loads(Path('docs/data/roadmap.json').read_bytes()), raw, published)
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
