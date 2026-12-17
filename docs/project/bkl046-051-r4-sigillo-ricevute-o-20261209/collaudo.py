"""Rehearse the archive handoff on the output volume with restricted roles."""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import uuid


ROOT = Path(__file__).resolve().parents[1]
DISK = Path('O:/')
READ = 0x1200A9
MODIFY = 0x1301BF


def load(leaf, pin):
    if sha256(leaf.read_bytes()).hexdigest() != pin:
        raise ValueError(f'Unexpected helper: {leaf.name}')
    return runpy.run_path(str(leaf))


def attempt(call):
    try:
        call()
    except OSError as error:
        return error.winerror
    return 0


def main():
    fixture = load(ROOT / 'BKL046-051-R4-Custodia-Ricevuta-20261209/collaudo.py',
                   'e0a6abb3d56d841e8221da8d9c22fb546324f02b06a380aed55b68f85d623cc5')
    module = fixture['load'](fixture['PACKAGE'], fixture['BASELINE'])
    acl = load(DISK / 'BKL046-R18-R2-Custodia-ACL-Token-Ristretti-20261209/collauda.py',
               'a8f8035a223cdcf9fdc84d824dbb500f0d647ae9d365f710d953d11adf4408ce')
    guard = load(ROOT / 'BKL046-051-R4-Custodia-Archivio-20261209/custodia.py',
                 'b01b34f8dd853d7cba6da10d595618ee98fa9f98d77d7bb53d8d3a8f496a67dd')
    api = module['WindowsFiles']()
    owner = acl['owner_sid']()
    suffix = 10000 + (uuid.uuid4().int % 10**8)*2
    writer, reader = (f'S-1-5-21-18533652-32417123-44882915-{suffix+i}' for i in range(2))
    operation, reservation = fixture['OPERATION'], fixture['RESERVATION']
    if not acl['unprivileged']() or DISK.resolve(strict=True) != DISK:
        raise ValueError('Unexpected trial context')
    with TemporaryDirectory(prefix='dsg-r4-seal-fixture-', dir=DISK) as name:
        root = Path(name).resolve(strict=True)
        if root.parent != DISK:
            raise ValueError('Trial root differs')
        folder = root / ('api-probe-' + operation)
        folder.mkdir()
        acl['protect'](folder, owner, writer, reader, (MODIFY, READ), inherit=True)
        # The synthetic owner constructs the fixtures. The writer demonstrates
        # access on the exact payload and retains one live handle across the preflight.
        proof = fixture['inventory'](api, folder, module)
        payload = folder / 'operation-prefinal.zip'
        with api.directory(root) as handle:
            root_id = api.identity(handle)
        with acl['role'](writer):
            stale = api.open(payload, 2, 7, 0)
        def verify_archive():
            return module['archive_release_custody'](root, root_id, proof, operation, reservation)

        def probe_busy():
            with verify_archive():
                pass

        try:
            busy = attempt(probe_busy)
        finally:
            api.close_handle(stale)
        if busy != 32:
            raise ValueError(f'Expected a live writer to block custody: {busy}')
        # The fixture directory is dedicated to this operation. An ancestor
        # handle excludes rename while the namespace and DACLs are rechecked.
        with ExitStack() as held:
            guard['hold_directories'](api, module, held, folder)
            with verify_archive():
                for leaf in module['ARCHIVE_MEMBERS']:
                    acl['protect'](folder / leaf, owner, writer, reader, (READ,READ))
                acl['protect'](folder, owner, writer, reader, (READ,READ), inherit=True)

        def open_right(path, right, directory=False):
            return attempt(lambda: api.close_handle(api.open(path, right, 7, 0x02000000 if directory else 0)))

        results = {}
        for label, sid in [('formerWriter', writer), ('reader', reader)]:
            with acl['role'](sid):
                results[label] = {'canReadPayload': open_right(payload, 1),
                    'writePayload': open_right(payload, 2), 'addDirectoryEntry': open_right(folder, 2, directory=True),
                    'writeDacl': open_right(folder, 0x40000, directory=True)}
            if results[label] != {'canReadPayload': 0, 'writePayload': 5, 'addDirectoryEntry': 5, 'writeDacl': 5}:
                raise ValueError(f'Unexpected post-seal access: {label}')
        with verify_archive():
            pass
        sibling = root / 'ordinary-work'
        sibling.mkdir()
        (sibling / 'output.txt').write_bytes(b'ordinary output remains available')
        print(json.dumps({'fixtureOnly': True, 'volume': root.drive, 'openWriterRejectedWin32': busy,
            'archiveProofVerifiedAfterSealing': True, 'ordinarySiblingWritePreserved': True, 'accessWin32': results,
            'canonicalArchiveWritten': False, 'admissionRequested': False, 'pixInsightStarted': False},
            sort_keys=True))


if __name__ == '__main__':
    main()
