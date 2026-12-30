"""Synthetic review before any native work."""
import unittest
from tools.pixinsight.local_pilot.broker import ProtocolError
from tools.scientific_transients import test_campaign_worker_entry as fixtures
from tools.scientific_transients.campaign_review import review_subject
from tools.scientific_transients.confirmatory_campaign import fingerprint
from tools.scientific_transients.campaign_handoff import COMMON, JOB, make_handoff


class ReviewTests(unittest.TestCase):
    def setUp(self):
        f = fixtures.WorkerEntryTests()
        self.addCleanup(f.doCleanups)
        f.setUp()
        self.t = f.registered()
        self.h = f.owner_handoff(self.t)
        self.event = f.f.bridge.prepare_dispatch(self.h['planRef'], self.t.owner_proposal()['request'])
        self.reserved = frozenset({'f'*32})
        self.f = f.f

    def build(self):
        return review_subject(self.t, self.h, self.event, current_sha='a'*64,
                              reserved_operations=self.reserved)

    def rebuild(self, **changes):
        common = {k:self.h[k] for k in COMMON}
        common.update(changes)
        self.h = make_handoff(common, [{k:j[k] for k in JOB} for j in self.h['jobs']])

    def test_repeatable_no_grant(self):
        before = list(self.f.calls)
        result = self.build()
        self.assertEqual(self.build(), result)
        self.assertEqual(self.f.calls, before)
        self.assertEqual(self.f.processes, [])
        self.assertFalse(result['launchAuthorized'])
        self.assertEqual(result['scientificValidation'], 'NOT_VALIDATED')
        self.assertEqual(len(result['frames']), 3)
        self.assertNotIn('leaseToken', str(result))
        self.assertNotIn(str(self.f.root), str(result))
        self.assertEqual(result.pop('subjectSha256'), fingerprint(result))

    def test_reserved_operation(self):
        for plan in self.t.plans:
            self.reserved = frozenset({plan.value['operationRef']})
            with self.assertRaisesRegex(ProtocolError, 'SCOPE_RESERVED_OPERATION'):
                self.build()

    def test_different_owner_decision_even_with_recomputed_hashes(self):
        self.event['request']['decisionId'] = 'a'*32
        self.event.pop('sha256')
        self.event['sha256'] = fingerprint(self.event)
        self.rebuild(intentSha256=self.event['sha256'])
        with self.assertRaisesRegex(ProtocolError, 'SCOPE_OWNER_INTENT'):
            self.build()

    def test_changed_input_even_with_recomputed_handoff(self):
        self.h['jobs'][1]['inputSha256'] = 'e'*64
        self.rebuild()
        with self.assertRaisesRegex(ProtocolError, 'SCOPE_JOB'):
            self.build()

    def test_wrong_namespace(self):
        self.rebuild(queueNamespaceSha256='b'*64)
        with self.assertRaisesRegex(ProtocolError, 'SCOPE_OWNER_INTENT'):
            self.build()
