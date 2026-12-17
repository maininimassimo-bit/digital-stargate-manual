"""Verify sharing violations and safe refusal on real NTFS replica objects."""
import os
from pathlib import Path
import stat
from tempfile import TemporaryDirectory

from osserva import STAGED, encode, identity, inputs, observe


def main():
    types, hold = inputs()
    api = types['WindowsFiles']()
    rejected = []
    with TemporaryDirectory(prefix='dsg-two-lock-') as name:
        root = Path(name)
        archive = root / 'archive'
        archive.mkdir()
        locks = [root / state / 'host.lock' for state in ('state','state-v2')]
        identities = []
        for lock in locks:
            lock.parent.mkdir()
            lock.write_bytes(b'lock')
            lock.chmod(stat.S_IREAD)
            with api.reader(lock) as (handle, stream):
                identities.append(identity(api.identity(handle)))
        selector = root / STAGED
        marker = encode(dict(zip(('old','new'), identities, strict=True)))
        selector.write_bytes(marker)

        def refuse(label, message):
            try:
                with observe(root, archive, types, hold):
                    raise AssertionError('Unexpected successful observation')
            except ValueError as error:
                if message not in str(error):
                    raise
            rejected.append(label)

        try:
            with observe(root, archive, types, hold) as result:
                assert result['previousLock'] == identities[0] and result['nextLock'] == identities[1]
                for lock in locks:
                    try:
                        contender = api.open(lock, 0x80000000, 0, 0)
                    except OSError as error:
                        assert error.winerror == 32
                    else:
                        api.close_handle(contender)
                        raise AssertionError('Exclusive custody missing')
            selector.write_bytes(b'altered')
            refuse('alteredSelector', 'R4_OBSERVE_SELECTOR_CONTENT')
            selector.write_bytes(marker)
            active = locks[1].parent / 'active.json'
            active.write_bytes(b'{}')
            refuse('activeReservation', 'R4_OBSERVE_LIVE_RESERVATION_OR_SELECTOR')
            active.unlink()
            installed = root / 'GENERATION.json'
            installed.write_bytes(marker)
            refuse('alreadyInstalledSelector', 'R4_OBSERVE_LIVE_RESERVATION_OR_SELECTOR')
            installed.unlink()
            locks[0].chmod(stat.S_IREAD | stat.S_IWRITE)
            refuse('unsealedPreviousLock', 'R4_OBSERVE_LOCK_NOT_SEALED')
            assert os.stat(locks[0]).st_mode & stat.S_IWRITE
        finally:
            for lock in locks:
                lock.chmod(stat.S_IREAD | stat.S_IWRITE)
    print(encode({'fixtureOnly': True, 'exclusiveLocksVerified': 2, 'rejected': rejected,
        'productionWritten': False, 'admissionRequested': False}).decode())


if __name__ == '__main__':
    main()
