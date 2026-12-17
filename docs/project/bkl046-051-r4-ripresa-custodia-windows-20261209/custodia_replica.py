"""Keep the exclusive lock open across requests from the replica publisher."""

from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys
import uuid
import winreg


HERE = Path(__file__).resolve().parent
OBSERVER = HERE.parent / 'BKL046-051-R4-Osservatore-Sotto-Handle-20261209' / 'osserva.py'
VIEW = winreg.KEY_WOW64_64KEY
VALUE = 'RegistryIdentity'


def send(payload):
    print(json.dumps(payload, sort_keys=True), flush=True)


def serve(root, expected_policy):
    if (root.parent != HERE or not root.name.startswith('replica-custodia-') or
            HERE.drive != 'C:' or not re.fullmatch('[a-f0-9]{64}', expected_policy)):
        raise ValueError('R4_REPLICA_SCOPE')
    if sha256(OBSERVER.read_bytes()).hexdigest() != '81a6e9ba3fd94fa1a897b9005c501d641df5f6d86698cf6bde3ac876ed7a527b':
        raise ValueError('R4_REPLICA_OBSERVER_PIN')
    observer = runpy.run_path(str(OBSERVER))
    types, binding, baseline, _ = observer['inputs']()
    leaves = tuple(row['relativePath'] for row in baseline['publicationInventory']) + observer['EXTRA_FILES']
    state = root / 'state'
    chain, identity = binding['identity_fields'](types['WindowsFiles'](), state, types)
    key_path = fr'Software\DSG-R4-Bridge-Fixture-{uuid.uuid4().hex}'
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE | VIEW):
        pass

    def read_policy():
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_QUERY_VALUE | VIEW) as key:
            try:
                value, kind = winreg.QueryValueEx(key, VALUE)
            except FileNotFoundError:
                return None
        if kind != winreg.REG_SZ:
            raise ValueError('R4_REPLICA_POLICY_TYPE')
        return sha256(value.encode('utf-8')).hexdigest()

    try:
        with observer['held_observer'](types, state, chain, identity) as observe:
            send({'ready': True, 'fixtureOnly': True})
            for line in sys.stdin:
                message = json.loads(line)
                operation = message['operation']
                if operation == 'observe':
                    send(observe(leaves, read_policy))
                elif operation == 'contend':
                    api = types['WindowsFiles']()
                    try:
                        competitor = api.open(state / 'host.lock', 0x80000000, 0, 0)
                    except OSError as error:
                        if error.winerror != 32:
                            raise
                        send({'winError': 32})
                    else:
                        api.close_handle(competitor)
                        raise ValueError('R4_REPLICA_EXCLUSIVE_HANDLE_LOST')
                elif operation == 'policy':
                    value = message['value']
                    if (not isinstance(value, str) or not 0 < len(value) <= 8192 or
                            sha256(value.encode('utf-8')).hexdigest() != expected_policy or read_policy() is not None):
                        raise ValueError('R4_REPLICA_POLICY_PIN')
                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE | VIEW) as key:
                        winreg.SetValueEx(key, VALUE, 0, winreg.REG_SZ, value)
                        winreg.FlushKey(key)
                    send({'policySha256': read_policy()})
                elif operation == 'close':
                    break
                else:
                    raise ValueError('R4_REPLICA_OPERATION')
    finally:
        winreg.DeleteKeyEx(winreg.HKEY_CURRENT_USER, key_path, VIEW, 0)
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_QUERY_VALUE | VIEW):
            raise ValueError('R4_REPLICA_KEY_REMAINS')
    except FileNotFoundError:
        send({'closed': True, 'fixtureKeyRemoved': True})


if __name__ == '__main__':
    serve(Path(sys.argv[1]).resolve(strict=True), sys.argv[2])
