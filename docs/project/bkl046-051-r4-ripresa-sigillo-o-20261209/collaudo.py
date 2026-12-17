"""Verify restart of receipt ACL transitions on a disposable directory on O:."""
from contextlib import ExitStack, contextmanager
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import uuid


ROOT = Path(__file__).resolve().parents[1]
DISK = Path('O:/')
READ, MODIFY = 0x1200A9, 0x1301BF
STOP = 73


def load(leaf, pin):
    if sha256(leaf.read_bytes()).hexdigest() != pin:
        raise ValueError(f'Unexpected helper: {leaf.name}')
    return runpy.run_path(str(leaf))


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def inputs():
    fixture = load(ROOT / 'BKL046-051-R4-Custodia-Ricevuta-20261209/collaudo.py',
                   'e0a6abb3d56d841e8221da8d9c22fb546324f02b06a380aed55b68f85d623cc5')
    module = fixture['load'](fixture['PACKAGE'], fixture['BASELINE'])
    acl = load(DISK / 'BKL046-R18-R2-Custodia-ACL-Token-Ristretti-20261209/collauda.py',
               'a8f8035a223cdcf9fdc84d824dbb500f0d647ae9d365f710d953d11adf4408ce')
    guard = load(ROOT / 'BKL046-051-R4-Custodia-Archivio-20261209/custodia.py',
                 'b01b34f8dd853d7cba6da10d595618ee98fa9f98d77d7bb53d8d3a8f496a67dd')
    return fixture, module, acl, guard


@contextmanager
def descriptor(acl, owner, writer, reader, writer_access, directory):
    flags = 'OICI' if directory else ''
    text = (f'D:P(A;{flags};FA;;;{owner})(A;{flags};RC;;;OW)'
            f'(A;{flags};0x{writer_access:X};;;{writer})(A;{flags};0x{READ:X};;;{reader})')
    result = ctypes.c_void_p()
    acl['must'](acl['sddl'](text, 1, ctypes.byref(result), None))
    try:
        yield result
    finally:
        acl['free'](result)


def matches(acl, leaf, expected, owner):
    try:
        acl['verify_dacl'](leaf, expected, owner)
    except ValueError as error:
        if str(error) != 'The protected ACL or owner differs on readback':
            raise
        return False
    return True


def recover(root, intent, stop_after, tools):
    fixture, module, acl, guard = tools
    owner = acl['owner_sid']()
    if intent['owner'] != owner:
        raise ValueError('Replica owner differs')
    suffix = intent['suffix']
    if type(suffix) is not int or not 10000 <= suffix < 200010000:
        raise ValueError('Unexpected token fixture')
    writer, reader = (f'S-1-5-21-18533652-32417123-44882915-{suffix+i}' for i in range(2))
    operation, reservation = fixture['OPERATION'], fixture['RESERVATION']
    folder = root / ('api-probe-' + operation)
    api = module['WindowsFiles']()
    files = [folder / leaf for leaf in module['ARCHIVE_MEMBERS']]
    targets = [*files, folder]
    with ExitStack() as held:
        anchors = guard['hold_directories'](api, module, held, folder)
        root_id = api.identity(anchors[-2])
        if module['identity_record'](root_id) != intent['rootIdentity']:
            raise ValueError('Replica root identity differs')
        held.enter_context(module['archive_release_custody'](
            root, root_id, intent['archiveProof'], operation, reservation))
        desc = {(sealed, directory): held.enter_context(descriptor(
            acl, owner, writer, reader, READ if sealed else MODIFY, directory))
            for sealed in (False, True) for directory in (False, True)}
        prefix = []
        for i, leaf in enumerate(targets):
            is_dir = i == len(files)
            before, after = [matches(acl, leaf, desc[sealed, is_dir], owner) for sealed in (False, True)]
            if before == after:
                raise ValueError('Unrecognized descriptor state')
            prefix.append(after)
        if prefix != sorted(prefix, reverse=True):
            raise ValueError('Descriptor state is not a transition prefix')
        start = sum(prefix)
        for i in range(start, len(targets)):
            leaf = targets[i]
            acl['protect'](leaf, owner, writer, reader, (READ,READ), inherit=(i == len(files)))
            if i + 1 == stop_after:
                os._exit(STOP)
        if any(not matches(acl, leaf, desc[True, i == len(files)], owner) for i, leaf in enumerate(targets)):
            raise ValueError('Failed final ACL readback')
    return {'recoveredPrefix': start, 'newlySealed': len(targets)-start, 'finalSize': len(targets),
            'intentSha256': sha256(encode(intent)).hexdigest()}


