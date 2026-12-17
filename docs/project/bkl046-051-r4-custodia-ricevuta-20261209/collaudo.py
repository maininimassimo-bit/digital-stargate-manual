"""Verify archive release custody on disposable NTFS data."""
import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import uuid


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'BKL046-051-R4-Descrittori-Generazioni-20261209/finali/pacchetto/coordinator.py'
BASELINE = '2c3c65e47fea06a86bdf2e6acbc0559d6e87469d1c4473c950880625b7e1bd76'
OPERATION = '57a99ed9c73d4f3ea30b2d8d27cdf401'
RESERVATION = 'ee9c4974-281c-4cdd-a47f-c5aa532efd73'


def load(leaf, pin):
    if sha256(leaf.read_bytes()).hexdigest() != pin:
        raise ValueError(f'Unexpected candidate: {leaf.name}')
    return runpy.run_path(str(leaf))


def probe(action):
    try:
        action()
    except OSError as error:
        if error.winerror not in (5, 32):
            raise
        return error.winerror
    return 0


def inventory(api, folder, module):
    rows = {}
    with api.directory(folder) as handle:
        folder_id = module['identity_record'](api.identity(handle))
    for leaf in module['ARCHIVE_MEMBERS']:
        if leaf == module['ARCHIVE_COMMIT']:
            marker = {'protocol': 'DSG_CAL_API_ARCHIVE_COMMIT_V1', 'operation': OPERATION,
                'reservation': RESERVATION, 'directory': folder_id, 'records': dict(rows)}
            data = (json.dumps(marker, sort_keys=True, separators=(',', ':'), ensure_ascii=True) + '\n').encode()
        else:
            data = f'NTFS witness for {leaf}'.encode()
        file = folder / leaf
        file.write_bytes(data)
        with api.reader(file) as (handle, stream):
            rows[leaf] = module['release_record_pin'](*api.snapshot(handle, stream))
    return {'operation': OPERATION, 'reservation': RESERVATION, 'directory': folder_id, 'records': rows}


def test(module, protected=False):
    api = module['WindowsFiles']()
    with TemporaryDirectory(prefix='dsg-r4-archive-custody-') as name:
        base = Path(name)
        container = base / 'volume-replica'
        root = container / 'archive'
        folder = root / ('api-probe-' + OPERATION)
        if protected:
            create = load(ROOT / 'BKL046-051-R4-Creazione-Protezione-NTFS-20261209/verifica.py',
                          '2eb9369ad50224e89e32c822fe6e0ca9e3ebcf04bc58162b981d675ed4821f55')
            acl = load(create['ACL'], 'a8f8035a223cdcf9fdc84d824dbb500f0d647ae9d365f710d953d11adf4408ce')
            suffix = 10000 + (uuid.uuid4().int % 10**8)*2
            writer, reader = (f'S-1-5-21-18533652-32417123-44882915-{suffix+i}' for i in range(2))
            root.mkdir(parents=True)
            create_dir = acl['bind'](acl['K'], 'CreateDirectoryW', wintypes.BOOL,
                wintypes.LPCWSTR, ctypes.POINTER(create['SecurityAttributes']))
            owner = acl['owner_sid']()
            with create['attributes'](acl, owner, writer, reader, True) as attributes:
                acl['must'](create_dir(str(folder), ctypes.byref(attributes)))
                acl['verify_dacl'](folder, attributes.descriptor, owner)
        else:
            folder.mkdir(parents=True)
        proof = inventory(api, folder, module)
        with api.directory(root) as handle:
            root_id = api.identity(handle)
        with module['archive_release_custody'](root, root_id, proof, OPERATION, RESERVATION):
            result = {}
            for label, item in [('archiveParent', container), ('archiveRoot', root), ('operationFolder', folder)]:
                # Check that a legitimate rename is excluded while custody is active.
                moved = item.with_name(item.name + '.witness')
                code = probe(lambda: item.rename(moved))
                if code == 0:
                    moved.rename(item)
                result[label] = code
            payload = folder / 'operation-prefinal.zip'
            result['payloadWriteOpen'] = probe(lambda: api.close_handle(api.open(payload, 2, 7, 0)))
            unexpected = folder / 'witness-unexpected.txt'
            if protected:
                def try_create():
                    handle = create['opened'](acl, unexpected, 2, 7, 1)
                    acl['must'](acl['close'](handle))

                with acl['role'](reader):
                    result['additionalLeafCreate'] = probe(try_create)
            else:
                result['additionalLeafCreate'] = probe(lambda: unexpected.touch(exist_ok=False))
            if result['additionalLeafCreate'] == 0:
                unexpected.unlink()
        assert all(item.is_dir() for item in (container, root, folder))
        with module['archive_release_custody'](root, root_id, proof, OPERATION, RESERVATION):
            pass
        if protected:
            result['readerAccessAfterRelease'] = create['check_access'](acl, folder, reader, directory=True)
            sibling = root / 'ordinary-work'
            sibling.mkdir()
            (sibling / 'ordinary-work-witness.txt').write_bytes(b'write permitted outside protected operation')
            result['ordinarySiblingWritePreserved'] = True
        return result


if __name__ == '__main__':
    module = load(PACKAGE, BASELINE)
    inherited = test(module)
    protected = test(module, protected=True)
    for result in (inherited, protected):
        assert all(result[label] in (5,32) for label in ('archiveParent','archiveRoot','operationFolder','payloadWriteOpen'))
    assert inherited['additionalLeafCreate'] == 0
    assert protected['additionalLeafCreate'] == 5
    print(json.dumps({'fixtureOnly': True, 'baselineSha256': BASELINE,
        'inheritedDirectoryOrdinaryToken': inherited, 'protectedDirectoryRestrictedReader': protected,
        'canonicalFilesWritten': False, 'admissionRequested': False, 'pixInsightStarted': False}, sort_keys=True))
