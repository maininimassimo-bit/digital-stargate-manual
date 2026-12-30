"""Synthetic snapshots only."""
import copy
import hashlib
import unittest

from tools.pixinsight.local_pilot.broker import ProtocolError, encode
from tools.scientific_registry.ingestion_storage import MemoryStore
from tools.scientific_transients.confirmatory_campaign import ConfirmatoryCampaigns, fingerprint
from tools.scientific_transients.snapshot_overlap import compare_snapshot


def ref(i):
    return f'{i:032x}'


def sha(i):
    return f'{i:064x}'


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.groups = [[dict(exposureRef=ref(j), sha256=sha(1000+j),
                             metadataSha256=sha(2000+j)) for j in range(i,i+3)]
                       for i in range(1,178,3)]
        self.store = MemoryStore()
        self.ledger = ConfirmatoryCampaigns(self.store, ref(1), ref(2), ref(3), lambda _: None)
        self.item = dict(purpose='DEVELOPMENT', witnessRef=ref(80),
                         correlationRef=ref(81), reportSha256=sha(5000), frames=[
            dict(frameRef=ref(500+i), exposureRef=ref(500+i), sha256=sha(500+i),
                 metadataSha256=sha(800+i), bandpassSha256=sha(55), role='UNKNOWN',
                 acquiredUTC=None, calibration='UNKNOWN', uncertainty='UNKNOWN',
                 timeStatus='UNKNOWN') for i in range(3)])
        self.ledger.register_inputs(self.item)

    def compare(self, **kw):
        raw = self.store.get(self.ledger.key)[0]
        params = dict(raw=raw, groups=self.groups, snapshot_sha256=hashlib.sha256(raw).hexdigest(),
                      selection_sha256=fingerprint(self.groups), state_ref=ref(1),
                      worker_id=ref(2), owner_ref=ref(3))
        return compare_snapshot(**{**params, **kw})

    def test_absence_does_not_authorize(self):
        before = self.store.get(self.ledger.key)
        out = self.compare()
        self.assertEqual(out['counts']['ALL']['matchingCandidates'], 0)
        for k in ('authenticated','separationEstablished','freezeAuthorized','frameRefsCompared'):
            self.assertIs(out[k], False)
        self.assertEqual(before, self.store.get(self.ledger.key))

    def test_partial_matches_union_and_repeat(self):
        for i,k in enumerate(('sha256','metadataSha256','exposureRef')):
            row = copy.deepcopy(self.item)
            row.update(purpose='SYNTHETIC', witnessRef=ref(100+i))
            row['frames'][0][k] = self.groups[0][i][k]
            row['frames'][1]['sha256'] = self.groups[0][0]['sha256']
            self.ledger.register_inputs(row)
        counts = self.compare()['counts']
        self.assertEqual(counts['SYNTHETIC']['matchingCandidates'], 3)
        self.assertEqual(counts['ALL']['byKey'], dict(exposureRef=1,sha256=1,metadataSha256=1))
        self.assertEqual(counts['DEVELOPMENT']['matchingCandidates'], 0)

    def test_pins_and_shape(self):
        for kw in [dict(owner_ref=ref(99)),dict(worker_id=ref(99)),dict(snapshot_sha256=sha(9)),
                   dict(groups=self.groups[::-1]),dict(groups=self.groups[:-1]),
                   dict(selection_sha256=sha(9))]:
            with self.subTest(kw=list(kw)), self.assertRaises(ProtocolError):
                self.compare(**kw)
        self.groups[1][2]['metadataSha256'] = self.groups[0][0]['metadataSha256']
        with self.assertRaisesRegex(ProtocolError, 'S1_SELECTION_REUSE'):
            self.compare()

    def test_reencoded_exposure_in_frozen_plan(self):
        from tools.scientific_transients.test_confirmatory_campaign import CampaignTests
        fixture = CampaignTests()
        fixture.setUp()
        self.store, self.ledger = fixture.store, fixture.service
        self.groups[0][0]['exposureRef'] = fixture.inputs[0]['frames'][0]['exposureRef']
        for triplet in self.groups:
            for frame in triplet:
                frame['sha256'] = sha(int(frame['sha256'], 16) + 9000)
        self.assertEqual(self.compare()['counts']['FROZEN']['records'], 0)
        fixture.freeze()
        counts = self.compare()['counts']
        self.assertEqual(counts['FROZEN']['records'], 59)
        self.assertEqual(counts['FROZEN']['matchingCandidates'], 1)
        self.assertEqual(counts['ALL']['byKey'], dict(exposureRef=1,sha256=0,metadataSha256=0))

    def test_inner_tampering(self):
        state,_ = self.ledger._read()
        state['inputs'][0]['request']['frames'][0]['sha256'] = sha(8)
        state['stateSha256'] = fingerprint({k:v for k,v in state.items() if k != 'stateSha256'})
        raw = encode(state)
        with self.assertRaisesRegex(ProtocolError, 'CAMPAIGN_INPUT_INTEGRITY'):
            self.compare(raw=raw, snapshot_sha256=hashlib.sha256(raw).hexdigest())
