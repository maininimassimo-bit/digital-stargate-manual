"""Observe both NTFS generations and the staged selector without writing."""
from contextlib import ExitStack, contextmanager
from hashlib import sha256
import json
from pathlib import Path
import runpy
import socket
import sys


WORKSPACE = Path(__file__).resolve().parents[1]
ROOT = Path(r'K:\DigitalStarGate\pixinsight-coordination-20261114-r1')
ARCHIVE = Path(r'O:\dsg-shared-r4-permanent-v3')
STAGED = '.r4-generation-selector.stage'


def load(relative, digest, execute=True):
    source = WORKSPACE / relative
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f'R4_OBSERVE_PIN: {source.name}')
    return runpy.run_path(str(source)) if execute else json.loads(raw)


def inputs():
    types = load('BKL046-051-R4-Descrittori-Generazioni-20261209/finali/pacchetto/coordinator.py',
                 '2c3c65e47fea06a86bdf2e6acbc0559d6e87469d1c4473c950880625b7e1bd76')
    directories = load('BKL046-051-R4-Custodia-Archivio-20261209/custodia.py',
                       'b01b34f8dd853d7cba6da10d595618ee98fa9f98d77d7bb53d8d3a8f496a67dd')
    return types, directories['hold_directories']


def identity(value):
    return [str(value[0]), value[1].hex()]


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def present(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return False
    return True


@contextmanager
def observe(root, archive, types, hold, historical=None):
    api = types['WindowsFiles']()
    states = (root / 'state', root / 'state-v2')
    with ExitStack() as stack:
        state_chains = [hold(api, types, stack, state) for state in states]
        archive_chain = hold(api, types, stack, archive)
        locks = []
        for state in states:
            handle = api.open(state / 'host.lock', 0x80000000, 0, 0)
            stack.callback(api.close_handle, handle)
            locks.append(handle)
        selector, stream = stack.enter_context(api.reader(root / STAGED))

        def lock_facts(handle):
            basic = api.info(handle, 0, types['BasicInfo'])
            standard = api.info(handle, 1, types['StandardInfo'])
            if (basic.attributes & 0x410 or standard.directory or standard.delete_pending or standard.links != 1
                    or not basic.attributes & 1):
                raise ValueError('R4_OBSERVE_LOCK_NOT_SEALED')
            return identity(api.identity(handle))

        def scan():
            old_chain, new_chain = [list(map(identity, map(api.identity, chain))) for chain in state_chains]
            old_lock, new_lock = map(lock_facts, locks)
            archive_id = identity(api.identity(archive_chain[-1]))
            if old_chain[:-1] != new_chain[:-1] or old_chain[-1] == new_chain[-1] or old_lock == new_lock:
                raise ValueError('R4_OBSERVE_GENERATION_IDENTITY')
            if historical is not None and (old_chain, old_lock, archive_id) != (
                    historical['stateIds'], historical['lockId'], historical['archiveId']):
                raise ValueError('R4_OBSERVE_HISTORICAL_IDENTITY')
            if any(present(state / 'active.json') for state in states) or present(root / 'GENERATION.json'):
                raise ValueError('R4_OBSERVE_LIVE_RESERVATION_OR_SELECTOR')
            expected = encode({'old': old_lock, 'new': new_lock})
            selected = identity(api.identity(selector))
            if selected[0] != old_lock[0] or selected in [old_lock, new_lock, *old_chain, new_chain[-1]]:
                raise ValueError('R4_OBSERVE_SELECTOR_IDENTITY')
            actual_sha = sha256(api.snapshot(selector, stream)[1]).hexdigest()
            if actual_sha != sha256(expected).hexdigest():
                raise ValueError('R4_OBSERVE_SELECTOR_CONTENT')
            return {'protocol': 'DSG_R4_GENERATION_HELD_OBSERVATION_V1', 'host': socket.gethostname().upper(),
                'root': str(root), 'state': str(states[1]), 'archive': archive_id, 'selectorId': selected,
                'selectorSha256': actual_sha, 'previousChain': old_chain, 'nextChain': new_chain,
                'previousLock': old_lock, 'nextLock': new_lock, 'previousHeld': True, 'nextHeld': True,
                'previousReadonly': True, 'nextReadonly': True, 'previousActive': False, 'nextActive': False}

        first = scan()
        if scan() != first:
            raise ValueError('R4_OBSERVE_CHANGED_UNDER_CUSTODY')
        yield first


def inspect():
    if socket.gethostname().upper() != 'DSG-SHARED':
        raise ValueError('R4_OBSERVE_HOST')
    types, hold = inputs()
    missing = [label for label, item in [('newGeneration', ROOT / 'state-v2'),
        ('newLock', ROOT / 'state-v2' / 'host.lock'), ('stagedSelector', ROOT / STAGED)] if not present(item)]
    with ExitStack() as stack:
        api = types['WindowsFiles']()
        hold(api, types, stack, ROOT / 'state')
        previous = ROOT / 'state' / 'host.lock'
        handle = api.open(previous, 0x80000000, 3, 0)
        stack.callback(api.close_handle, handle)
        if not api.info(handle, 0, types['BasicInfo']).attributes & 1:
            missing.append('previousLockNotSealed')
    if missing:
        return {'status': 'PREPARATION_REQUIRED', 'missing': missing, 'observation': None,
                'authorizesDeployment': False, 'admissionRequested': False}
    historical = load('BKL046-051-Common-F06-Custody-Rebind-20261209/riscontro-identita.json',
                      'a7075cb1c11b24ac60681ed0e6251eaf50f5d74f03d1eb208db5329296010dd7', False)['observed']
    with observe(ROOT, ARCHIVE, types, hold, historical) as observation:
        result = {'status': 'HELD_OBSERVATION_CAPTURED', 'observation': observation,
                  'observationSha256': sha256(encode(observation)).hexdigest(),
                  'authorizesDeployment': False, 'admissionRequested': False}
    return {**result, 'custodyReleased': True}


if __name__ == '__main__':
    if sys.argv[1:] != ['--inspect']:
        raise SystemExit('Use --inspect on DSG-Shared.')
    print(encode(inspect()).decode())
