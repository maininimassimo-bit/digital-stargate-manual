import hashlib
import unittest

from tools.pixinsight.local_pilot.broker import ProtocolError
from tools.scientific_registry.ingestion_storage import MemoryStore
from . import test_confirmatory_campaign as fixtures
from .development_origin import initialize_development, fingerprint
from .origin_evidence import compare_origin


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        f = fixtures.CampaignTests()
        f.setUp()
        ledger = f.service
        ledger.store = MemoryStore()
        cls.batch = [dict(x, purpose='DEVELOPMENT') for x in f.inputs[:2]]
        pin = fingerprint(dict(protocol='S1_DEVELOPMENT_ORIGIN_V1', key=ledger.key,
                               workerId=ledger.worker_id, ownerRef=ledger.owner_ref,
                               requests=cls.batch))
        cls.args = dict(state_ref=fixtures.ref(1), worker_id=ledger.worker_id,
                        owner_ref=ledger.owner_ref, origin_sha256=pin,
                        recorded_utc=ledger.clock().isoformat())
        initialize_development(ledger, cls.batch, expected_origin_sha256=pin)
        raw, generation = ledger.store.get(ledger.key)
        cls.primary = ledger.key, generation, raw
        def sha(b):
            return hashlib.sha256(b).hexdigest()
        cls.backup = 'recovery/'+sha(ledger.key.encode())+'/'+sha(raw), 17, raw

    def test_partial_and_complete(self):
        for p in (None, self.primary):
            for b in (None, self.backup):
                result = compare_origin(p, b, self.batch, **self.args)
                self.assertEqual(result['primary']['status'], 'MATCH' if p else 'UNOBSERVED')
                self.assertEqual(result['recovery']['status'], 'MATCH' if b else 'UNOBSERVED')
                for k in ('acknowledgementVerified', 'historyReconciled',
                          'retryAuthorized', 'writeAuthorized'):
                    self.assertIs(result[k], False)

    def test_competing_and_changed(self):
        for raw in (b'other', self.primary[2]+b' '):
            p = self.primary[0], 2, raw
            result = compare_origin(p, self.backup, self.batch, **self.args)
            self.assertEqual(result['primary']['status'], 'DIFFERENT')
            self.assertEqual(result['recovery']['status'], 'MATCH')
            with self.assertRaises(ProtocolError):
                compare_origin(None, (self.backup[0], 17, raw), self.batch, **self.args)

    def test_bad_evidence(self):
        for p in ((), self.backup, (self.primary[0], True, b'x'),
                  (self.primary[0], 0, b'x'), (self.primary[0], 1, bytearray(b'x'))):
            with self.assertRaises(ProtocolError):
                compare_origin(p, None, self.batch, **self.args)

    def test_scope_and_time(self):
        with self.assertRaises(ProtocolError):
            compare_origin(None, None, self.batch[::-1], **self.args)
        for k in ('worker_id', 'state_ref', 'owner_ref', 'origin_sha256', 'recorded_utc'):
            with self.assertRaises(ProtocolError):
                compare_origin(None, None, self.batch, **{**self.args, k: fixtures.ref(77)})
        args = dict(self.args, recorded_utc='2026-10-15T00:00:01+00:00')
        result = compare_origin(self.primary, self.backup, self.batch, **args)
        self.assertEqual(result['primary']['status'], 'DIFFERENT')
        self.assertEqual(result['recovery']['status'], 'DIFFERENT')
