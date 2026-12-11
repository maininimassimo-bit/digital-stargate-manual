"""Rehearse protected preparation and interrupted sealing on disposable NTFS."""
from contextlib import ExitStack
import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
import msvcrt
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory, gettempdir
import uuid


WORKSPACE = Path(__file__).resolve().parents[1]


def load(relative, digest):
    source = WORKSPACE / relative
    if sha256(source.read_bytes()).hexdigest() != digest:
        raise ValueError(f'Unexpected helper: {source.name}')
    return runpy.run_path(str(source))


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def components():
    observe = load('BKL046-051-R4-Osservazione-Due-Blocchi-20261209/osserva.py',
                   'e4e08343532dc180bdecf0d8dc49ad81f1a887f382793f69d61491b8bb53f4a7')
    create = load('BKL046-051-R4-Creazione-Protezione-NTFS-20261209/verifica.py',
                  '2eb9369ad50224e89e32c822fe6e0ca9e3ebcf04bc58162b981d675ed4821f55')
    lock = load('BKL046-051-R4-Collaudo-Cutover-20261209/collaudo.py',
                '08c2b9d9a6787c50ee2f10dbb0b2d53fc890cb5b5d9e059b468d348d60713fc9')
    acl = create['pinned'](create['ACL'], 'a8f8035a223cdcf9fdc84d824dbb500f0d647ae9d365f710d953d11adf4408ce')
    return observe, create, lock['readonly'], acl


def fresh_file(create, acl, path, security, payload):
    handle = create['opened'](acl, path, 0xC0000000, 0, 1, ctypes.byref(security))
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_RDWR | os.O_BINARY)
    except BaseException:
        acl['close'](handle)
        raise
    with os.fdopen(fd, 'wb') as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def worker(root, mode, principal_suffix, checkpoint, expected):
    scratch = Path(gettempdir()).resolve(strict=True)
    if (root.resolve(strict=True) != root or root.parent != scratch or root.drive.upper() != 'C:' or
            not re.fullmatch(r'dsg-prepare-r4-[a-z0-9_]+', root.name) or
            not 10_000 <= principal_suffix < 200_010_000):
        raise ValueError('Replica boundary')
    observe, create, readonly, acl = components()
    types, hold = observe['inputs']()
    api = types['WindowsFiles']()
    owner = acl['owner_sid']()
    writer, reader = (f'S-1-5-21-18533652-32417123-44882915-{principal_suffix+i}' for i in range(2))
    old, new = root / 'state', root / 'state-v2'
    staged = root / observe['STAGED']
    if mode == 'stage' and any(observe['present'](leaf) for leaf in (new, staged)):
        raise ValueError('Unidentified partial preparation')
    if mode == 'seal':
        packet = sys.stdin.buffer.read(8193)
        if len(packet) > 8192 or sha256(packet).hexdigest() != expected:
            raise ValueError('Preparation receipt pin differs')
        receipt = json.loads(packet)
    create_directory = acl['bind'](acl['K'], 'CreateDirectoryW', wintypes.BOOL,
        wintypes.LPCWSTR, ctypes.POINTER(create['SecurityAttributes']))
    with (
        ExitStack() as held,
        create['attributes'](acl, owner, writer, reader, True) as dir_sd,
        create['attributes'](acl, owner, writer, reader, False) as file_sd,
    ):
        previous = hold(api, types, held, old)
        historical = api.open(old / 'host.lock', 0x80000180, 0, 0)
        held.callback(api.close_handle, historical)
        old_id = observe['identity'](api.identity(historical))
        checkpoint_paths = (old / 'active.json', new / 'active.json', root / 'GENERATION.json')
        if any(observe['present'](leaf) for leaf in checkpoint_paths):
            raise ValueError('Existing reservation or published selector')
        if mode == 'stage':
            acl['must'](create_directory(str(new), ctypes.byref(dir_sd)))
            if checkpoint == 'afterDirectory':
                os._exit(73)
            fresh_file(create, acl, new / 'host.lock', file_sd, b'')
            lock = api.open(new / 'host.lock', 0x80000180, 0, 0)
            try:
                readonly(api, lock, types, True)
                new_id = observe['identity'](api.identity(lock))
            finally:
                api.close_handle(lock)
            fresh_file(create, acl, staged, file_sd, encode({'old': old_id, 'new': new_id}))
        acl['verify_dacl'](new, dir_sd.descriptor, owner)
        acl['verify_dacl'](new / 'host.lock', file_sd.descriptor, owner)
        acl['verify_dacl'](staged, file_sd.descriptor, owner)
        candidate = hold(api, types, held, new)
        new_lock = api.open(new / 'host.lock', 0x80000000, 0, 0)
        held.callback(api.close_handle, new_lock)
        if not api.info(new_lock, 0, types['BasicInfo']).attributes & 1:
            raise ValueError('New lock is not sealed')
        with api.reader(staged) as (selector, stream):
            raw = api.snapshot(selector, stream)[1]
            new_id = observe['identity'](api.identity(new_lock))
            if raw != encode({'old': old_id, 'new': new_id}):
                raise ValueError('Staged selector bytes differ')
            observed = {'previous': [observe['identity'](api.identity(h)) for h in previous],
                'next': [observe['identity'](api.identity(h)) for h in candidate], 'oldLock': old_id,
                'newLock': new_id, 'selector': observe['identity'](api.identity(selector)),
                'selectorSha256': sha256(raw).hexdigest()}
            if mode == 'seal':
                if receipt != observed or any(observe['present'](leaf) for leaf in checkpoint_paths):
                    raise ValueError('Preparation identity changed under custody')
                readonly(api, historical, types, True)
                if checkpoint == 'afterSeal':
                    os._exit(73)
            print(encode(observed).decode(), flush=True)


