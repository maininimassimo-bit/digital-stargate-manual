"""Isolated simulation. No R4 registry, admission or executable."""
import unittest
import errno, os
from unittest.mock import patch
from uuid import uuid4

from tools.pixinsight.local_pilot.broker import ProtocolError
from tools.scientific_transients import test_campaign_worker_entry as fixtures
from tools.scientific_transients import native_supervisor
from tools.scientific_transients.campaign_custodian import Sequential, fingerprint


class Replica:
    def __init__(self, fixture, fault):
        self.fixture = fixture
        self.fault = fault
        self.releases = []
        self.admitted = False

    def acquire(self, binding):
        assert not self.admitted and binding['ordinal'] == len(self.releases)
        self.binding = fingerprint(binding)
        self.operation = 'incorrect' if self.fault == 'operation' else binding['operation']
        self.reservation = str(uuid4())
        self.admitted = True
        return self

    def spawn_once(self, key, rid, directory):
        assert key == self.binding and rid == self.reservation
        self.process = self.fixture.spawn(directory)
        return self.process

    def verify_exit_before_report(self, key, rid, process, pid):
        return self.fault != 'exit' and self.process is process and process.closed and process.pid == pid

    def verify_original_exit(self, key, rid, process, stop):
        return self.fault != 'original' and process is self.process and process.closed

    def verify_ack(self, key, rid, intent, ack, closure):
        if self.fault and self.fault.endswith('.json'):
            path = self.frame / self.fault
            assert path.is_file()
            self.before = path.read_bytes()
            try:
                path.write_bytes(b'{}')
            except OSError as exc:
                self.denied = exc.errno
                raise
        return self.fault != 'ack'

    def release_after_ack(self, key, rid, ack):
        assert self.admitted and key == self.binding and rid == self.reservation
        self.admitted = False
        self.releases.append(rid)
        return dict(binding=key, reservation=rid, ack=ack, status='RELEASED')


class CustodyTests(unittest.TestCase):
    def exercise(self, fault=None):
        f = fixtures.WorkerEntryTests()
        self.addCleanup(f.doCleanups)
        f.setUp()
        h = f.owner_handoff(f.registered())
        seq = Sequential.reopen_registered(*f.inputs())
        bridge = Replica(f.f, fault)
        bridge.frame = seq.directory / 'frames' / '0'
        collect = native_supervisor.collect_run
        def measured(*args, **kw):
            value = collect(*args, **kw)
            value['qualityCounts'] = dict(measured=1, excluded=0, incomplete=0)
            return value
        def run():
            return seq.run_worker(h, f.f.worker, native_launch_authorized=True,
                custodian=bridge, clock=lambda:f.f.elapsed, sleep=f.f.sleep)
        with patch.object(native_supervisor, 'collect_run', side_effect=measured):
            if fault:
                with self.assertRaises(ProtocolError):
                    run()
                if fault.endswith('.json'):
                    if os.name == 'nt':
                        self.assertEqual(bridge.denied, errno.EACCES)
                        self.assertEqual((bridge.frame / fault).read_bytes(), bridge.before)
                    else:
                        self.assertEqual((bridge.frame / fault).read_bytes(), b'{}')
                self.assertEqual(bridge.releases, [])
                self.assertTrue(bridge.admitted)
                self.assertEqual(len(f.f.processes), 0 if fault == 'operation' else 1)
                self.assertFalse((seq.directory / 'completed.json').exists())
            else:
                self.assertEqual(run()['qualifiedControls'], 0)
                self.assertEqual(len(set(bridge.releases)), 3)
                self.assertTrue(all(p.closed for p in f.f.processes))
            with self.assertRaises(ProtocolError):
                run()

    def test_three_distinct_releases(self):
        self.exercise()

    def test_change_during_ack_prevents_release(self):
        for fault in ('custody-intent.json', 'custody-acquired.json',
                      'closure-intent.json', 'closure-ack.json',
                      '../0-stop-evidence.json', 'custody-release-intent.json'):
            with self.subTest(fault=fault):
                self.exercise(fault)

    def test_uncertain_custody_stops_sequence(self):
        for fault in ('operation', 'exit', 'original', 'ack'):
            with self.subTest(fault=fault):
                self.exercise(fault)