def run_worker(path, pin, stop_after):
    if (path.resolve(strict=True) != path or path.parent != DISK or
            not re.fullmatch(r'dsg-archive-recover-[a-z0-9_]+', path.name)):
        raise ValueError('Unexpected replica path')
    raw = (path / 'sealed-intent.json').read_bytes()
    if not 0 < len(raw) <= 8192 or sha256(raw).hexdigest() != pin:
        raise ValueError('Intent SHA-256 differs')
    intent = json.loads(raw)
    if encode(intent) != raw:
        raise ValueError('Noncanonical intent bytes')
    print(encode(recover(path, intent, stop_after, inputs())).decode())


def test():
    tools = inputs()
    fixture, module, acl, _ = tools
    owner = acl['owner_sid']()
    results = {}
    for stop_after in (1, 2, 3, 4):
        with TemporaryDirectory(prefix='dsg-archive-recover-', dir=DISK) as name:
            root = Path(name).resolve(strict=True)
            folder = root / ('api-probe-' + fixture['OPERATION'])
            folder.mkdir()
            api = module['WindowsFiles']()
            proof = fixture['inventory'](api, folder, module)
            suffix = 10000 + (uuid.uuid4().int % 10**8)*2
            writer, reader = (f'S-1-5-21-18533652-32417123-44882915-{suffix+i}' for i in range(2))
            acl['protect'](folder, owner, writer, reader, (MODIFY,READ), inherit=True)
            for leaf in module['ARCHIVE_MEMBERS']:
                acl['protect'](folder / leaf, owner, writer, reader, (MODIFY,READ))
            with api.directory(root) as handle:
                intent = {'owner': owner, 'suffix': suffix,
                    'rootIdentity': module['identity_record'](api.identity(handle)), 'archiveProof': proof}
            with (root / 'sealed-intent.json').open('xb') as receipt:
                raw = encode(intent)
                receipt.write(raw)
                receipt.flush()
                os.fsync(receipt.fileno())
            pin = sha256(raw).hexdigest()

            def invoke(stage, expected=pin):
                return subprocess.run([sys.executable, '-I', '-S', '-B', __file__, str(root), expected, str(stage)],
                    capture_output=True, timeout=30, check=False)

            stopped = invoke(stop_after)
            if stopped.returncode != STOP or stopped.stdout or stopped.stderr:
                raise ValueError(f'Unexpected termination: {stopped.returncode} {stopped.stderr!r}')
            rejected = invoke(0, '0'*64)
            assert rejected.returncode == 1 and b'Intent SHA-256 differs' in rejected.stderr
            if stop_after == 1:
                # Deliberately change an unrelated fixture DACL. The worker must
                # refuse without changing it or continuing ahead of the gap.
                marker = folder / module['ARCHIVE_COMMIT']
                acl['protect'](marker, owner, writer, reader, (READ,READ))
                wrong = invoke(0)
                assert wrong.returncode == 1 and b'not a transition prefix' in wrong.stderr
                acl['protect'](marker, owner, writer, reader, (MODIFY,READ))
            resumed = invoke(0)
            if resumed.returncode != 0:
                raise ValueError(resumed.stderr.decode(errors='replace'))
            result = json.loads(resumed.stdout)
            assert result['recoveredPrefix'] == stop_after and result['newlySealed'] == 4 - stop_after
            again = invoke(0)
            assert again.returncode == 0 and json.loads(again.stdout)['newlySealed'] == 0
            results[str(stop_after)] = {'remainingWrites': result['newlySealed'], 'secondRunWrites': 0}
    print(encode({'fixtureOnly': True, 'volume': DISK.drive, 'interruptedPrefixes': results,
        'refusedWrongIntent': True, 'refusedOutOfOrderDacl': True, 'canonicalArchiveWritten': False,
        'admissionRequested': False, 'pixInsightStarted': False}).decode())


if __name__ == '__main__':
    if sys.argv[1:] == ['--test']:
        test()
    else:
        root, pin, stop = sys.argv[1:]
        run_worker(Path(root), pin, int(stop))