def test():
    results = {}
    for checkpoint in ('afterDirectory','afterSeal','complete'):
        with TemporaryDirectory(prefix='dsg-prepare-r4-') as name:
            root = Path(name).resolve(strict=True)
            old_lock = root / 'state' / 'host.lock'
            old_lock.parent.mkdir()
            old_lock.touch()
            archive = root / 'archive'
            archive.mkdir()
            sid = str(10_000 + (uuid.uuid4().int % 10**8)*2)

            def invoke(mode, phase='none', packet=b'', digest=None):
                return subprocess.run([sys.executable, '-I', '-S', '-B', __file__, str(root),
                    mode, sid, phase, digest or sha256(packet).hexdigest()],
                    input=packet, capture_output=True, timeout=30, check=False)

            try:
                staged = invoke('stage', checkpoint if checkpoint == 'afterDirectory' else 'none')
                if checkpoint == 'afterDirectory':
                    assert staged.returncode == 73 and old_lock.stat().st_mode & stat.S_IWRITE, (staged.returncode, staged.stderr)
                    retry = invoke('stage')
                    assert retry.returncode == 1 and b'Unidentified partial preparation' in retry.stderr
                    results[checkpoint] = 'UNIDENTIFIED_PARTIAL_REFUSED_OLD_LOCK_WRITABLE'
                    continue
                if staged.returncode != 0:
                    raise ValueError(staged.stderr.decode(errors='replace'))
                packet = staged.stdout.strip()
                receipt_path = root / 'preparation-receipt.json'
                with receipt_path.open('xb') as receipt:
                    receipt.write(packet)
                    receipt.flush()
                    os.fsync(receipt.fileno())
                frozen_pin = sha256(packet).hexdigest()
                wrong = invoke('seal', packet=packet, digest='0'*64)
                assert wrong.returncode == 1 and b'receipt pin differs' in wrong.stderr
                active = old_lock.parent / 'active.json'
                active.write_bytes(b'{}')
                refused = invoke('seal', packet=packet)
                assert refused.returncode == 1 and b'Existing reservation' in refused.stderr
                active.unlink()
                assert old_lock.stat().st_mode & stat.S_IWRITE
                seal = invoke('seal', checkpoint, packet)
                if checkpoint == 'afterSeal':
                    assert seal.returncode == 73
                    seal = invoke('seal', packet=receipt_path.read_bytes(), digest=frozen_pin)
                if seal.returncode != 0:
                    raise ValueError(seal.stderr.decode(errors='replace'))
                assert seal.stdout.strip() == packet
                observer, _, _, _ = components()
                types, hold = observer['inputs']()
                with observer['observe'](root, archive, types, hold) as result:
                    assert result['selectorId'] == json.loads(packet)['selector']
                    results[checkpoint] = {'observedUnderBothLocks': True, 'sameReceipt': True,
                        'receiptFlushedBeforeSealing': True, 'wrongReceiptRejected': True,
                        'activeReservationRejected': True}
            finally:
                for lock in (old_lock, root / 'state-v2' / 'host.lock'):
                    if lock.exists():
                        lock.chmod(stat.S_IREAD | stat.S_IWRITE)
    print(encode({'fixtureOnly': True, 'cases': results, 'productionWritten': False,
        'admissionRequested': False, 'pixInsightStarted': False}).decode())


if __name__ == '__main__':
    if sys.argv[1:] == ['--test']:
        test()
    else:
        location, operation, suffix, stop, pin = sys.argv[1:]
        if operation not in ('stage','seal'):
            raise ValueError('Unknown replica mode')
        worker(Path(location), operation, int(suffix), stop, pin)
