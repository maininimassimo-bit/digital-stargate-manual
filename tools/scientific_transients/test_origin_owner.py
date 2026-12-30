import hashlib
import json
import unittest
from unittest.mock import patch

from tools.pixinsight.local_pilot.transport_http import AuthError
from tools.pixinsight.local_pilot.broker import ProtocolError
from .origin_owner import publish_approval, approved_provider
from . import test_origin_redemption as lab


class OwnerTests(unittest.TestCase):
    def setUp(self):
        r = lab.RedemptionTests()
        r.setUp()
        self.t, self.journal = r.t, r.journal
        self.approvals = lab.Journal(self.t.writes)
        self.approvals.name = 'approval-test'
        self.raw = json.dumps(r.permit, sort_keys=True, separators=(',', ':')).encode()
        pin = hashlib.sha256(self.raw).hexdigest()
        self.decision = dict(action='APPROVE_S1_DEVELOPMENT_ORIGIN', permitSha256=pin)
        self.config = dict(approvals_name=self.approvals.name, permit_pin=pin,
                           history_pin=r.permit['historySha256'])
        self.owner = dict(client_id='lab', owner_email='lab@example.invalid',
                          owner_ref=r.permit['ownerRef'], journal_name=self.journal.name)
        mock = patch('tools.scientific_transients.origin_owner.google_owner', return_value=None)
        self.auth = mock.start()
        self.addCleanup(mock.stop)

    def publish(self, **changes):
        return publish_approval(self.approvals, self.raw, self.decision, 'synthetic',
                                **{**self.config, **self.owner, **changes})

    def consume(self, generation=12):
        self.t.args['consume_once'] = approved_provider(
            self.approvals, self.journal, self.raw, generation=generation, **self.config)
        return self.t.attempt()

    def test_handoff(self):
        receipt = self.publish()
        self.auth.assert_called_once_with('synthetic', 'lab', 'lab@example.invalid')
        self.assertEqual(self.raw, self.approvals.raw)
        self.consume(receipt['generation'])
        self.assertEqual(self.t.writes, ['approval-test', 'journal-test', 'backup-test', 'primary-test'])
        with self.assertRaises(FileExistsError):
            self.publish()

    def test_denials(self):
        for change in (dict(history_pin='0'*64), dict(owner_ref='1'*32),
                       dict(approvals_name='other'), dict(journal_name='other')):
            with self.assertRaises(ProtocolError):
                self.publish(**change)
        self.decision['action'] = 'VIEW'
        with self.assertRaises(ProtocolError):
            self.publish()
        self.decision['action'] = 'APPROVE_S1_DEVELOPMENT_ORIGIN'
        self.auth.side_effect = AuthError()
        with self.assertRaises(AuthError):
            self.publish()
        self.assertEqual(self.t.writes, [])

    def test_readback(self):
        self.publish()
        for failure in ('altered', 'changed'):
            self.approvals.failure = failure
            with self.assertRaises(ProtocolError):
                self.consume()
        self.assertEqual(self.t.writes, ['approval-test'])
