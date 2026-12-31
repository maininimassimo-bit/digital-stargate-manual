import json
import unittest
from unittest.mock import patch

from tools.pixinsight.local_pilot.broker import ProtocolError
from . import test_origin_owner as lab
from .origin_worker import dispatch, fingerprint, _sha


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':')).encode('ascii')


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.owner = o = lab.OwnerTests()
        o.setUp()
        self.addCleanup(o.doCleanups)
        self.t = o.t
        a = o.t.args
        self.token = '7'*64
        self.evidence = b'private history fixture\r\n'
        self.history = dict(protocol='S1_HISTORY_DECISION_V1', bindingSha256=a['binding_sha256'],
                            ownerRef=a['owner_ref'], evidenceSha256=_sha(self.evidence),
                            decision='FIRST_USE_CONFIRMED')
        self.config = dict(protocol='S1_DEVELOPMENT_DISPATCH_V1', workerId=a['worker_id'],
                           ownerRef=a['owner_ref'], workerSha256=_sha(self.token.encode()),
                           bindingSha256=a['binding_sha256'], approvals=o.approvals.name,
                           journal=o.journal.name, generation=12)
        self.bind_history()

    def bind_history(self):
        o = self.owner
        h = _sha(canonical(self.history))
        o.raw = canonical(dict(json.loads(o.raw), historySha256=h))
        o.config.update(history_pin=h, permit_pin=_sha(o.raw))
        o.decision['permitSha256'] = _sha(o.raw)
        self.config.update(historySha256=h, permitSha256=_sha(o.raw))

    def attempt(self, **updates):
        opts = dict(config=self.config, config_sha256=fingerprint(self.config),
                    history_bytes=canonical(self.history), evidence_bytes=self.evidence,
                    permit_bytes=self.owner.raw,
                    binding=self.t.binding, requests=self.t.requests, worker_token=self.token)
        opts.update(updates)
        return dispatch(self.t.primary, self.t.backup, self.owner.approvals,
                        self.owner.journal, **opts)

    def test_full_path(self):
        self.owner.publish()
        self.assertFalse(self.attempt()['retryAuthorized'])
        self.assertEqual(self.t.writes, ['approval-test', 'journal-test', 'backup-test', 'primary-test'])
        with self.assertRaises(ProtocolError):
            self.attempt()
        self.assertEqual(len(self.t.writes), 4)

    def test_evidence_required_before_storage_access(self):
        self.owner.publish()
        with patch.object(self.owner.approvals, 'blob') as blob, \
                patch.object(self.t.primary, 'list_blobs') as listing:
            for value in (None, '', b'', bytearray(self.evidence), self.evidence[:-1],
                          self.evidence.replace(b'\r\n', b'\n'), self.evidence + b' '):
                with self.subTest(value=type(value)), self.assertRaisesRegex(
                        ProtocolError, 'DISPATCH_EVIDENCE'):
                    self.attempt(evidence_bytes=value)
            blob.assert_not_called()
            listing.assert_not_called()
        self.assertEqual(self.t.writes, ['approval-test'])
        self.assertFalse(self.attempt()['retryAuthorized'])

    def test_empty_evidence_even_when_pinned(self):
        self.history['evidenceSha256'] = _sha(b'')
        self.bind_history()
        self.owner.publish()
        with self.assertRaisesRegex(ProtocolError, 'DISPATCH_EVIDENCE'):
            self.attempt(evidence_bytes=b'')
        self.assertEqual(self.t.writes, ['approval-test'])

    def test_untrusted(self):
        self.owner.publish()
        for change in (dict(worker_token='0'*64), dict(history_bytes=b'{}'),
                       dict(config_sha256='0'*64), dict(permit_bytes=b'{}'),
                       dict(requests=[]), dict(config=dict(self.config, generation=13))):
            with self.subTest(change=list(change)), self.assertRaises(ProtocolError):
                self.attempt(**change)
        self.owner.approvals.failure = 'altered'
        with self.assertRaises(ProtocolError):
            self.attempt()
        self.assertEqual(self.t.writes, ['approval-test'])

    def test_indeterminate(self):
        self.history['decision'] = 'UNKNOWN'
        self.bind_history()
        self.owner.publish()
        with self.assertRaises(ProtocolError):
            self.attempt()
        self.assertEqual(self.t.writes, ['approval-test'])

    def test_pinned_generation_no_longer_current(self):
        self.owner.publish()
        self.config['generation'] = 13
        blob = self.owner.approvals.blob('unused')
        with patch.object(self.owner.approvals, 'blob', return_value=blob), \
                patch.object(blob, 'reload', side_effect=FileNotFoundError) as reload:
            with self.assertRaises(FileNotFoundError):
                self.attempt()
            reload.assert_called_once_with(if_generation_match=13, retry=None, timeout=30)
        self.assertEqual(self.t.writes, ['approval-test'])

    def test_overlap(self):
        self.owner.approvals.name = self.t.primary.name
        self.config['approvals'] = self.t.primary.name
        with self.assertRaises(ProtocolError):
            self.attempt()
        self.assertEqual(self.t.writes, [])
