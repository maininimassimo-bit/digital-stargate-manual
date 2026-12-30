"""Fixture transports only. No queue writes or launch authority."""
import copy
import unittest

from tools.pixinsight.local_pilot.broker import ProtocolError
from tools.scientific_transients import campaign_handoff as handoff


class Fixture:
    def __init__(self, replies):
        self.replies = replies
        self.paths = []

    def request(self, path):
        self.paths.append(path)
        return self.replies[len(self.paths) - 1]


class HandoffTest(unittest.TestCase):
    def setUp(self):
        self.common = dict(planRef='a'*32, workerId='b'*32, rootId='c'*32,
                           intentSha256='1'*64, queueNamespaceSha256='2'*64,
                           contextSha256='3'*64, archiveSha256='4'*64)
        self.jobs = [
            dict(ordinal=i, requestId=str(i)*32, jobId='TRN_'+str(i)*32,
                 bindingRef=str(i+3)*32, bindingSha256=str(i+5)*64, inputSha256=str(i+1)*64)
            for i in range(3)
        ]
        self.bundle = handoff.make_handoff(self.common, self.jobs)
        self.replies = [
            dict(self.common, **row, protocol=handoff.TECHNICAL, projectionState='QUEUED',
                 revoked=False, reservationConsumed=False, launchAuthorized=False,
                 scientificValidation='NOT_VALIDATED')
            for row in self.bundle['jobs']
        ]

    def test_exact_read_only(self):
        transport = Fixture(self.replies)
        snapshot = copy.deepcopy(self.bundle)
        self.assertEqual(handoff.inspect_remote(self.bundle, transport),
                         dict(matchedJobs=3, launchAuthorized=False, scientificValidation='NOT_VALIDATED'))
        self.assertEqual(transport.paths, [
            '/v1/transient-analysis/worker/campaigns/' + 'a'*32 + '/dispatch-intents/'
            + '1'*64 + '/jobs/' + str(i) + '/technical-context' for i in range(3)])
        self.jobs[0].clear()
        self.assertEqual(self.bundle, snapshot)

    def test_no_read_for_bad_local_data(self):
        for key, value in [('planRef', '../'), ('handoffSha256', '0'*64),
                           ('launchAuthorized', True), ('leaseToken', 'invalid'),
                           ('jobs', self.bundle['jobs'][::-1]), ('jobs', self.bundle['jobs'][:2])]:
            transport = Fixture(self.replies)
            with self.subTest(key=key), self.assertRaises(ProtocolError):
                handoff.inspect_remote({**self.bundle, key: value}, transport)
            self.assertFalse(transport.paths)

    def test_duplicate_or_invalid_selection(self):
        for key in ['bindingRef', 'bindingSha256', 'inputSha256', 'requestId']:
            jobs = copy.deepcopy(self.jobs)
            jobs[1][key] = jobs[0][key]
            if key == 'requestId':
                jobs[1]['jobId'] = jobs[0]['jobId']
            with self.subTest(key=key), self.assertRaises(ProtocolError):
                handoff.make_handoff(self.common, jobs)
        self.jobs[0]['ordinal'] = False
        with self.assertRaises(ProtocolError):
            handoff.make_handoff(self.common, self.jobs)

    def test_stop_at_first_mismatch(self):
        changes = [('reservationConsumed', True), ('revoked', True), ('revoked', 0),
                   ('launchAuthorized', True), ('leaseToken', 'invalid'),
                   ('scientificValidation', 'PASSED'), ('requestSelectionSha256', '0'*64)]
        changes.extend(('projectionState', s) for s in handoff.STATES - {'QUEUED'})
        for index in range(3):
            for key, value in changes:
                replies = copy.deepcopy(self.replies)
                replies[index][key] = value
                transport = Fixture(replies)
                with self.subTest(index=index, key=key), self.assertRaises(ProtocolError):
                    handoff.inspect_remote(self.bundle, transport)
                self.assertEqual(len(transport.paths), index+1)

    def test_rehashed_wrong_context(self):
        for key in self.common:
            reply = dict(self.replies[0])
            reply[key] = 'f' * len(reply[key])
            reply['requestSelectionSha256'] = handoff.selection_sha(reply)
            handoff.validate_technical(reply)
            with self.subTest(key=key), self.assertRaises(ProtocolError):
                handoff.compare_technical(self.bundle, reply, 0)
