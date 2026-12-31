"""Rehearse the August 31 package with a disposable local-only Git remote."""
import argparse
import hashlib
import runpy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SID = '2026-08-31_2026-09-01'
PACKAGE = f'data/sessions/2026/08/{SID}'
REPORT = f'docs/session-reports/2026/08/{SID}'
MANIFEST = PACKAGE + '/manifest.json'
SCRIPTS = '.github/scripts/'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args], stderr=subprocess.PIPE)


def oid(repo, *args):
    return git(repo, *args).decode().strip()


def receipt(repo, state, verified):
    code = """
        import {projectSessionPackage} from './.github/scripts/session-package-transfer.mjs';
        console.log(JSON.stringify(await projectSessionPackage('.',process.argv[1])));
    """
    data = json.loads(subprocess.check_output(
        ['node', '--input-type=module', '-e', code, SID], cwd=repo))
    require(data['state'] == state and data['verifiedFileCount'] == verified, 'Unexpected receipt')
    return data['fileCount']


def retained_candidate(before, declaration, revision):
    historical = 'c73ea2f795472b34bb538840b96aa4f2d2e0585a'
    git(ROOT, 'merge-base', '--is-ancestor', historical, revision)
    old = git(ROOT, 'show', historical + ':' + PACKAGE + '/normalized/session-metrics.json')
    require(len(old) == declaration['size_bytes'] and
            hashlib.sha256(old).hexdigest() == declaration['sha256'], 'Historical metrics mismatch')
    document = json.loads(before)
    require('historical_derivatives' not in document and document['files'].count(declaration) == 1,
            'Ambiguous historical entry')
    document['files'].remove(declaration)
    document['historical_derivatives'] = [{'revision': historical, 'declaration': declaration}]
    candidate = (ROOT / MANIFEST).read_bytes()
    require(json.loads(candidate) == document, 'Unexpected manifest changes')
    return candidate


