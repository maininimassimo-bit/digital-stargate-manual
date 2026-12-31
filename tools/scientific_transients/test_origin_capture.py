import unittest
from unittest.mock import Mock

from tools.pixinsight.local_pilot.broker import ProtocolError
from . import test_origin_reconciliation as fixtures
from .origin_capture import capture_spent, capture_stable_spent


class CaptureTests(unittest.TestCase):
    def prepare(self, lost=None):
        t = fixtures.ReconciliationTests()
        t.capture(lost)
        self.t = t
        self.handles = []
        for field, name in [('primary', t.t.primary.name), ('recovery', t.t.backup.name),
                            ('spent', t.args['journal_name'])]:
            handle = Mock(spec=['get_blob', 'blob'])
            handle.name = name
            self.handles.append(handle)
            observation = t.args[field]
            if not observation:
                handle.get_blob.return_value = None
                continue
            key, gen, raw = observation
            for blob in (handle.get_blob.return_value, handle.blob.return_value):
                blob.name, blob.generation, blob.size = key, gen, len(raw)
            handle.blob.return_value.download_as_bytes.return_value = raw

    def run_capture(self, collect=capture_spent):
        return collect(*self.handles, self.t.t.binding, self.t.t.requests,
                       permit_bytes=self.t.args['permit_bytes'],
                       permit_sha256=self.t.args['permit_sha256'])

    def test_equal_observations_preserve_manual_review(self):
        for loss in ('journal', 'backup', 'primary', None):
            self.prepare(loss)
            result = self.run_capture(capture_stable_spent)
            self.assertEqual(result['matchingCaptures'], 2)
            self.assertEqual(result['report'], self.t.inspect())
            self.assertTrue(result['report']['manualReviewRequired'])
            self.assertFalse(result['report']['retryAuthorized'])
            for bucket in self.handles:
                self.assertEqual(bucket.get_blob.call_count, 2)

    def test_generation_only_change_between_passes(self):
        for index in range(3):
            self.prepare()
            handle = self.handles[index]
            meta, blob = handle.get_blob.return_value, handle.blob.return_value
            newer = Mock(generation=13, size=meta.size)
            newer.name = meta.name
            newer.download_as_bytes.return_value = blob.download_as_bytes.return_value
            handle.get_blob.side_effect = [meta, newer]
            handle.blob.side_effect = [blob, blob, newer, newer]
            with self.assertRaisesRegex(ProtocolError, 'CAPTURE_DIVERGED'):
                self.run_capture(capture_stable_spent)
            newer.reload.assert_called_once_with(if_generation_match=13, timeout=30, retry=None)

    def test_disappearance_and_error_between_passes(self):
        for index in (0, 1):
            for final, error in ((None, ProtocolError), (TimeoutError(), TimeoutError)):
                self.prepare()
                read = self.handles[index].get_blob
                read.side_effect = [read.return_value, final]
                with self.assertRaises(error):
                    self.run_capture(capture_stable_spent)
                self.assertEqual(read.call_count, 2)

    def test_partial_and_complete(self):
        for loss in ('journal', 'backup', 'primary', None):
            self.prepare(loss)
            result = self.run_capture()
            self.assertEqual(result['report'], self.t.inspect())
            for key, bucket in zip(('primary', 'recovery', 'spent'), self.handles):
                obs = self.t.args[key]
                self.assertEqual(result['observations'][key], obs)
                if obs:
                    bucket.get_blob.assert_called_once_with(obs[0], timeout=30, retry=None)
                    blob = bucket.blob.return_value
                    blob.download_as_bytes.assert_called_once_with(
                        if_generation_match=12, raw_download=True, timeout=120, retry=None)
                    blob.reload.assert_called_once_with(if_generation_match=12, timeout=30, retry=None)
                else:
                    bucket.blob.assert_not_called()

    def test_invalid_or_unavailable_journal(self):
        for failure in ('missing', 'changed', 'denied', 'large', 'short'):
            self.prepare()
            p, b, j = self.handles
            if failure == 'missing':
                j.get_blob.return_value = None
            if failure == 'changed':
                j.blob.return_value.generation = 13
            if failure == 'denied':
                j.get_blob.side_effect = PermissionError
            if failure == 'large':
                j.get_blob.return_value.size = 4097
            if failure == 'short':
                j.blob.return_value.download_as_bytes.return_value = b'x'
            with self.assertRaises(PermissionError if failure == 'denied' else ProtocolError):
                self.run_capture()
            p.get_blob.assert_not_called()
            b.get_blob.assert_not_called()

    def test_wrong_store_and_snapshot_races(self):
        self.prepare()
        self.handles[0].name = 'other'
        with self.assertRaises(ProtocolError):
            self.run_capture()
        self.handles[2].get_blob.assert_not_called()
        for index in (0, 1):
            self.prepare()
            self.handles[index].blob.return_value.reload.side_effect = TimeoutError
            with self.assertRaises(TimeoutError):
                self.run_capture()
