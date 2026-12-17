"""Offline regression for the independent SCM receipt reader."""
import importlib.util
import json
from pathlib import Path
import sys
import unittest


spec = importlib.util.spec_from_file_location("reader", Path(__file__).with_name("rileggi.py"))
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)
TAG = "0123456789ab"


def fixture():
    name, root = reader.expected(TAG)
    return {
        "service": name, "root": str(root), "qualified": True, "deleted": True,
        "stage": "verified", "recovery": None, "processExit": 0,
        "canonicalStillDisabled": True, "pixInsightClosed": True,
        "serviceResult": {
            "schema": "BKL046_SCM_PIPE_LOOP_RESULT_V1", "service": name, "session": 0,
            "clientSession": 1, "serviceSidVerified": True, "restricted": True,
            "bothPeerHandlesVerified": True, "bothPipeDirectionsVerified": True,
            "dpapiRoundTrip": True, "actualIssuerPermits": False, "pixInsightStarted": False,
        },
        "complete.json": {"issuerAcknowledged": True, "observerAcknowledged": True},
    }


def check(record, *, error=1060, remains=False, disabled=True, closed=True):
    return reader.check(record, TAG, lambda _: dict(openError=error), lambda _: remains,
                        lambda: disabled, lambda: closed)


class ReceiptTests(unittest.TestCase):
    def test_controller_format_and_cleanup(self):
        result = check(fixture())
        self.assertTrue(result["restrictedSession0Recorded"])
        self.assertFalse(result["nativeAdmissionRequested"])

    def test_missing_and_malformed_receipt(self):
        for record in ([], 1, None):
            with self.subTest(record=record), self.assertRaisesRegex(ValueError, "RECEIPT_FORMAT"):
                check(record)
        for key in ("recovery", "deleted", "serviceResult", "complete.json"):
            record = fixture()
            del record[key]
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "RECEIPT_FIELDS"):
                check(record)

    def test_ambiguous_or_failed_controller(self):
        for key, value in (("processExit", False), ("processExit", 1), ("scmExit", False),
                           ("scmExit", 1), ("scmExit", 0.0), ("controllerError", ""),
                           ("controllerError", "failure"), ("qualified", 1), ("recovery", "incomplete")):
            with self.subTest(key=key, value=value), self.assertRaisesRegex(ValueError, "INCOMPLETE_RECEIPT"):
                check({**fixture(), key: value})

    def test_service_session_token_and_ack(self):
        for key, value in (("session", 1), ("session", False), ("clientSession", 0),
                           ("restricted", False), ("dpapiRoundTrip", False),
                           ("bothPeerHandlesVerified", False), ("actualIssuerPermits", True),
                           ("pixInsightStarted", True)):
            record = fixture()
            record["serviceResult"][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "RECEIPT_(SESSION0|CLIENT_SESSION)"):
                check(record)
        record = fixture()
        record["complete.json"]["issuerAcknowledged"] = 1
        with self.assertRaisesRegex(ValueError, "RECEIPT_ACK"):
            check(record)

    def test_independent_current_state(self):
        for options, message in ((dict(error=1072), "LAB_MARKED_FOR_DELETE"),
                                 (dict(error=5), "LAB_ABSENCE_UNCONFIRMED"),
                                 (dict(error=0), "LAB_ABSENCE_UNCONFIRMED"),
                                 (dict(remains=True), "LAB_DIRECTORY_REMAINS"),
                                 (dict(disabled=False), "CANONICAL_STATE_CHANGED"),
                                 (dict(closed=False), "CANONICAL_STATE_CHANGED")):
            with self.subTest(options=options), self.assertRaisesRegex(ValueError, message):
                check(fixture(), **options)

    def test_duplicate_keys(self):
        raw = '{"serviceResult":{"session":1,"session":0}}'
        with self.assertRaisesRegex(ValueError, "DUPLICATE_RECEIPT_KEY"):
            json.loads(raw, object_pairs_hook=reader.unique_pairs)


if __name__ == "__main__":
    unittest.main(argv=sys.argv)
