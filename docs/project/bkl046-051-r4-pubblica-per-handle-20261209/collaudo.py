"""Qualify file publication in the local NTFS replica only."""

from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory

from pubblica import publish_one


HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parent
CUSTODY = WORKSPACE / 'BKL046-051-R4-Custodia-Archivio-20261209' / 'custodia.py'
BASE = WORKSPACE / 'BKL046-051-R4-Baseline-Installazione-20261209' / 'originali'
FIXTURE = WORKSPACE / 'BKL046-051-R4-Pubblicazione-Ripresa-20261209' / 'replica-pubblicazione-8BGZR9' / 'radice'


def sha(raw):
    return sha256(raw).hexdigest()


def must_fail(operation, error, expected):
    try:
        operation()
    except error as failure:
        if expected not in (str(failure), getattr(failure, 'winerror', None)):
            raise
    else:
        raise AssertionError(f'Expected failure: {expected}')


def main():
    if sha(CUSTODY.read_bytes()) != 'b01b34f8dd853d7cba6da10d595618ee98fa9f98d77d7bb53d8d3a8f496a67dd':
        raise ValueError('R4_NATIVE_CUSTODY_PIN')
    guard = runpy.run_path(str(CUSTODY))
    observer = guard['load_observer']()
    types, binding, baseline, _ = observer['inputs']()
    api = types['WindowsFiles']()
    entries = [(row['relativePath'], row['beforeSha256'], row['candidateSha256'])
               for row in baseline['publicationInventory']]
    entries += [(leaf, None, sha((FIXTURE / leaf).read_bytes())) for leaf in observer['EXTRA_FILES'][:3]]
    entries.append(('CURRENT.json', baseline['previousFiles']['CURRENT.json']['sha256'],
                    '2a8dc98232dfddb4754cf51c516e019265b57bf68d7acd6c5f3b6a415e785f7b'))
    with TemporaryDirectory(prefix='replica-pubblica-', dir=HERE) as name:
        workspace = Path(name)
        root = workspace / 'production-replica'
        state = root / 'state'
        state.mkdir(parents=True)
        (state / 'host.lock').touch()
        archive = workspace / 'archive-replica'
        archive.mkdir()
        chain, lock_identity = binding['identity_fields'](api, state, types)
        root_identity = chain[-2]
        with api.directory(archive) as handle:
            archive_identity = api.identity(handle)

        for leaf, before, _ in entries:
            target = root / leaf
            target.parent.mkdir(parents=True, exist_ok=True)
            if before is not None:
                original = (BASE / leaf).read_bytes()
                assert sha(original) == before
                target.write_bytes(original)

        def verify_stage_locked(step):
            stages = list((root / step['id']).parent.glob('.r4-pending-*'))
            for stage in stages:
                if stage != preserved:
                    must_fail(lambda: stage.rename(stage.with_suffix('.moved')), OSError, 32)
            if '/' in step['id']:
                parent = (root / step['id']).parent
                must_fail(lambda: parent.rename(parent.with_name('moved-parent')), OSError, 32)
            return True

        def publish(leaf, before, after, data, authorize=verify_stage_locked):
            return publish_one(api=api, types=types, hold_directories=guard['hold_directories'],
                observe_artifact=observer['artifact'], root=root, root_identity=root_identity,
                step={'id': leaf, 'before': before, 'after': after}, raw=data, authorize=authorize)

        preserved = root / '.r4-pending-interrupted'
        preserved.write_bytes(b'partial fixture')
        with guard['custody'](observer, types, state, chain, lock_identity, archive, archive_identity):
            leaf, before, after = entries[0]
            data = (FIXTURE / leaf).read_bytes()
            must_fail(lambda: publish(leaf, before, after, b'altered'), ValueError, 'R4_NATIVE_PUBLICATION_BYTES')
            must_fail(lambda: publish('state/host.lock', before, after, data), ValueError, 'R4_NATIVE_PUBLICATION_LEAF')
            (root / 'foreign').write_bytes(b'foreign')
            os.link(root / 'foreign', root / leaf)
            must_fail(lambda: publish(leaf, before, after, data), ValueError, 'R4_OBSERVATION_ARTIFACT_TYPE')
            (root / leaf).unlink()

            for leaf, before, after in entries:
                target = root / leaf
                before_identity = None
                if before is not None:
                    with api.reader(target) as (handle, _):
                        before_identity = api.identity(handle)
                identity = publish(leaf, before, after, (FIXTURE / leaf).read_bytes())
                with api.reader(target) as (handle, stream):
                    assert identity == api.identity(handle) and sha(stream.read()) == after
                assert before_identity != identity
            assert preserved.read_bytes() == b'partial fixture'
            assert (root / 'foreign').read_bytes() == b'foreign'
            collision = root / 'collision.cjs'
            checks = 0

            def insert_collision(_):
                nonlocal checks
                checks += 1
                if checks == 2:
                    collision.write_bytes(b'other writer')
                return True

            candidate = b'approved fixture'
            must_fail(lambda: publish(collision.name, None, sha(candidate), candidate, insert_collision),
                      ValueError, 'R4_NATIVE_PUBLICATION_PREDECESSOR')
            assert collision.read_bytes() == b'other writer'
    return {'nativeHandlePublications': len(entries), 'nativePredecessorReplacements': 4,
            'stagingRenameDeniedWin32': 32, 'renamedFileIdentityVerified': True,
            'nestedParentRenameDeniedWin32': 32, 'lateCollisionPreserved': True,
            'partialStagePreserved': True, 'hardlinkTargetRejected': True, 'alteredCandidateRejected': True,
            'statePathRejected': True, 'canonicalWritten': False, 'admissionRequested': False}


if __name__ == '__main__':
    print(json.dumps(main(), sort_keys=True))
