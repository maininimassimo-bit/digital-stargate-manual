"""Rehearse the August 31 package with a disposable local-only Git remote."""
import hashlib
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


def rehearse(work):
    remote, repo = work / 'local.git', work / 'checkout'
    git(work, 'init', '--bare', '--initial-branch=main', str(remote))
    git(work, 'clone', str(remote), str(repo))
    require(oid(repo, 'remote', 'get-url', '--push', 'origin') == str(remote), 'Unexpected destination')
    git(repo, 'config', 'user.name', 'BKL050 fixture')
    git(repo, 'config', 'user.email', 'fixture@example.invalid')
    git(repo, 'config', 'core.autocrlf', 'false')
    revision = oid(ROOT, 'rev-parse', 'HEAD')
    paths = oid(ROOT, 'ls-tree', '-r', '--name-only', revision, '--', PACKAGE, REPORT).splitlines()
    require(len(paths) == 12, 'Review source inventory')
    for path in paths + ['.gitattributes', SCRIPTS + 'validate-session-promotion.ps1',
                         SCRIPTS + 'session-package-transfer.mjs']:
        target = repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(git(ROOT, 'show', revision + ':' + path))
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
    manifest.write_bytes(before.replace(removed[0], b''))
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
    require(receipt(repo, 'VERIFIED', 7) == 7, 'Incomplete fixture')
    subprocess.run(['pwsh', '-NoProfile', '-File', SCRIPTS + 'validate-session-promotion.ps1',
                    '-SessionId', SID, '-Root', PACKAGE, '-BaseRef', concurrent,
                    '-ChangedPaths', MANIFEST], cwd=repo, check=True, stdout=subprocess.PIPE)
    git(repo, 'revert', '--no-edit', '-m', '1', head)
    require(oid(repo, 'rev-parse', 'HEAD^{tree}') == oid(repo, 'rev-parse', concurrent + '^{tree}'),
            'Rollback tree mismatch')
    require(receipt(repo, 'INVALID', 0) == 8, 'Original state not restored')
    print(json.dumps(dict(revision=revision, manifest_sha256=hashlib.sha256(before).hexdigest(),
                          unchanged_package_and_report_files=len(paths)-1, verified_in_fixture=7,
                          ancestry=True, retry_same_head=True, rollback_tree_identical=True,
                          original_state='INVALID', scope='disposable local Git repositories only')))


if __name__ == '__main__':
    for name in list(os.environ):
        if name.startswith('GIT_'):
            del os.environ[name]
    os.environ['GIT_ALLOW_PROTOCOL'] = 'file'
    os.environ['GIT_CONFIG_NOSYSTEM'] = '1'
    os.environ['GIT_CONFIG_GLOBAL'] = os.devnull
    os.environ['GIT_TERMINAL_PROMPT'] = '0'
    with tempfile.TemporaryDirectory(prefix='bkl050-august-') as directory:
        rehearse(Path(directory))
