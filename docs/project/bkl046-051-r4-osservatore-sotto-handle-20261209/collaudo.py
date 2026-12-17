"""Exercise the locked observer in a disposable local NTFS directory."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from osserva import HERE, POLICY_ID, held_observer, inputs, sha


def must_fail(operation, error, expected):
    try:
        operation()
    except error as failure:
        if expected not in (str(failure), getattr(failure, 'winerror', None)):
            raise
    else:
        raise AssertionError(f'Expected failure: {expected}')


def main():
    types, binding, _, _ = inputs()
    api = types['WindowsFiles']()
    with TemporaryDirectory(prefix='replica-handle-', dir=HERE) as base:
        root = Path(base)
        state = root / 'state'
        state.mkdir()
        lock_path = state / 'host.lock'
        lock_path.touch()
        (root / 'CURRENT.json').write_bytes(b'current')
        chain, identity = binding['identity_fields'](api, state, types)

        def reenter():
            with held_observer(types, state, chain, identity):
                pass

        with held_observer(types, state, chain, identity) as observe:
            must_fail(reenter, OSError, 32)
            snapshot = observe(('CURRENT.json', 'nested/missing.json'), lambda: None)
            assert snapshot['observed'] == {'CURRENT.json': sha(b'current'),
                                            'nested/missing.json': None, POLICY_ID: None}
            assert snapshot['custody'] == {'lockReadonly': False, 'activeRecord': False,
                                           'lockIdentityMatches': True}
            (state / 'active.json').write_bytes(b'marker')
            assert observe(('CURRENT.json',), lambda: None)['custody']['activeRecord']
            policies = iter((None, sha(b'changed')))
            must_fail(lambda: observe(('CURRENT.json',), lambda: next(policies)),
                      ValueError, 'R4_OBSERVATION_CHANGED_UNDER_LOCK')
            must_fail(lambda: observe(('../outside',), lambda: None), ValueError, 'R4_OBSERVATION_LEAF')

        reenter()
        def wrong_identity():
            with held_observer(types, state, chain, chain[0]):
                pass
        must_fail(wrong_identity, ValueError, 'R4_OBSERVATION_LOCK_IDENTITY')
        lock_path.chmod(0o444)
        try:
            with held_observer(types, state, chain, identity) as observe:
                assert observe(('CURRENT.json',), lambda: None)['custody']['lockReadonly']
        finally:
            lock_path.chmod(0o666)
    return {'exclusiveContention': 32, 'reopenedAfterRelease': True, 'activeDetected': True,
            'policyDriftRejected': True, 'mismatchedIdentityRejected': True,
            'unsafeLeafRejected': True, 'readonlyDetected': True}


if __name__ == '__main__':
    print(json.dumps(main(), sort_keys=True))
