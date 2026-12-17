"""Read the archive and coordinator identities within one Windows custody scope."""

from contextlib import ExitStack, contextmanager
from hashlib import sha256
import json
from pathlib import Path
import runpy
import socket
import sys


HERE = Path(__file__).resolve().parent
OBSERVER = HERE.parent / 'BKL046-051-R4-Osservatore-Sotto-Handle-20261209' / 'osserva.py'
OBSERVER_SHA = '81a6e9ba3fd94fa1a897b9005c501d641df5f6d86698cf6bde3ac876ed7a527b'
CANONICAL_ARCHIVE = Path('O:/dsg-shared-r4-permanent-v3')


def load_observer():
    raw = OBSERVER.read_bytes()
    if sha256(raw).hexdigest() != OBSERVER_SHA:
        raise ValueError('R4_ARCHIVE_CUSTODY_OBSERVER_PIN')
    return runpy.run_path(str(OBSERVER))


def hold_directories(api, types, stack, leaf):
    result = []
    for path in (*reversed(leaf.parents), leaf):
        # FILE_LIST_DIRECTORY participates in sharing, unlike metadata-only access.
        handle = api.open(path, 0x81, 3, 0x02000000)
        stack.callback(api.close_handle, handle)
        attrs = api.info(handle, 0, types['BasicInfo']).attributes
        if not attrs & 0x10 or attrs & 0x400:
            raise ValueError('R4_ARCHIVE_CUSTODY_DIRECTORY_TYPE')
        result.append(handle)
    return tuple(result)


@contextmanager
def custody(observer, types, state, chain, lock_identity, archive, archive_identity):
    api = types['WindowsFiles']()
    encode = types['identity_record']
    if not archive.is_absolute() or archive == state or state in archive.parents:
        raise ValueError('R4_ARCHIVE_CUSTODY_PATH')
    with observer['held_observer'](types, state, chain, lock_identity) as observe, ExitStack() as held:
        state_handles = hold_directories(api, types, held, state)
        if tuple(map(api.identity, state_handles)) != chain:
            raise ValueError('R4_ARCHIVE_CUSTODY_STATE_IDENTITY')
        handles = hold_directories(api, types, held, archive)
        archive_chain = tuple(map(api.identity, handles))
        if archive_chain[-1] != archive_identity or len({part[0] for part in archive_chain}) != 1:
            raise ValueError('R4_ARCHIVE_CUSTODY_IDENTITY')

        def verify_archive():
            if tuple(map(api.identity, handles)) != archive_chain:
                raise ValueError('R4_ARCHIVE_CUSTODY_DRIFT')

        def read(leaves, read_policy):
            verify_archive()
            report = observe(leaves, read_policy)
            verify_archive()
            report['live'] = {
                'host': socket.gethostname().upper(), 'root': str(state.parent),
                'stateChain': list(map(encode, chain)), 'lock': encode(lock_identity),
                'archive': encode(archive_chain[-1]), 'lockHeld': True,
                'lockReadonly': report['custody']['lockReadonly'], 'activeRecord': report['custody']['activeRecord'],
            }
            return report

        yield read


def inspect_canonical():
    if socket.gethostname().upper() != 'DSG-SHARED':
        raise ValueError('R4_ARCHIVE_CUSTODY_HOST')
    observer = load_observer()
    types, binding, baseline, proposal = observer['inputs']()
    pins = proposal['archiveObserver']
    state = binding['CANONICAL']
    decode = binding['decode_identity']
    chain = tuple(map(decode, pins['stateIds']))
    lock_identity = decode(pins['lockId'])
    archive_identity = decode(pins['archiveId'])
    leaves = tuple(row['relativePath'] for row in baseline['publicationInventory']) + observer['EXTRA_FILES']
    with custody(observer, types, state, chain, lock_identity, CANONICAL_ARCHIVE, archive_identity) as read:
        report = read(leaves, lambda: observer['machine_policy'](binding))
        if report['observed']['CURRENT.json'] != baseline['previousFiles']['CURRENT.json']['sha256']:
            raise ValueError('R4_ARCHIVE_CUSTODY_BASELINE_CHANGED')
    return {'snapshot': report, 'custodyReleased': True, 'authorization': False, 'admissionRequested': False}


if __name__ == '__main__':
    if sys.argv[1:] != ['--inspect-canonical']:
        raise SystemExit('Use --inspect-canonical for the pinned namespace.')
    print(json.dumps(inspect_canonical(), sort_keys=True))
