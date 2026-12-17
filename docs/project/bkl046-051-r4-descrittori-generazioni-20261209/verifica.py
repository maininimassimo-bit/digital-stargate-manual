"""Check both candidate entry paths against a real local NTFS fixture."""
from contextlib import nullcontext
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tempfile
from unittest.mock import patch
import winreg

HOME = Path(__file__).resolve().parent
PACKAGE = HOME / 'finali/pacchetto'
PREVIOUS = HOME.parent / 'BKL046-051-R4-Passaggio-Due-Generazioni-20261209/verifica.py'


def pin(identity):
    return [str(identity[0]), identity[1].hex()]


def backup_fixture(case, entry_path):
    with tempfile.TemporaryDirectory(prefix='r4-entry-', dir=HOME) as folder:
        root = Path(folder)
        old = root / 'state'
        new = root / 'state-v2'
        selector = root / 'GENERATION.json'
        for state in (old, new):
            state.mkdir()
            (state / 'host.lock').touch()
        entry = runpy.run_path(str(PACKAGE / 'coordinator.py'))
        globals_ = entry['installed_registry_scope'].__globals__
        policy = entry['pinned_registry_module']('registry_binding.py')
        old_tools = runpy.run_path(str(PREVIOUS))
        readonly, _ = old_tools['load_tools']()
        api = entry['WindowsFiles']()
        old_chain, old_lock = policy['identity_fields'](api, old, entry)
        new_chain, new_lock = policy['identity_fields'](api, new, entry)
        observer = {'protocol': 'DSG_R4_ARCHIVE_OBSERVER_V1', 'stateIds': list(map(pin, new_chain)),
                    'lockId': pin(new_lock), 'archiveId': pin(new_chain[-1])}
        data = json.dumps({'archiveObserver': observer}).encode()
        (root / 'CURRENT.json').write_bytes(data)
        digest = sha256(data).hexdigest()
        selector_bytes = json.dumps({'old': pin(old_lock), 'new': pin(new_lock)}).encode()
        selector.write_bytes(selector_bytes)
        with api.reader(selector) as (handle, stream):
            selector_id = api.snapshot(handle, stream)[0][0]
        if case == 'previousActive':
            (old / 'active.json').write_bytes(b'{"reservation":"retained-old"}')
        if case == 'selectorChanged':
            selector.write_bytes(selector_bytes + b' ')
        if case == 'selectorReplaced':
            selector.rename(selector.with_suffix('.previous'))
            selector.write_bytes(selector_bytes)
        if case == 'bindingChanged':
            selector_bytes = json.dumps({'old': pin(old_lock), 'new': pin(old_lock)}).encode()
            selector.write_bytes(selector_bytes)
        if case == 'currentChanged':
            (root / 'CURRENT.json').write_bytes(data + b' ')
        registry_binding = {'protocol': policy['SCHEMA'], 'statePath': str(new),
                            'stateChain': list(map(pin, new_chain)), 'lock': pin(new_lock), 'currentSha256': digest}
        generation = {'protocol': policy['GENERATION_SCHEMA'], 'next': registry_binding,
                      'previousChain': list(map(pin, old_chain)), 'previousLock': pin(old_lock),
                      'selectorId': pin(selector_id), 'selectorSha256': sha256(selector_bytes).hexdigest()}
        raw = json.dumps(registry_binding if case == 'historicalPolicy' else generation)

        def relocate(module):
            module.update(CANONICAL=new, PREDECESSOR=old, SELECTOR=selector)
            return module

        def pinned(leaf):
            loaded = load_pinned(leaf)
            return relocate(loaded) if leaf == 'registry_binding.py' else loaded

        def read_registry(key, name):
            if name != policy['REGISTRY_VALUE']:
                raise ValueError('Unexpected machine registry value')
            return raw, winreg.REG_SZ

        # Substitute only the test policy location and value provider. The candidate
        # still decodes, pins and checks native handles using its normal entry code.
        load_pinned = globals_['pinned_registry_module']
        globals_['pinned_registry_module'] = pinned
        old_path = old / 'host.lock'
        try:
            if case != 'previousOpen':
                old_tools['stamp'](api, entry, old_path, readonly, True)
            with patch.object(winreg, 'OpenKey', return_value=nullcontext(object())), \
                    patch.object(winreg, 'QueryValueEx', side_effect=read_registry):
                if entry_path == 'guardedF06':
                    guarded = runpy.run_path(str(PACKAGE / 'f06-release-v1/guarded-entry.py'))
                    guarded['module']('coordinator-wire.py')
                    # The guarded entry actually reloads and validates the common
                    # coordinator bytes. Relocate its pin loader within the test.
                    common = guarded['common_registry_scope']
                    compile_exec = exec

                    def fixture_exec(code, namespace, *args):
                        compile_exec(code, namespace, *args)
                        loader = namespace['pinned_registry_module']
                        namespace['pinned_registry_module'] = lambda leaf: (
                            relocate(loader(leaf)) if leaf == 'registry_binding.py' else loader(leaf)
                        )

                    with patch.dict(common.__globals__, {'exec': fixture_exec}):
                        scope = common(digest)
                else:
                    scope = entry['installed_registry_scope'](digest)
                with scope(new) as verify:
                    handle = api.open(new / 'host.lock', 0xC0000000, 0, 0)
                    try:
                        verify(handle)
                        try:
                            unexpected = api.open(old_path, 0xC0000000, 0, 0)
                        except OSError as error:
                            if error.winerror not in {5, 32}:
                                raise
                        else:
                            api.close_handle(unexpected)
                            raise ValueError('Previous generation opened during candidate scope')
                    finally:
                        api.close_handle(handle)
            return 'NEW_LOCK_BOUND'
        except ValueError as error:
            return str(error)
        finally:
            old_tools['stamp'](api, entry, old_path, readonly, False)


