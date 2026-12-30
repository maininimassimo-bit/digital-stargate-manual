"""Synthetic trusted-consumer boundary. Never contacts an operational signer."""
import unittest
import json
import hashlib
import errno, os
from unittest.mock import patch

from tools.pixinsight.local_pilot.broker import ProtocolError
from tools.scientific_transients import test_campaign_worker_entry as fixtures
from tools.scientific_transients import native_supervisor
from tools.scientific_transients.test_campaign_custodian import Replica
from tools.scientific_transients.campaign_custodian import Sequential
from tools.scientific_transients.campaign_reviewed_worker import run_planned, run_reviewed
from tools.scientific_transients.campaign_review import review_subject
from tools.scientific_transients.confirmatory_campaign import fingerprint


class ReviewedTests(unittest.TestCase):
    def assert_time_stop(self, reason, ordinal):
        root = self.t.directory
        receipt = (root / 'review-consumed.json').read_bytes()
        self.assertEqual(json.loads((root / 'review-time-stop.json').read_bytes()), dict(
            reason=reason, ordinal=ordinal, reviewConsumptionSha256=hashlib.sha256(receipt).hexdigest(),
            state='RECONCILIATION_REQUIRED', implicitReplay=False, nativeStoppedAttested=False))
        self.assertFalse(json.loads((root / 'unconfirmed.json').read_bytes())['implicitReplay'])

    def setUp(self):
        f = fixtures.WorkerEntryTests()
        self.addCleanup(f.doCleanups)
        f.setUp()
        self.f = f
        self.t = f.registered()
        self.h = f.owner_handoff(self.t)
        self.event = f.f.bridge.prepare_dispatch(self.h['planRef'], self.t.owner_proposal()['request'])
        self.bridge = Replica(f.f, None)
        self.calls = 0
        self.now = 100

    def consume(self, subject, review, ledger):
        self.calls += 1
        return dict(subjectSha256=subject['subjectSha256'], reviewRef=review, ledgerRef=ledger,
                    arbSha256='1'*64, rqSha256='2'*64, ownerSha256='3'*64, consumedMs=100,
                    expiresMs=200, admissionRequested=False, launchAuthorized=False,
                    scientificValidation='NOT_VALIDATED')

    def attempt(self, consume, activation=None, **options):
        f = self.f
        entry = run_planned if options else run_reviewed
        return entry(f.inputs(), self.h, self.event, f.f.worker, provider=self.bridge,
                            consume=consume, current_sha='a'*64, reserved_operations=frozenset({'b'*32}),
                            review_ref='c'*32, ledger_ref='d'*32, utc_ms=lambda:self.now,
                            clock=lambda:f.f.elapsed, sleep=f.f.sleep, native_launch_authorized=True,
                            service_activation_sha=activation, **options)

    def window(self):
        subject = review_subject(self.t, self.h, self.event, current_sha='a'*64,
                                 reserved_operations=frozenset({'b'*32}))
        return fingerprint(['DSG_S1_WINDOW_V1','d'*32,'c'*32,subject['subjectSha256'],'a'*64,500])

    def planned(self, subject, review, ledger, snapshots, overhead, pin):
        self.assertEqual(overhead,500)
        self.assertEqual([hashlib.sha256(b).hexdigest() for b in snapshots],
                         [f['operatorPlanSha256'] for f in subject['frames']])
        return dict(self.consume(subject, review, ledger), serviceActivationSha256='a'*64,
                    expiresMs=20601, requiredMs=20500, windowPolicySha256=pin)

    def test_foreign_window_fails_before_consumption(self):
        with self.assertRaisesRegex(ProtocolError,'WINDOW_POLICY'):
            self.attempt(self.planned,'a'*64,window_policy_sha=self.window(),overhead_ms=499)
        self.assertEqual(self.calls,0)
        self.assertFalse(self.bridge.admitted)

    def test_planned_never_downgrades(self):
        with self.assertRaisesRegex(ProtocolError,'WINDOW_CONFIG'):
            self.attempt(self.consume,'a'*64,window_policy_sha=None,overhead_ms=None)
        self.assertEqual(self.calls,0)
        self.assertFalse(self.bridge.admitted)

    def test_lost_window_after_commit_prevents_acquisition(self):
        def delayed(*args):
            self.now = 101
            return self.planned(*args)
        with self.assertRaisesRegex(ProtocolError,'WINDOW_RECEIPT'):
            self.attempt(delayed,'a'*64,window_policy_sha=self.window(),overhead_ms=500)
        self.assertEqual(self.calls,1)
        self.assertFalse(self.bridge.admitted)

    def test_changed_budget_prevents_acquisition(self):
        def changed(*args):
            return dict(self.planned(*args),requiredMs=20499)
        with self.assertRaisesRegex(ProtocolError,'WINDOW_RECEIPT'):
            self.attempt(changed,'a'*64,window_policy_sha=self.window(),overhead_ms=500)
        self.assertFalse(self.bridge.admitted)

    def test_budget_bound_to_custody(self):
        pin = self.window()
        seen = []
        def capture(binding):
            seen.append(binding)
            raise ProtocolError('STOP')
        self.bridge.acquire = capture
        with self.assertRaises(ProtocolError):
            self.attempt(self.planned,'a'*64,window_policy_sha=pin,overhead_ms=500)
        self.assertEqual(len(seen),1)
        self.assertEqual(seen[0]['windowPolicySha256'],pin)
        self.assertEqual(seen[0]['expiresMs'],20601)
        self.assertEqual(seen[0]['requiredMs'],20500)

    def test_service_rejects_historical_receipt(self):
        with self.assertRaises(ProtocolError):
            self.attempt(self.consume, 'a'*64)
        self.assertEqual(self.calls, 1)
        self.assertFalse(self.bridge.admitted)

    def test_service_rejects_wrong_activation(self):
        def wrong(*args):
            return dict(self.consume(*args), serviceActivationSha256='b'*64)
        with self.assertRaisesRegex(ProtocolError, 'SERVICE_RECEIPT'):
            self.attempt(wrong, 'a'*64)
        self.assertFalse(self.bridge.admitted)

    def test_historical_consumer_rejects_service_receipt(self):
        def unexpected(*args):
            return dict(self.consume(*args), serviceActivationSha256='a'*64)
        with self.assertRaises(ProtocolError):
            self.attempt(unexpected)
        self.assertEqual(self.calls, 1)
        self.assertFalse(self.bridge.admitted)

    def test_bad_receipt_blocks_acquisition_and_second_consumption(self):
        def wrong(*args):
            return dict(self.consume(*args), subjectSha256='e'*64)
        with self.assertRaises(ProtocolError):
            self.attempt(wrong)
        with self.assertRaises(ProtocolError):
            self.attempt(self.consume)
        self.assertEqual(self.calls, 1)
        self.assertFalse(self.bridge.admitted)

    def test_lost_reply_leaves_irreversible_intent(self):
        def lost(*args):
            self.consume(*args)
            raise TimeoutError()
        with self.assertRaises(TimeoutError):
            self.attempt(lost)
        with self.assertRaises(ProtocolError):
            self.attempt(self.consume)
        self.assertEqual(self.calls, 1)
        self.assertFalse(self.bridge.admitted)

    def _expire_in_evidence(self, stage, clock_value):
        original = Sequential._entry_evidence
        calls = []
        def delayed(seq):
            original(seq)
            calls.append(None)
            if len(calls) == stage:
                self.now = clock_value
        def service(*args):
            return dict(self.consume(*args), serviceActivationSha256='a'*64)
        with patch.object(Sequential, '_entry_evidence', delayed):
            with self.assertRaises(ProtocolError):
                self.attempt(service, 'a'*64)
        self.assertEqual(len(calls), stage)
        self.assert_time_stop('REVIEW_TIME', 0)
        self.assertEqual(bool(self.bridge.admitted), stage > 1)
        self.assertEqual(self.f.f.processes, [])
        self.assertEqual(self.bridge.releases, [])
        self.assertEqual(self.calls, 1)

    def test_expiry_during_pre_acquisition_evidence(self):
        self._expire_in_evidence(1, 200)

    def _measure_fixture(self):
        collect = native_supervisor.collect_run
        def measure(*args, **kw):
            result = collect(*args, **kw)
            result['qualityCounts'] = dict(measured=1, excluded=0, incomplete=0)
            return result
        return patch.object(native_supervisor, 'collect_run', side_effect=measure)

    def _remaining(self, stage, now, completed):
        original = Sequential._entry_evidence
        calls = []
        def delayed(seq):
            original(seq)
            calls.append(seq._next)
            if len(calls) == stage:
                self.now = now
        with self._measure_fixture(), patch.object(Sequential, '_entry_evidence', delayed):
            with self.assertRaises(ProtocolError):
                self.attempt(self.planned,'a'*64,window_policy_sha=self.window(),overhead_ms=500)
        self.assertEqual(calls, [0,0,1,1,2,2][:stage])
        self.assert_time_stop('WINDOW_REMAINING', completed)
        self.assertIs(self.bridge.admitted, stage % 2 == 0)
        self.assertEqual(len(self.f.f.processes), completed)
        self.assertEqual(len(self.bridge.releases), completed)
        self.assertEqual(self.calls,1)

    def test_first_acquisition_lost_both_timeouts(self):
        self._remaining(1,601,0)

    def test_first_spawn_lost_both_timeouts(self):
        self._remaining(2,601,0)

    def test_second_acquisition_lost_one_timeout(self):
        self._remaining(3,10601,1)

    def test_second_spawn_lost_one_timeout(self):
        self._remaining(4,10601,1)

    def test_last_spawn_only_requires_unexpired_review(self):
        original = Sequential._entry_evidence
        def delayed(seq):
            original(seq)
            self.now = (600,10600,20600)[seq._next]
        with self._measure_fixture(), patch.object(Sequential, '_entry_evidence', delayed):
            result = self.attempt(self.planned,'a'*64,window_policy_sha=self.window(),overhead_ms=500)
        self.assertEqual(result['qualifiedControls'],0)
        self.assertFalse((self.t.directory / 'review-time-stop.json').exists())
        self.assertEqual(len(self.bridge.releases),3)

    def test_expiry_during_pre_spawn_evidence(self):
        self._expire_in_evidence(2, 200)

    def test_clock_reversal_during_pre_spawn_evidence(self):
        self._expire_in_evidence(2, 99)

    def test_expiry_after_admission_prevents_spawn(self):
        original = self.bridge.acquire
        def expire(binding):
            self.now = 200
            return original(binding)
        self.bridge.acquire = expire
        with self.assertRaises(ProtocolError):
            self.attempt(self.consume)
        self.assertTrue(self.bridge.admitted)
        self.assert_time_stop('REVIEW_TIME', 0)
        self.assertEqual(self.f.f.processes, [])
        self.assertEqual(self.bridge.releases, [])

    def test_diagnostic_collision_preserves_held_lease_and_original_record(self):
        original = self.bridge.acquire
        target = self.t.directory / 'review-time-stop.json'
        def expire(binding):
            lease = original(binding)
            with target.open('xb') as stream:
                stream.write(b'prior')
            self.now = 200
            return lease
        self.bridge.acquire = expire
        with self.assertRaisesRegex(ProtocolError, 'WORKER_UNCONFIRMED_NO_REPLAY'):
            self.attempt(self.consume)
        self.assertEqual(target.read_bytes(), b'prior')
        self.assertTrue(self.bridge.admitted)
        self.assertEqual(self.bridge.releases, [])
        self.assertEqual(self.f.f.processes, [])
        self.assertTrue((self.t.directory / 'unconfirmed.json').is_file())

    def test_changed_review_during_ack_holds_first_lease(self):
        self.bridge.frame = self.t.directory
        self.bridge.fault = 'review-consumed.json'
        collect = native_supervisor.collect_run
        def measure(*args, **kw):
            result = collect(*args, **kw)
            result['qualityCounts'] = dict(measured=1, excluded=0, incomplete=0)
            return result
        with patch.object(native_supervisor, 'collect_run', side_effect=measure):
            with self.assertRaisesRegex(ProtocolError, 'CAMPAIGN_TRIPLET_WORKER_UNCONFIRMED_NO_REPLAY'):
                self.attempt(self.consume)
        actual = (self.t.directory / 'review-consumed.json').read_bytes()
        if os.name == 'nt':
            self.assertEqual(self.bridge.denied, errno.EACCES)
            self.assertEqual(actual, self.bridge.before)
        else:
            self.assertEqual(actual, b'{}')
        self.assertTrue(self.bridge.admitted)
        self.assertEqual(self.bridge.releases, [])
        self.assertEqual(len(self.f.f.processes), 1)
        self.assertFalse((self.t.directory / 'review-time-stop.json').exists())

    def test_altered_consumption_after_release_stops_next_frame(self):
        original = self.bridge.release_after_ack
        def change(*args):
            result = original(*args)
            (self.t.directory / 'review-consumed.json').write_bytes(b'{}')
            return result
        self.bridge.release_after_ack = change
        collect = native_supervisor.collect_run
        def measure(*args, **kw):
            result = collect(*args, **kw)
            result['qualityCounts'] = dict(measured=1, excluded=0, incomplete=0)
            return result
        with patch.object(native_supervisor, 'collect_run', side_effect=measure):
            with self.assertRaises(ProtocolError):
                self.attempt(self.consume)
        self.assertEqual(len(self.bridge.releases), 1)
        self.assertEqual(len(self.f.f.processes), 1)
