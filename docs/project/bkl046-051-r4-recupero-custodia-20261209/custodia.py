"""Fixture operation server. All files and the HKCU key are disposable."""
from contextlib import ExitStack
import ctypes
from hashlib import sha256
import json
import msvcrt
import os
from pathlib import Path
import re
import runpy
import sys
import winreg

HERE = Path(__file__).resolve().parent
REGISTRY = 'HKLM:RegistryIdentity'
SELECTOR = 'GENERATION.json'
VIEW = winreg.KEY_WOW64_64KEY


def sha(raw):
    return sha256(raw).hexdigest()


def load(file, digest):
    source = HERE.parent / file
    if sha(source.read_bytes()) != digest:
        raise ValueError(f'Fixture helper pin differs: {file}')
    return runpy.run_path(str(source))


def send(result):
    print(json.dumps(result, sort_keys=True), flush=True)


def pin(identity):
    return [str(identity[0]), identity[1].hex()]


def serve(root, mode):
    if (root.parent != HERE or re.fullmatch(r'fixture-[a-zA-Z0-9]{6}', root.name) is None or
            HERE.drive.upper() != 'C:' or mode not in {'init', 'resume'}):
        raise ValueError('Replica path required')
    types = load('BKL046-051-R4-Descrittori-Generazioni-20261209/finali/pacchetto/coordinator.py',
                 '2c3c65e47fea06a86bdf2e6acbc0559d6e87469d1c4473c950880625b7e1bd76')
    observer = load('BKL046-051-R4-Osservatore-Sotto-Handle-20261209/osserva.py',
                    '81a6e9ba3fd94fa1a897b9005c501d641df5f6d86698cf6bde3ac876ed7a527b')
    native = load('BKL046-051-R4-Pubblica-Per-Handle-20261209/pubblica.py',
                  'c9a58412dc6a74005c6959d712d93aea9bcb8ada30b96371d3119cc0572e07bf')
    dirs = load('BKL046-051-R4-Custodia-Archivio-20261209/custodia.py',
                'b01b34f8dd853d7cba6da10d595618ee98fa9f98d77d7bb53d8d3a8f496a67dd')
    api = types['WindowsFiles']()
    old, new, archive = root / 'state', root / 'state-v2', root / 'archive-fixture'
    key_path = fr'Software\DSG-R4-Recovery-Fixture-{root.name}'
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, VIEW | winreg.KEY_QUERY_VALUE):
            exists = True
    except FileNotFoundError:
        exists = False
    if exists != (mode == 'resume'):
        raise ValueError('Replica journal presence differs from requested mode')
    if mode == 'init':
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key_path, 0, VIEW | winreg.KEY_SET_VALUE):
            pass
    clean_close = False
    try:
        with ExitStack() as held:
            hold = dirs['hold_directories']
            old_chain = tuple(map(api.identity, hold(api, types, held, old)))
            new_chain = tuple(map(api.identity, hold(api, types, held, new)))
            archive_handle = hold(api, types, held, archive)[-1]
            locks = []
            for state in (old, new):
                lock = api.open(state / 'host.lock', 0x80000000, 0, 0)
                held.callback(api.close_handle, lock)
                locks.append(lock)
            lock_ids = tuple(map(api.identity, locks))
            marker = json.dumps({'new': pin(lock_ids[1]), 'old': pin(lock_ids[0])},
                                separators=(',', ':'), sort_keys=True).encode()
            pending = root / '.selector-fixture-stage'
            installed = root / SELECTOR
            selector_published = installed.exists()
            if selector_published:
                if mode != 'resume' or pending.exists():
                    raise ValueError('Ambiguous selector location')
                with api.reader(installed) as (published, stream):
                    metadata, raw = api.snapshot(published, stream)
                    if raw != marker:
                        raise ValueError('Published selector bytes differ')
                    selector_id = metadata[0]
            else:
                handle = api.open_file(str(pending), 0xC0010000, 0, None,
                                       1 if mode == 'init' else 3, 0x00200000, None)
                if handle == ctypes.c_void_p(-1).value:
                    raise ctypes.WinError(ctypes.get_last_error())
                try:
                    fd = msvcrt.open_osfhandle(handle, os.O_RDWR | os.O_BINARY)
                except BaseException:
                    api.close_handle(handle)
                    raise
                stage = held.enter_context(os.fdopen(fd, 'r+b'))
                if mode == 'init':
                    stage.write(marker)
                    stage.flush()
                    os.fsync(stage.fileno())
                elif stage.read(len(marker) + 1) != marker:
                    raise ValueError('Staged selector bytes differ')
                selector_id = api.identity(handle)
            root_id = new_chain[-2]
            steps = []

            def policy():
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, VIEW | winreg.KEY_QUERY_VALUE) as key:
                    try:
                        value, kind = winreg.QueryValueEx(key, 'RegistryIdentity')
                    except FileNotFoundError:
                        return None
                if kind != winreg.REG_SZ:
                    raise ValueError('Replica registry type')
                return sha(value.encode())

            def snapshot():
                observed = {item['id']: policy() if item['id'] == REGISTRY else
                            observer['artifact'](api, types, root, item['id'], root_id[0]) for item in steps}
                prefix = 0
                for item in steps:
                    if observed[item['id']] != item['after']:
                        break
                    prefix += 1
                checks = {}
                for name, state, lock, expected in zip(('previous', 'next'), (old, new), locks, lock_ids, strict=True):
                    checks[name + 'Held'] = api.identity(lock) == expected
                    checks[name + 'Readonly'] = bool(api.info(lock, 0, types['BasicInfo']).attributes & 1)
                    try:
                        (state / 'active.json').lstat()
                    except FileNotFoundError:
                        checks[name + 'Active'] = False
                    else:
                        checks[name + 'Active'] = True
                if selector_published:
                    with api.reader(root / SELECTOR) as (installed, stream):
                        if api.identity(installed) != selector_id or api.snapshot(installed, stream)[1] != marker:
                            raise ValueError('Published selector identity changed')
                elif api.identity(handle) != selector_id:
                    raise ValueError('Staged selector identity changed')
                return {'observed': observed, 'live': {'host': 'DSG-SHARED',
                    'root': r'K:\DigitalStarGate\pixinsight-coordination-20261114-r1',
                    'state': r'K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state-v2',
                    'previousChain': list(map(pin, old_chain[-4:])), 'nextChain': list(map(pin, new_chain[-4:])),
                    'previousLock': pin(lock_ids[0]), 'nextLock': pin(lock_ids[1]), 'selectorId': pin(selector_id),
                    'archive': pin(api.identity(archive_handle)), 'prefix': prefix, **checks}}

            send({'ready': snapshot(), 'marker': marker.decode()})
            for line in sys.stdin:
                request = json.loads(line)
                action = request['action']
                if action == 'configure' and not steps:
                    steps = request['steps']
                    if len(steps) != 24 or [item['id'] for item in steps[-3:]] != [SELECTOR, REGISTRY, 'CURRENT.json']:
                        raise ValueError('Replica catalogue')
                    send(snapshot())
                elif action == 'observe':
                    send(snapshot())
                elif action == 'write':
                    index, item, raw = request['prefix'], request['step'], bytes.fromhex(request['hex'])
                    if steps[index] != item or sha(raw) != item['after']:
                        raise ValueError('Replica phase bytes')

                    def exact_prefix(_item):
                        state = snapshot()
                        live = state['live']
                        if (live['prefix'] != index or any(
                            state['observed'][entry['id']] != entry['after' if position < index else 'before']
                            for position, entry in enumerate(steps)
                        ) or any(not live[role + 'Held'] or not live[role + 'Readonly'] or live[role + 'Active']
                                 for role in ('previous', 'next'))):
                            raise ValueError('Replica prefix drift before mutation')
                        return True

                    exact_prefix(item)
                    interruption = request.get('interrupt')
                    if interruption == 'before':
                        os._exit(73)
                    leaf = item['id']
                    if leaf == REGISTRY:
                        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, VIEW | winreg.KEY_SET_VALUE) as key:
                            winreg.SetValueEx(key, 'RegistryIdentity', 0, winreg.REG_SZ, raw.decode())
                            winreg.FlushKey(key)
                    elif leaf == SELECTOR:
                        stage.seek(0)
                        if stage.read() != raw or raw != marker:
                            raise ValueError('Staged selector bytes changed')
                        native['rename'](api, handle, root / SELECTOR, False)
                        stage.close()
                        selector_published = True
                    else:
                        native['publish_one'](api=api, types=types, hold_directories=hold,
                            observe_artifact=observer['artifact'], root=root, root_identity=root_id,
                            step=item, raw=raw, authorize=exact_prefix)
                    if interruption == 'after':
                        os._exit(73)
                    send(snapshot())
                elif action == 'contend':
                    errors = []
                    for state in (old, new):
                        try:
                            contender = api.open(state / 'host.lock', 0x80000000, 0, 0)
                        except OSError as error:
                            errors.append(error.winerror)
                        else:
                            api.close_handle(contender)
                            errors.append(0)
                    send(errors)
                elif action == 'close':
                    clean_close = True
                    break
                else:
                    raise ValueError('Unknown replica action')
    finally:
        if clean_close:
            winreg.DeleteKeyEx(winreg.HKEY_CURRENT_USER, key_path, VIEW, 0)
    if not clean_close:
        return
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, VIEW | winreg.KEY_QUERY_VALUE):
            raise ValueError('Replica key still present')
    except FileNotFoundError:
        send({'fixtureKeyRemoved': True})


if __name__ == '__main__':
    serve(Path(sys.argv[1]).resolve(strict=True), sys.argv[2])
