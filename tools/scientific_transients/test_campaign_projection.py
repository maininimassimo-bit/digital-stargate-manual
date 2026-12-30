"""Private queue composition with in-memory stores and synthetic admissions."""
import concurrent.futures
import unittest

from tools.pixinsight.local_pilot.broker import ProtocolError
from tools.scientific_registry.ingestion_storage import MemoryStore, BackedUpStore
from tools.scientific_transients.confirmatory_campaign import fingerprint
from tools.scientific_transients.queue import (
    TransientQueue, CAMPAIGN_PROFILE, CAMPAIGN_ORIGIN_FIELDS,
)
from tools.scientific_transients.reservation_intent import validate_fresh_job
from tools.scientific_transients.test_queue import WORKER, ROOT, REQUEST, BINDING


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        store = BackedUpStore(MemoryStore(), MemoryStore())
        self.q = TransientQueue(store, WORKER, state_ref='e'*32, capacity_profile=CAMPAIGN_PROFILE)
        self.guard = self.q._campaign_guard = object()
        self.q.register(BINDING)
        self.origin = {k: 'a'*64 for k in CAMPAIGN_ORIGIN_FIELDS if k.endswith('Sha256')}
        self.origin.update(protocol='DSG_CAMPAIGN_JOB_ORIGIN_V1', workerId=WORKER, rootId=ROOT,
                           ordinal=0, planRef='c'*32, witnessRef='f'*32, bindingSha256=fingerprint(BINDING))
        self.job = 'TRN_' + REQUEST['requestId']
        self.request = dict(jobId=self.job, workerId=WORKER, rootId=ROOT,
                            bindingRef=BINDING['bindingRef'], reservationRef='9'*32)

    def project(self):
        return self.q._create_campaign(REQUEST, BINDING, self.origin, guard=self.guard)

    def reserve(self):
        return self.q._reserve_campaign_once(self.request, self.origin, '7'*64, guard=self.guard)

    def public(self, row):
        for key in ('leaseToken', 'campaignOrigin', 'campaignReservation', 'reservationIntent'):
            self.assertNotIn(key, row)

    def test_isolation_and_freshness(self):
        self.public(self.project())
        for reserved in (False, True):
            if reserved:
                fresh = self.reserve()
                self.assertEqual(fresh['disposition'], 'CREATED')
                validate_fresh_job(fresh['job'], self.request, BINDING)
                self.assertEqual(self.reserve(), dict(disposition='RECONCILIATION_REQUIRED', job=None))
            self.public(self.project())
            self.public(self.q.status(self.job))
            with self.assertRaises(ProtocolError):
                self.q.claim(dict(workerId=WORKER, rootId=ROOT))
            with self.assertRaises(ProtocolError):
                self.q.reserve_once(self.request)
            for request in [REQUEST, dict(REQUEST, requestId='0'*32)]:
                with self.assertRaises(ProtocolError):
                    self.q.create(request)
            before = self.q.store.get(self.q.state_key)
            snap = self.q._campaign_technical_snapshot(self.job, guard=self.guard)
            self.assertIs(snap['reservationConsumed'], reserved)
            self.assertNotIn('leaseToken', snap)
            self.assertEqual(before, self.q.store.get(self.q.state_key))

    def test_generic_job_blocks_projection(self):
        self.q.create(dict(REQUEST, requestId='0'*32))
        with self.assertRaises(ProtocolError):
            self.project()

    def test_collision_and_invalid_context(self):
        self.project()
        for key, value in [('ordinal', False), ('rootId', '1'*32), ('workerId', '0'*32),
                           ('bindingSha256', '2'*64), ('intentSha256', '3'*64)]:
            origin = dict(self.origin, **{key: value})
            with self.subTest(key=key), self.assertRaises(ProtocolError):
                self.q._reserve_campaign_once(self.request, origin, '7'*64, guard=self.guard)
        for guard in (None, {}, object()):
            with self.assertRaises(ProtocolError):
                self.q._campaign_snapshot(self.job, guard=guard)
        self.assertEqual(self.reserve()['disposition'], 'CREATED')
        with self.assertRaises(ProtocolError):
            self.q._reserve_campaign_once(self.request, self.origin, '8'*64, guard=self.guard)

    def test_cancel_before_reserve(self):
        self.project()
        self.q.cancel(self.job)
        self.assertEqual(self.q._campaign_fenced_snapshot(self.job, guard=self.guard)['state'], 'CANCELLED')
        with self.assertRaises(ProtocolError):
            self.reserve()

    def test_concurrent_projection_alias(self):
        def create(key):
            try:
                return self.q._create_campaign(dict(REQUEST, requestId=key*32), BINDING,
                                               self.origin, guard=self.guard)['jobId']
            except ProtocolError as exc:
                self.assertIn('TRANSIENT_CAMPAIGN_SLOT_CONFLICT', str(exc))
                return None

        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            results = list(pool.map(create, ['0', '1']))
        self.assertEqual(results.count(None), 1)
        winner = results.index(None) ^ 1
        self.assertEqual(create(str(winner)), results[winner])
        self.assertEqual(len(self.q._read()[0]['jobs']), 1)

    def test_concurrent(self):
        self.project()
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            responses = list(pool.map(lambda _: self.reserve(), range(2)))
        self.assertCountEqual([r['disposition'] for r in responses], ['CREATED', 'RECONCILIATION_REQUIRED'])
        self.assertEqual(sum(r['job'] is not None for r in responses), 1)
