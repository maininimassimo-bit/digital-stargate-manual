"""Run the R4 two-generation cutover experiment in disposable C: replicas."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / 'BKL046-051-R4-Baseline-Installazione-20261209/originali/coordinator.py'
NEW = ROOT.parent / 'BKL046-051-Common-F06-Custody-Rebind-20261209/pacchetto/coordinator.py'
PREVIOUS = ROOT.parent / 'BKL046-051-R4-Collaudo-Cutover-20261209/collaudo.py'
PHASES = ('beforeSeal', 'afterSeal', 'afterPublish', 'afterEnable')
OP = 'f11e0000000000000000000000000001'


def load_tools():
    import hashlib
    if hashlib.sha256(PREVIOUS.read_bytes()).hexdigest() != '08c2b9d9a6787c50ee2f10dbb0b2d53fc890cb5b5d9e059b468d348d60713fc9':
        raise ValueError('Previous harness pin')
    previous = runpy.run_path(str(PREVIOUS))
    previous['pinned'](OLD, previous['OLD'])
    previous['pinned'](NEW, previous['NEW'])
    return previous['readonly'], runpy.run_path(str(NEW))


def paths(root):
    root = root.resolve(strict=True)
    if root.parent != ROOT or ROOT.drive.upper() != 'C:' or not root.name.startswith('fixture-'):
        raise ValueError('Expected an isolated local fixture')
    return root / 'old/state/host.lock', root / 'new/state/host.lock', root / 'selector.json'


def lock_identity(api, handle):
    volume, identifier = api.identity(handle)
    return [str(volume), identifier.hex()]


def publication(api, old_handle, new_handle):
    return {'old': lock_identity(api, old_handle), 'new': lock_identity(api, new_handle)}


def stamp(api, types, path, readonly, enabled):
    handle = api.open(path, 0x80000180, 0, 0)
    try:
        readonly(api, handle, types, enabled)
    finally:
        api.close_handle(handle)


def worker(root, phase):
    old, new, selector = paths(root)
    readonly, types = load_tools()
    api = types['WindowsFiles']()
    old_handle = api.open(old, 0xC0000000, 0, 0)
    new_handle = api.open(new, 0x80000180, 0, 0)
    expected = publication(api, old_handle, new_handle)
    if phase == 'beforeSeal':
        os._exit(73)
    readonly(api, old_handle, types, True)
    if phase == 'afterSeal':
        os._exit(73)
    pending = selector.with_suffix('.next')
    with pending.open('x', encoding='utf-8') as stream:
        json.dump(expected, stream)
        stream.flush()
        os.fsync(stream.fileno())
    pending.replace(selector)
    if phase == 'afterPublish':
        os._exit(73)
    readonly(api, new_handle, types, False)
    os._exit(73)


def historical_probe(old):
    # Load the historical executable from the replica so its globals remain local.
    source = old.parent.parent / 'coordinator.py'
    module = runpy.run_path(str(source))
    lease = module['Lease']('BKL-051', OP, old.parent, lambda: [])
    try:
        try:
            lease.acquire()
        except OSError as error:
            if (old.parent / 'active.json').exists():
                raise ValueError('Denied legacy lease wrote active.json')
            return error.winerror or error.errno
        record = json.loads((old.parent / 'active.json').read_bytes())
        if record['operation'] != OP:
            raise ValueError('Unexpected fixture lease')
        lease.release_after_exit(0)
        if (old.parent / 'active.json').exists():
            raise ValueError('Fixture lease was not cleared')
        return 0
    finally:
        lease.close_handle()


def new_probe(api, types, old, new, selector):
    if not selector.is_file():
        return 'SELECTOR_REJECTED'
    old_handle = api.open(old, 0x80, 7, 0)
    new_handle = api.open(new, 0x80, 7, 0)
    try:
        expected = publication(api, old_handle, new_handle)
        if (expected['old'] == expected['new'] or
                json.loads(selector.read_bytes()) != expected or
                not api.info(old_handle, 0, types['BasicInfo']).attributes & 1):
            return 'SELECTOR_REJECTED'
        try:
            witness = api.open(new, 0xC0000000, 0, 0)
        except OSError as error:
            return error.winerror
        try:
            if lock_identity(api, witness) != expected['new']:
                raise ValueError('Acquired a different fixture lock')
            return 0
        finally:
            api.close_handle(witness)
    finally:
        api.close_handle(new_handle)
        api.close_handle(old_handle)


def verify():
    readonly, types = load_tools()
    api = types['WindowsFiles']()
    expected = [(0, 'SELECTOR_REJECTED'), (5, 'SELECTOR_REJECTED'), (5, 5), (5, 0)]
    results = {}
    for phase, wanted in zip(PHASES, expected):
        with tempfile.TemporaryDirectory(prefix='fixture-', dir=ROOT) as folder:
            root = Path(folder)
            old, new, selector = paths(root)
            for path in (old, new):
                path.parent.mkdir(parents=True)
                path.write_bytes(b'')
            (old.parent.parent / 'coordinator.py').write_bytes(OLD.read_bytes())
            try:
                stamp(api, types, new, readonly, True)
                process = subprocess.run(
                    [sys.executable, '-I', '-S', '-B', __file__, str(root), phase],
                    capture_output=True, timeout=15, check=False,
                )
                if process.returncode != 73 or process.stdout or process.stderr:
                    raise RuntimeError(f'{phase}: {process.returncode} {process.stderr!r}')
                observed = historical_probe(old), new_probe(api, types, old, new, selector)
                if observed != wanted:
                    raise ValueError(f'{phase}: expected {wanted}, got {observed}')
                results[phase] = {'legacyLease': observed[0], 'newLockOpen': observed[1]}
                if phase == 'afterEnable':
                    forged = json.loads(selector.read_bytes())
                    forged['new'] = forged['old']
                    selector.write_text(json.dumps(forged), encoding='utf-8')
                    if new_probe(api, types, old, new, selector) != 'SELECTOR_REJECTED':
                        raise ValueError('Selector accepted substituted lock identity')
            finally:
                for path in (old, new):
                    stamp(api, types, path, readonly, False)
    return {'phases': results, 'substitutedIdentityRejected': True, 'nativeAdmission': False,
            'canonicalRegistryAccessed': False, 'pixInsightStarted': False}


if __name__ == '__main__':
    if len(sys.argv) > 1:
        if sys.argv[2] not in PHASES:
            raise ValueError('Unknown phase')
        worker(Path(sys.argv[1]), sys.argv[2])
    else:
        print(json.dumps(verify(), indent=2, sort_keys=True))
