import hashlib
import unittest

from tools.pixinsight.local_pilot.broker import ProtocolError
from . import test_confirmatory_campaign as fixtures
from .origin_evidence import compare_origin
from .origin_storage import create_origin
from .origin_inspection import fingerprint


class Bucket:
    def __init__(self, name, writes):
        self.name, self.writes = name, writes
        self.raw = self.key = self.failure = None
        self.reads = 0

    def list_blobs(self, **kw):
        if self.raw is not None:
            yield object()

    def blob(self, key):
        bucket = self

        class Blob:
            def upload_from_string(self, raw, **kw):
                assert kw['retry'] is None and kw['if_generation_match'] == 0
                assert self.cache_control == 'no-store'
                bucket.writes.append(bucket.name)
                if bucket.failure == 'collision':
                    raise FileExistsError
                bucket.raw, bucket.key = raw, key
                if bucket.failure == 'lost':
                    raise TimeoutError
                self.generation = True if bucket.failure == 'bad' else 12

            def reload(self, **kw):
                assert key == bucket.key and kw['if_generation_match'] == 12
                assert kw['retry'] is None and not hasattr(self, 'generation')
                self.size = len(bucket.raw)
                self.generation = 13 if bucket.failure == 'changed' else 12

            def download_as_bytes(self, **kw):
                assert kw['raw_download'] and kw['retry'] is None
                assert key == bucket.key and kw['if_generation_match'] == 12
                assert not hasattr(self, 'generation')
                bucket.reads += 1
                if bucket.failure == 'altered' or (bucket.failure == 'late' and bucket.reads == 2):
                    return b'corrupt'
                return bucket.raw

        return Blob()


class StorageTests(unittest.TestCase):
    def setUp(self):
        fixture = fixtures.CampaignTests()
        fixture.setUp()
        self.requests = [dict(x, purpose='DEVELOPMENT') for x in fixture.inputs[:2]]
        self.writes = []
        self.primary = Bucket('primary-test', self.writes)
        self.backup = Bucket('backup-test', self.writes)
        self.pin = fingerprint(dict(protocol='S1_DEVELOPMENT_ORIGIN_V1', key=fixture.service.key,
                                    workerId=fixtures.ref(2), ownerRef=fixtures.ref(3),
                                    requests=self.requests))
        self.binding = dict(primary=self.primary.name, backup=self.backup.name,
                            originSha256=self.pin, stateRef=fixtures.ref(1))
        self.calls = []
        self.args = dict(binding_sha256=fingerprint(self.binding), worker_id=fixtures.ref(2),
                         owner_ref=fixtures.ref(3), consume_once=self.redeem)

    def redeem(self, *args):
        self.calls.append(args)
        return len(self.calls) == 1

    def attempt(self):
        return create_origin(self.primary, self.backup, self.binding, self.requests, **self.args)

    def test_roundtrip(self):
        result = self.attempt()
        self.assertEqual(self.writes, ['backup-test', 'primary-test'])
        self.assertEqual((self.primary.reads, self.backup.reads), (2, 2))
        self.assertEqual(self.calls, [(fingerprint(self.binding), fixtures.ref(2), fixtures.ref(3),
                                       result['recordedUTC'], hashlib.sha256(self.primary.raw).hexdigest())])
        report = compare_origin((self.primary.key, 12, self.primary.raw),
                                (self.backup.key, 12, self.backup.raw), self.requests,
                                state_ref=fixtures.ref(1), worker_id=fixtures.ref(2),
                                owner_ref=fixtures.ref(3), origin_sha256=self.pin,
                                recorded_utc=result['recordedUTC'])
        self.assertEqual(report['primary']['status'], 'MATCH')
        self.assertEqual(report['recovery']['status'], 'MATCH')
        with self.assertRaises(ProtocolError):
            self.attempt()
        self.assertEqual(len(self.calls), 1)

    def test_no_write_without_mandate(self):
        for value in (False, None, 1, 'true'):
            self.args['consume_once'] = lambda *a: value
            with self.assertRaises(ProtocolError):
                self.attempt()
        self.assertFalse(self.writes)

    def test_changed_binding_or_worker(self):
        for k in ('binding_sha256', 'worker_id', 'owner_ref'):
            before = self.args[k]
            self.args[k] = fixtures.ref(55)
            with self.assertRaises(ProtocolError):
                self.attempt()
            self.args[k] = before
        self.requests.reverse()
        with self.assertRaises(ProtocolError):
            self.attempt()
        self.assertFalse(self.calls)
        self.assertFalse(self.writes)

    def test_race_at_redemption(self):
        def collision(*args):
            self.primary.raw = b'existing'
            return True

        self.args['consume_once'] = collision
        with self.assertRaises(ProtocolError):
            self.attempt()
        self.assertFalse(self.writes)

    def test_faults(self):
        for role in ('backup', 'primary'):
            for fault in ('bad', 'lost', 'collision', 'changed', 'altered', 'late'):
                with self.subTest(role=role, fault=fault):
                    self.setUp()
                    getattr(self, role).failure = fault
                    with self.assertRaises((ProtocolError, TimeoutError, FileExistsError)):
                        self.attempt()
                    expected = ['backup-test']
                    if role == 'primary' or fault == 'late':
                        expected.append('primary-test')
                    self.assertEqual(self.writes, expected)
                    self.assertEqual(len(self.calls), 1)
