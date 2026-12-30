"""Private inspection boundaries, synthetic in-memory data only."""
import hashlib
import unittest

from tools.pixinsight.local_pilot.broker import ProtocolError
from tools.scientific_transients import test_snapshot_overlap as fixtures
from tools.scientific_transients.confirmatory_campaign import LIMIT, fingerprint
from tools.scientific_transients.primary_overlap import inspect_primary


class FakePrimary:
    name = 'example-private'
    change_at = None

    def __init__(self, raw, key):
        self.raw, self.key, self.calls = raw, key, []
        self.length = len(raw)

    def blob(self, key):
        if key != self.key:
            raise AssertionError('unexpected key')
        source = self

        class ReadOnce:
            used = False

            def check(self, action, generation):
                if self.used or generation != 12:
                    raise AssertionError('unpinned or stale handle')
                self.used = True
                source.calls.append(action)
                if len(source.calls) == source.change_at:
                    raise RuntimeError('precondition failed')

            def reload(self, *, if_generation_match, timeout):
                self.check('metadata', if_generation_match)
                self.size = source.length
                self.generation = 12

            def download_as_bytes(self, *, if_generation_match, raw_download, timeout):
                self.check('download', if_generation_match)
                if not raw_download:
                    raise AssertionError('transcoding enabled')
                return source.raw

        return ReadOnce()


class PrimaryTests(unittest.TestCase):
    def setUp(self):
        f = fixtures.SnapshotTests()
        f.setUp()
        self.groups = f.groups
        raw = f.store.get(f.ledger.key)[0]
        self.source = FakePrimary(raw, f.ledger.key)
        self.binding = dict(bucket=self.source.name, generation=12,
                            stateRef=fixtures.ref(1), workerId=fixtures.ref(2),
                            ownerRef=fixtures.ref(3), selectionSha256=fingerprint(self.groups),
                            snapshotSha256=hashlib.sha256(raw).hexdigest())
        self.pin = fingerprint(self.binding)

    def inspect(self):
        return inspect_primary(self.source, self.groups, self.binding, binding_sha256=self.pin)

    def test_exact_primary(self):
        report = self.inspect()
        self.assertEqual(self.source.calls, ['metadata','download','metadata'])
        self.assertEqual(report['comparison']['counts']['DEVELOPMENT']['records'], 1)
        self.assertFalse(report['comparison']['freezeAuthorized'])
        self.assertNotIn(self.binding['ownerRef'], str(report))
        self.assertNotIn(self.binding['bucket'], str(report))

    def test_no_read_on_changed_inputs(self):
        self.groups.reverse()
        with self.assertRaises(ProtocolError):
            self.inspect()
        self.groups.reverse()
        self.source.name = 'backup'
        with self.assertRaises(ProtocolError):
            self.inspect()
        self.source.name = self.binding['bucket']
        self.binding['generation'] += 1
        with self.assertRaises(ProtocolError):
            self.inspect()
        self.assertEqual(self.source.calls, [])

    def test_race_at_each_step(self):
        for step in (1,2,3):
            self.source.calls.clear()
            self.source.change_at = step
            with self.assertRaisesRegex(RuntimeError,'precondition failed'):
                self.inspect()
            self.assertEqual(len(self.source.calls), step)

    def test_length_and_digest(self):
        self.source.length = LIMIT+1
        with self.assertRaisesRegex(ProtocolError,'S1_PRIMARY_METADATA'):
            self.inspect()
        self.assertEqual(self.source.calls,['metadata'])
        self.source.length = len(self.source.raw)-1
        with self.assertRaisesRegex(ProtocolError,'S1_PRIMARY_LENGTH'):
            self.inspect()
        self.source.length += 1
        self.source.raw = b'!' + self.source.raw[1:]
        with self.assertRaisesRegex(ProtocolError,'S1_SNAPSHOT_BYTES'):
            self.inspect()
