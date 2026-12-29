import unittest
from unittest.mock import patch

from tools.pixinsight.local_pilot.broker import ProtocolError
from tools.scientific_registry.ingestion_storage import MemoryStore, Conflict
from . import test_confirmatory_campaign as fixtures
from .development_origin import initialize_development, fingerprint


class OriginTests(unittest.TestCase):
    def setUp(self):
        fixture = fixtures.CampaignTests()
        fixture.setUp()
        self.ledger = fixture.service
        self.store = self.ledger.store = MemoryStore()
        self.batch = [dict(x, purpose='DEVELOPMENT') for x in fixture.inputs[:2]]
        self.pin = self.compute()

    def compute(self):
        return fingerprint(dict(protocol='S1_DEVELOPMENT_ORIGIN_V1', key=self.ledger.key,
                                workerId=self.ledger.worker_id, ownerRef=self.ledger.owner_ref,
                                requests=self.batch))

    def run_once(self):
        return initialize_development(self.ledger, self.batch, expected_origin_sha256=self.pin)

    def test_roundtrip(self):
        result = self.run_once()
        state, gen = self.ledger._read()
        self.assertEqual(result, dict(stateSha256=state['stateSha256'], generation=gen, count=2))
        self.assertEqual([x['request'] for x in state['inputs']], self.batch)
        self.assertEqual(state['plans'], [])
        with self.assertRaises(ProtocolError):
            self.run_once()
        self.assertEqual(self.store.serial, 1)

    def test_invalid(self):
        for batch in ([], self.batch * 222, self.batch * 2,
                      [dict(self.batch[0], purpose='CONFIRMATORY_RESERVED_REAL')],
                      [dict(self.batch[0], purpose='SYNTHETIC')]):
            self.batch = batch
            self.pin = self.compute()
            with self.assertRaises(ProtocolError):
                self.run_once()
        self.assertEqual(self.store.serial, 0)

    def test_order_and_binding(self):
        self.batch.reverse()
        with self.assertRaises(ProtocolError):
            self.run_once()
        self.batch.reverse()
        self.ledger.owner_ref = fixtures.ref(77)
        with self.assertRaises(ProtocolError):
            self.run_once()
        self.assertEqual(self.store.serial, 0)

    def test_collision(self):
        with patch.object(self.store, 'put', side_effect=Conflict('race')) as put:
            with self.assertRaises(Conflict):
                self.run_once()
            self.assertEqual(put.call_count, 1)
            self.assertEqual(put.call_args.args[-1], 0)

    def test_changed_readback(self):
        get = self.store.get
        def changed(key):
            raw, gen = get(key)
            return (raw, gen + 1) if raw else (raw, gen)
        with patch.object(self.store, 'get', changed):
            with self.assertRaises(ProtocolError):
                self.run_once()
        self.assertEqual(self.store.serial, 1)
