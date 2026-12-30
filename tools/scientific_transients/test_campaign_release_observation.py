from hashlib import sha256
import unittest

from tools.pixinsight.local_pilot.broker import ProtocolError, encode
from tools.scientific_transients.campaign_release_observation import inspect_release


class Observation(unittest.TestCase):
    def setUp(self):
        rid = 'a089f405-e744-473d-87d1-f445258f3744'
        self.start = dict(protocol='DSG_PI_SERIAL_V1', operation='e'*32,
                          reservation=rid, milestone='BKL-051', coordinatorPid=234,
                          startedUTC='2026-01-02T03:04:05+00:00')
        self.end = dict(self.start, releasedUTC='2026-01-02T03:04:06+00:00', parentExitCode=0)
        acquired = encode(self.start)
        original = encode(dict(pid=17, creationFiletime=999, callerPid=36))
        request = dict(binding='a'*64, ack='b'*64, reservation=rid)
        pins = dict(request, operation=self.start['operation'],
                    acquired=sha256(acquired).hexdigest(), original=sha256(original).hexdigest())
        self.args = dict(pins=pins, acquired=acquired, original=original,
                         intent=encode(request), released=encode(self.end), active=None)

    def test_neither_state_authorizes_replay_or_advance(self):
        for state, data in [('RELEASE_RECORD_PRESENT', self.args),
                            ('ACTIVE_RECORD_PRESENT', dict(self.args, released=None,
                                                           active=self.args['acquired']))]:
            result = inspect_release(**data)
            self.assertEqual(result['status'], state)
            self.assertIs(result['advanceAllowed'], False)
            self.assertIs(result['replayAllowed'], False)
            self.assertEqual(result['scientificValidation'], 'NOT_VALIDATED')

    def test_incomplete_or_conflicting(self):
        for patch in [dict(active=self.args['acquired']), dict(released=None),
                      dict(released=None, active=b'{}'), dict(intent=b'{}'),
                      dict(acquired=b'{}'), dict(original=b'{}'),
                      dict(released=b'{"a":1,"a":2}'),
                      dict(pins=dict(self.args['pins'], ack='c'*64))]:
            with self.subTest(patch=patch), self.assertRaises(ProtocolError):
                inspect_release(**dict(self.args, **patch))

    def test_release_must_match(self):
        for change in [dict(parentExitCode=False), dict(parentExitCode=1),
                       dict(operation='d'*32), dict(coordinatorPid=234.0),
                       dict(milestone='BKL-046'), dict(reservation='other'),
                       dict(releasedUTC='2025-01-01T00:00:00+00:00'),
                       dict(releasedUTC='2026-01-02T03:04:06'), dict(extra=True)]:
            with self.subTest(change=change), self.assertRaises(ProtocolError):
                inspect_release(**dict(self.args, released=encode(dict(self.end, **change))))
