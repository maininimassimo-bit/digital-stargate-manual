import datetime as dt
import hashlib
import json
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor

from tools.pixinsight.local_pilot.broker import ProtocolError
from . import test_origin_storage as fixtures
from .origin_redemption import redemption_provider


class Journal(fixtures.Bucket):
    def __init__(self, writes):
        super().__init__('journal-test', writes)
        self.lock = threading.Lock()

    def blob(self, key):
        blob = super().blob(key)
        upload = blob.upload_from_string

        def conditional(data, **options):
            with self.lock:
                if self.raw is not None:
                    if key != self.key:
                        raise AssertionError('Renewal changed the journal key')
                    raise FileExistsError
                upload(data, **options)

        blob.upload_from_string = conditional
        return blob


class RedemptionTests(unittest.TestCase):
    def setUp(self):
        self.t = fixtures.StorageTests()
        self.t.setUp()
        self.journal = Journal(self.t.writes)
        a = self.t.args
        now = dt.datetime.now(dt.timezone.utc)
        self.stamp = now.isoformat()
        self.permit = dict(protocol='S1_DEVELOPMENT_CREATE_ONCE_V1',
                           bindingSha256=a['binding_sha256'], workerId=a['worker_id'],
                           ownerRef=a['owner_ref'], journal=self.journal.name,
                           historySha256='a'*64, notBefore=(now-dt.timedelta(minutes=1)).isoformat(),
                           expires=(now+dt.timedelta(minutes=1)).isoformat())
        self.args = (a['binding_sha256'], a['worker_id'], a['owner_ref'], self.stamp, 'b'*64)

    def provider(self, **changes):
        raw = json.dumps(dict(self.permit, **changes), sort_keys=True, separators=(',', ':')).encode()
        return redemption_provider(self.journal, raw, trusted_sha256=hashlib.sha256(raw).hexdigest())

    def test_consumed_before_storage(self):
        self.t.args['consume_once'] = self.provider()
        result = self.t.attempt()
        self.assertEqual(self.t.writes, ['journal-test', 'backup-test', 'primary-test'])
        for key in ('snapshotSha256', 'recordedUTC', 'bindingSha256'):
            self.assertEqual(json.loads(self.journal.raw)[key], result[key])

    def test_concurrent_and_renewed(self):
        barrier = threading.Barrier(2)

        def attempt(n):
            consume = self.provider(historySha256=str(n)*64)
            barrier.wait(timeout=10)
            try:
                return consume(*self.args)
            except FileExistsError:
                return False

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(attempt, [1, 2])), [False, True])
        with self.assertRaises(FileExistsError):
            self.provider()(*self.args)
        self.assertEqual(self.t.writes, ['journal-test'])

    def test_uncertain_consumption(self):
        self.t.args['consume_once'] = self.provider()
        self.journal.failure = 'lost'
        with self.assertRaises(TimeoutError):
            self.t.attempt()
        self.t.args['consume_once'] = self.provider()
        with self.assertRaises(FileExistsError):
            self.t.attempt()
        self.assertEqual(self.t.writes, ['journal-test'])

    def test_reject(self):
        with self.assertRaises(ProtocolError):
            redemption_provider(self.journal, b'{}', trusted_sha256='0'*64)
        for changes in (dict(expires=self.stamp), dict(journal='other'), dict(workerId='a'*32),
                        dict(ownerRef='b'*32), dict(bindingSha256='c'*64), dict(protocol='other'),
                        dict(historySha256=''), dict(notBefore=self.permit['expires'])):
            with self.subTest(changes=changes), self.assertRaises(ProtocolError):
                self.provider(**changes)(*self.args)
        self.assertEqual(self.t.writes, [])
