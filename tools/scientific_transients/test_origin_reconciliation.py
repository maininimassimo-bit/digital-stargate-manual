import hashlib
import json
import unittest

from tools.pixinsight.local_pilot.broker import ProtocolError
from . import test_origin_redemption as fixtures
from .origin_reconciliation import inspect_spent


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii')


class ReconciliationTests(unittest.TestCase):
    def capture(self, lost=None):
        f = fixtures.RedemptionTests()
        f.setUp()
        self.t = f.t
        self.t.args['consume_once'] = f.provider()
        if lost:
            {'journal': f.journal, 'backup': f.t.backup, 'primary': f.t.primary}[lost].failure = 'lost'
            with self.assertRaises(TimeoutError):
                self.t.attempt()
        else:
            self.t.attempt()

        def observed(bucket):
            return None if bucket.raw is None else (bucket.key, 12, bucket.raw)

        self.permit = f.permit
        raw = encode(self.permit)
        self.args = dict(journal_name=f.journal.name, permit_bytes=raw,
                         permit_sha256=hashlib.sha256(raw).hexdigest(),
                         spent=observed(f.journal), primary=observed(f.t.primary),
                         recovery=observed(f.t.backup))

    def inspect(self, **changes):
        return inspect_spent(self.t.binding, self.t.requests, **dict(self.args, **changes))

    def test_loss_at_every_write(self):
        for lost, p, r in [('journal', 'UNOBSERVED', 'UNOBSERVED'),
                           ('backup', 'UNOBSERVED', 'MATCH'),
                           ('primary', 'MATCH', 'MATCH'), (None, 'MATCH', 'MATCH')]:
            with self.subTest(lost=lost):
                self.capture(lost)
                before = self.t.writes.copy()
                result = self.inspect()
                self.assertEqual(self.inspect(), result)
                self.assertEqual(self.t.writes, before)
                self.assertEqual((result['primary']['status'], result['recovery']['status']), (p, r))
                self.assertTrue(result['manualReviewRequired'])
                for flag in ('retryAuthorized', 'writeAuthorized', 'acknowledgementVerified',
                             'historyReconciled'):
                    self.assertFalse(result[flag])

    def test_bad_journal(self):
        self.capture()
        key, generation, raw = self.args['spent']
        data = json.loads(raw)
        for spent in (None, (key, True, raw), (key, 0, raw), (key+'x', generation, raw),
                      (key, generation, raw+b' '), (key, generation, b'x'*4097)):
            with self.assertRaises(ProtocolError):
                self.inspect(spent=spent)
        for name, value in [('recordedUTC', self.permit['expires']), ('permitSha256', 'f'*64),
                            ('snapshotSha256', 'f'*64), ('bindingSha256', 'f'*64)]:
            with self.assertRaises(ProtocolError):
                self.inspect(spent=(key, generation, encode(dict(data, **{name: value}))))

    def test_mismatch_and_absence(self):
        self.capture()
        key, generation, raw = self.args['primary']
        r = self.inspect(primary=(key, generation, raw+b' '), recovery=None)
        self.assertEqual(r['primary']['status'], 'DIFFERENT')
        self.assertEqual(r['recovery']['status'], 'UNOBSERVED')
        self.assertFalse(r['retryAuthorized'])
        for changes in (dict(permit_sha256='0'*64), dict(journal_name='other'),
                        dict(recovery=self.args['primary'])):
            with self.assertRaises(ProtocolError):
                self.inspect(**changes)
        self.t.binding['primary'] = 'other'
        with self.assertRaises(ProtocolError):
            self.inspect()