def archive_observer():
    guardian = PACKAGE / 'coordinator.py'
    modules = runpy.run_path(str(guardian))
    observe = modules['observations_from_current']
    with tempfile.TemporaryDirectory(prefix='r4-observer-', dir=HOME) as folder:
        root = Path(folder)
        new_state = root / 'state-v2'
        identities = [['101', f'{index:032x}'] for index in range(1, len(new_state.parts) + 1)]
        current = {'protocol': 'DSG_PI_COMMON_COORDINATION_R4', 'state': 'COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS',
                   'identityProtocol': 'DSG_PARENT_IDENTITY_FD3_V2', 'root': str(root),
                   'newScientificPlanBindingRequired': True, 'recoveryOrAutomaticRetryProvided': False,
                   'reviewedGuardianSha256': sha256(guardian.read_bytes()).hexdigest(),
                   'archiveObserver': {'protocol': 'DSG_R4_ARCHIVE_OBSERVER_V1', 'stateIds': identities,
                                       'lockId': ['101', '1' * 32], 'archiveId': ['102', '2' * 32]}}
        def verify(state, archive, archive_id, operation, reservation, *, state_ids, lock_id):
            if state != new_state or archive != root / 'archive' or len(state_ids) != len(identities):
                raise ValueError('Observer did not pass the new state and full chain')
            return 'NEW_STATE_RESOLVED'

        with patch.dict(observe.__globals__, {'classify_archive_release': verify}):
            for name in ('state-v2', 'state'):
                data = json.dumps({**current, 'sharedState': str(root / name)}).encode()
                (root / 'CURRENT.json').write_bytes(data)
                try:
                    result = observe(sha256(data).hexdigest(), 'fixture', 'fixture',
                                     common_root=root, archive_root=root / 'archive', guardian_path=guardian)
                except ValueError as error:
                    if name != 'state' or str(error) != 'ARCHIVE_OBSERVER_CURRENT_SCOPE':
                        raise
                else:
                    if name != 'state-v2' or result != 'NEW_STATE_RESOLVED':
                        raise ValueError('Archive observer accepted historical state')
    return {'newStateResolved': True, 'historicalStateRejected': True}


def main():
    if sha256(PREVIOUS.read_bytes()).hexdigest() != '3f77f22f2b1b2b82c5ed01fcdf674d021cbad87ab4daacf44c3de084c17b7ceb':
        raise ValueError('Previous harness pin')
    cases = {'ready': 'NEW_LOCK_BOUND', 'previousOpen': 'R4_GENERATION_PREVIOUS_NOT_SEALED',
             'previousActive': 'R4_GENERATION_PREVIOUS_RESERVATION_PRESENT',
             'selectorChanged': 'R4_GENERATION_SELECTOR_CHANGED', 'selectorReplaced': 'R4_GENERATION_SELECTOR_CHANGED',
             'bindingChanged': 'R4_GENERATION_SELECTOR_BINDING', 'currentChanged': 'R4_REGISTRY_CURRENT_CHANGED',
             'historicalPolicy': 'R4_GENERATION_POLICY_SCHEMA'}
    result = {}
    for entry in ('common', 'guardedF06'):
        result[entry] = {}
        for case, expected in cases.items():
            value = backup_fixture(case, entry)
            if value != expected:
                raise ValueError(f'{entry}/{case}: expected {expected}, got {value}')
            result[entry][case] = value
    print(json.dumps({'entries': result, 'archiveObserverScope': archive_observer(), 'productionRegistryAccessed': False,
                      'nativeAdmission': False, 'pixInsightStarted': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
