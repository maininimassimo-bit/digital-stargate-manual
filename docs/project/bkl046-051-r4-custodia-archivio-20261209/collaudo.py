"""Exercise archive namespace custody on NTFS before inspecting the real scope."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from custodia import HERE, custody, load_observer


def main():
    observer = load_observer()
    types, binding, _, _ = observer['inputs']()
    api = types['WindowsFiles']()
    with TemporaryDirectory(prefix='replica-archivio-', dir=HERE) as name:
        root = Path(name)
        state = root / 'state'
        state.mkdir()
        (state / 'host.lock').touch()
        archive_parent = root / 'storage'
        archive = archive_parent / 'archive'
        archive.mkdir(parents=True)
        moved = root / 'moved'
        chain, lock_identity = binding['identity_fields'](api, state, types)
        with api.directory(archive) as handle:
            archive_identity = api.identity(handle)
            archive.rename(moved)
            moved.rename(archive)

        def verify_rename_denied(target):
            try:
                target.rename(moved)
            except OSError as error:
                if error.winerror not in {5, 32}:
                    raise
                return error.winerror
            raise AssertionError('Directory rename succeeded during custody')

        with custody(observer, types, state, chain, lock_identity, archive, archive_identity) as read:
            codes = [verify_rename_denied(target) for target in (archive, archive_parent, state)]
            live = read(('CURRENT.json',), lambda: None)['live']
            assert live['archive'] == types['identity_record'](archive_identity) and live['lockHeld']
        archive.rename(moved)
        archive.mkdir()
        try:
            with custody(observer, types, state, chain, lock_identity, archive, archive_identity):
                raise AssertionError('Replacement archive accepted')
        except ValueError as error:
            if str(error) != 'R4_ARCHIVE_CUSTODY_IDENTITY':
                raise
    return {'metadataHandleAloneAllowsRename': True, 'renameDeniedWhileHeld': codes, 'renameAllowedAfterClose': True,
            'replacementWithSamePathRejected': True}


if __name__ == '__main__':
    print(json.dumps(main(), sort_keys=True))