def check_history(revision, candidate):
    # Overlay just the proposed manifest in memory. Use the actual, unchanged
    # regression contract over all tracked sessions and report folders.
    audit = runpy.run_path(str(ROOT / SCRIPTS / 'audit-bkl050-raw-integrity.py'))
    listing = git(ROOT, 'ls-tree', '-rz', revision, '--', 'data/sessions', 'docs/session-reports')
    tree = {}
    for item in listing.split(b'\0'):
        if item:
            meta, name = item.split(b'\t', 1)
            mode, kind, oid = meta.split()
            require(kind == b'blob' and mode in (b'100644', b'100755'), 'Unexpected tree entry')
            tree[name.decode()] = oid.decode()
    with subprocess.Popen(['git', 'cat-file', '--batch'], cwd=ROOT, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as proc:
        def read(oid):
            return candidate if oid == 'candidate' else audit['read_blob'](proc, oid)

        baseline = audit['load_baseline']()
        original = audit['scan'](tree, read, baseline)
        tree[MANIFEST] = 'candidate'
        proposed = audit['scan'](tree, read, baseline)
        proc.stdin.close()
        require(proc.wait() == 0, 'Unable to read repository blobs')
    require(proposed['regression']['passed'], 'Migrated regression failed')
    require(original['counts'] == proposed['counts'] and original['tracked_raw'] == proposed['tracked_raw'],
            'RAW results changed')
    expected = dict(proposed['regression'], passed=False, manifest_scope_drift_sessions=1)
    require(original['regression'] == expected, 'Review changed manifest contract')
    return dict(tracked_raw=original['tracked_raw'], initial_regression=False,
                retained_regression=True, scope_changes=0)


def rehearse(work, retain):
    remote, repo = work / 'local.git', work / 'checkout'
    git(work, 'init', '--bare', '--initial-branch=main', str(remote))
    git(work, 'clone', str(remote), str(repo))
    require(oid(repo, 'remote', 'get-url', '--push', 'origin') == str(remote), 'Unexpected destination')
    git(repo, 'config', 'user.name', 'BKL050 fixture')
    git(repo, 'config', 'user.email', 'fixture@example.invalid')
    git(repo, 'config', 'core.autocrlf', 'false')
    revision = '7b8cf618410c12c330fe3ecd0f36b06859039ffa'
    paths = oid(ROOT, 'ls-tree', '-r', '--name-only', revision, '--', PACKAGE, REPORT).splitlines()
    require(len(paths) == 12, 'Review source inventory')
    for path in paths + ['.gitattributes', SCRIPTS + 'validate-session-promotion.ps1',
                         SCRIPTS + 'session-package-transfer.mjs']:
        target = repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / path).read_bytes() if path.startswith(SCRIPTS) else
                           git(ROOT, 'show', revision + ':' + path))
    git(repo, 'add', '.')
    git(repo, 'commit', '-qm', 'Frozen package and report')
    git(repo, 'push', 'origin', 'main')
    base = oid(repo, 'rev-parse', 'HEAD')
    for path in paths:
        require(oid(repo, 'rev-parse', base + ':' + path) == oid(ROOT, 'rev-parse', revision + ':' + path),
                'Fixture blob differs from source')
    require(receipt(repo, 'INVALID', 0) == 8, 'Unexpected historical declaration count')
    spec = importlib.util.spec_from_file_location('promotion', ROOT / SCRIPTS / 'promote-session-package.py')
    promotion = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(promotion)
    rejected = subprocess.run(['pwsh', '-NoProfile', '-File', SCRIPTS + 'validate-session-promotion.ps1',
                               '-SessionId', SID, '-Root', PACKAGE, '-BaseRef', base],
                              cwd=repo, capture_output=True)
    require(rejected.returncode != 0 and b'Manifest size mismatch' in rejected.stderr
            and b'normalized/session-metrics.json' in rejected.stderr, 'Unexpected baseline validation')
    git(repo, 'switch', '-qc', 'fixture')
    manifest = repo / MANIFEST
    before = manifest.read_bytes()
    lines = before.splitlines(keepends=True)
    removed = [line for line in lines if b'normalized' in line]
    require(len(removed) == 1, 'Unexpected manifest format')
    entry = json.loads(removed[0].strip().rstrip(b','))
    require(entry['path'].replace('\\', '/') == 'normalized/session-metrics.json' and
            entry['sha256'] == '4b0b8fb10c6994ef2773a391a1b376d75cb42ee19960fc7f44697d38a4aa3646',
            'Historical declaration changed')
    candidate = retained_candidate(before, entry, revision) if retain else before.replace(removed[0], b'')
    manifest.write_bytes(candidate)
    review = check_history(revision, candidate) if retain else None
    git(repo, 'commit', '-qam', 'Fixture only: separate derived metrics')
    source = oid(repo, 'rev-parse', 'HEAD')
    git(repo, 'switch', '-q', 'main')
    (repo / 'concurrent.txt').write_bytes(b'other work\n')
    git(repo, 'add', 'concurrent.txt')
    git(repo, 'commit', '-qm', 'Concurrent update')
    git(repo, 'push', 'origin', 'main')
    concurrent = oid(repo, 'rev-parse', 'HEAD')
    head = promotion.promote(repo, SID, source)
    require(oid(remote, 'rev-parse', 'main') == head, 'Local promotion failed')
    for parent in (concurrent, source):
        git(repo, 'merge-base', '--is-ancestor', parent, head)
    require(oid(repo, 'diff', '--name-only', concurrent, head) == MANIFEST, 'Unexpected changed paths')
    require(promotion.promote(repo, SID, source) == head, 'Retry changed head')
    git(repo, 'switch', '-q', '--detach', head)
    if retain:
        promoted = json.loads(git(repo, 'show', head + ':' + MANIFEST))
        require(promoted == json.loads(candidate), 'Retained history lost during promotion')
        require(promoted['historical_derivatives'][0]['declaration'] == entry, 'Declaration changed')
    require(receipt(repo, 'VERIFIED', 7) == 7, 'Incomplete fixture')
    subprocess.run(['pwsh', '-NoProfile', '-File', SCRIPTS + 'validate-session-promotion.ps1',
                    '-SessionId', SID, '-Root', PACKAGE, '-BaseRef', concurrent,
                    '-ChangedPaths', MANIFEST], cwd=repo, check=True, stdout=subprocess.PIPE)
    git(repo, 'revert', '--no-edit', '-m', '1', head)
    require(oid(repo, 'rev-parse', 'HEAD^{tree}') == oid(repo, 'rev-parse', concurrent + '^{tree}'),
            'Rollback tree mismatch')
    require(receipt(repo, 'INVALID', 0) == 8, 'Original state not restored')
    result = dict(revision=revision, manifest_sha256=hashlib.sha256(before).hexdigest(),
                          unchanged_package_and_report_files=len(paths)-1, verified_in_fixture=7,
                          ancestry=True, retry_same_head=True, rollback_tree_identical=True,
                          original_state='INVALID', scope='disposable local Git repositories only')
    if retain:
        result['retained_history'] = review
        result['historical_revision'] = promoted['historical_derivatives'][0]['revision']
        result['declaration_preserved'] = True
    print(json.dumps(result))


if __name__ == '__main__':
    for name in list(os.environ):
        if name.startswith('GIT_'):
            del os.environ[name]
    os.environ['GIT_ALLOW_PROTOCOL'] = 'file'
    os.environ['GIT_CONFIG_NOSYSTEM'] = '1'
    os.environ['GIT_CONFIG_GLOBAL'] = os.devnull
    os.environ['GIT_TERMINAL_PROMPT'] = '0'
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--retain-history', action='store_true', help='Requires full Git history')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='bkl050-august-') as directory:
        rehearse(Path(directory), True)
