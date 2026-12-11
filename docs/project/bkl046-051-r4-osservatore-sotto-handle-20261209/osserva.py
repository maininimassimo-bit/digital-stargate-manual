"""Read the publication state with a live exclusive Windows lock handle."""

from contextlib import ExitStack, contextmanager
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import runpy
import sys
import winreg


HERE = Path(__file__).resolve().parent
COMMON = HERE.parent / 'BKL046-051-Common-F06-Custody-Rebind-20261209'
BASELINE = HERE.parent / 'BKL046-051-R4-Baseline-Installazione-20261209' / 'riscontro.json'
EXTRA_FILES = ('COMMON-SUBJECT.json', 'COMMON-ARB.json', 'COMMON-RQ.json', 'CURRENT.json')
POLICY_ID = 'HKLM:RegistryIdentity'


def sha(raw):
    return sha256(raw).hexdigest()


def pinned(file, expected):
    if sha(file.read_bytes()) != expected:
        raise ValueError(f'R4_OBSERVATION_PIN: {file.name}')
    return file


def inputs():
    payload = COMMON / 'pacchetto'
    types = runpy.run_path(str(pinned(payload / 'coordinator.py',
        '8236e2989a94d2b3ac20c02cbcb4e3e2c8b524e3db0f5d6dd9fb7dacb3c86f0b')))
    binding = runpy.run_path(str(pinned(payload / 'registry_binding.py',
        '3757423be93400d97312bed422e2cac2bbf314b48f8a357cf2823dcc03bca0a3')))
    baseline = json.loads(pinned(BASELINE,
        '4b465cf1b043a1daf8a9032480d5795e11fbe7de1128578c7130a93841fac403').read_bytes())
    proposal = json.loads(pinned(COMMON / 'CURRENT.proposto.json',
        baseline['proposalSha256']).read_bytes())
    return types, binding, baseline, proposal


def machine_policy(binding):
    access = winreg.KEY_QUERY_VALUE | winreg.KEY_WOW64_64KEY
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, binding['REGISTRY_KEY'], 0, access) as key:
            value, kind = winreg.QueryValueEx(key, binding['REGISTRY_VALUE'])
    except FileNotFoundError:
        return None
    if kind != winreg.REG_SZ or not isinstance(value, str) or not 0 < len(value) <= 8192:
        raise ValueError('R4_OBSERVATION_POLICY_TYPE')
    return sha(value.encode('utf-8'))


@contextmanager
def held_observer(types, state, chain, lock_identity):
    api = types['WindowsFiles']()
    with ExitStack() as stack:
        ancestors = tuple(stack.enter_context(api.directory(path))
                          for path in (*reversed(state.parents), state))
        if tuple(map(api.identity, ancestors)) != chain:
            raise ValueError('R4_OBSERVATION_STATE_IDENTITY')
        lock = api.open(state / 'host.lock', 0x80000000, 0, 0)
        try:
            def metadata():
                attrs = api.info(lock, 0, types['BasicInfo']).attributes
                info = api.info(lock, 1, types['StandardInfo'])
                if (api.identity(lock) != lock_identity or attrs & 0x410 or info.directory or
                        info.delete_pending or info.links != 1):
                    raise ValueError('R4_OBSERVATION_LOCK_IDENTITY')
                return bool(attrs & 1)

            def observe(leaves, read_policy):
                def scan():
                    protected = metadata()
                    observed = {leaf: artifact(api, types, state.parent, leaf, lock_identity[0])
                                for leaf in leaves}
                    observed[POLICY_ID] = read_policy()
                    try:
                        (state / 'active.json').lstat()
                    except FileNotFoundError:
                        active = False
                    else:
                        active = True
                    return {'observed': observed, 'custody': {'lockReadonly': protected,
                            'activeRecord': active, 'lockIdentityMatches': True}}

                first = scan()
                if scan() != first or metadata() != first['custody']['lockReadonly']:
                    raise ValueError('R4_OBSERVATION_CHANGED_UNDER_LOCK')
                return first

            metadata()
            yield observe
        finally:
            if not api.close_handle(lock):
                raise OSError('R4_OBSERVATION_LOCK_CLOSE')


def artifact(api, types, root, leaf, volume):
    relative = PurePosixPath(leaf)
    if (relative.is_absolute() or not relative.parts or relative.parts[0] == 'state' or
            any(part == '..' or '\\' in part or ':' in part for part in relative.parts)):
        raise ValueError('R4_OBSERVATION_LEAF')
    try:
        with ExitStack() as stack:
            path = root
            for name in relative.parts[:-1]:
                path /= name
                if api.identity(stack.enter_context(api.directory(path)))[0] != volume:
                    raise ValueError('R4_OBSERVATION_VOLUME')
            handle, stream = stack.enter_context(api.reader(path / relative.name))

            def metadata():
                basic = api.info(handle, 0, types['BasicInfo'])
                info = api.info(handle, 1, types['StandardInfo'])
                identity = api.identity(handle)
                if (identity[0] != volume or basic.attributes & 0x410 or info.directory or
                        info.delete_pending or info.links != 1 or not 0 < info.size <= 1048576):
                    raise ValueError('R4_OBSERVATION_ARTIFACT_TYPE')
                return identity, basic.creation, basic.write, basic.change, basic.attributes, info.size

            before = metadata()
            raw = stream.read(before[-1] + 1)
            if len(raw) != before[-1] or metadata() != before:
                raise ValueError('R4_OBSERVATION_ARTIFACT_CHANGED')
            return sha(raw)
    except OSError as error:
        if getattr(error, 'winerror', None) not in {2, 3}:
            raise
        return None


def canonical():
    types, binding, baseline, proposal = inputs()
    observer = proposal['archiveObserver']
    chain = tuple(map(binding['decode_identity'], observer['stateIds']))
    lock_identity = binding['decode_identity'](observer['lockId'])
    leaves = tuple(row['relativePath'] for row in baseline['publicationInventory']) + EXTRA_FILES
    with held_observer(types, binding['CANONICAL'], chain, lock_identity) as observe:
        return observe(leaves, lambda: machine_policy(binding))


if __name__ == '__main__':
    if sys.argv[1:] != ['--inspect-canonical']:
        raise SystemExit('Use --inspect-canonical to read the pinned R4 namespace.')
    print(json.dumps(canonical(), sort_keys=True))
