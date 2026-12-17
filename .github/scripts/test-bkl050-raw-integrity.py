"""Synthetic tests for the read-only RAW integrity audit."""

import hashlib
import json
from pathlib import Path
import runpy
import unittest

scan = runpy.run_path(str(Path(__file__).with_name("audit-bkl050-raw-integrity.py")))[
    "scan"
]


class RawAuditTest(unittest.TestCase):
    def audit(
        self, data=b"line\r\n", path="raw\\test.txt", duplicate=False, extra=None
    ):
        expected = b"line\r\n"
        entry = dict(
            path=path,
            size_bytes=len(expected),
            sha256=hashlib.sha256(expected).hexdigest(),
        )
        base = "data/sessions/2026/01/sample/"
        record = dict(session_id="sample", files=[entry] * (2 if duplicate else 1))
        tree = {
            base + "manifest.json": json.dumps(record).encode(),
            "docs/session-reports/2026/01/sample/report.pdf": b"test",
        }
        if data is not None:
            tree[base + "raw/test.txt"] = data
        if extra:
            tree[base + "raw/extra.txt"] = b"not listed"
        return scan(tree, lambda blob: blob)

    def test_exact(self):
        self.assertTrue(self.audit()["exact_match"])

    def test_reconstructable_still_fails(self):
        report = self.audit(b"line\n")
        self.assertFalse(report["exact_match"])
        self.assertEqual(
            report["counts"]["with_report"]["mismatch_crlf_reproducible"], 1
        )

    def test_corruption(self):
        self.assertEqual(
            self.audit(b"lime\r\n")["counts"]["with_report"]["mismatch_other"], 1
        )

    def test_missing_and_unlisted(self):
        report = self.audit(None, extra=True)
        self.assertFalse(report["exact_match"])
        self.assertEqual(report["unlisted_raw"], 1)
        self.assertEqual(report["counts"]["with_report"]["missing"], 1)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            self.audit(duplicate=True)

    def test_traversal(self):
        with self.assertRaises(ValueError):
            self.audit(path="raw/../test.txt")

    def test_empty(self):
        with self.assertRaises(ValueError):
            scan({}, lambda blob: blob)


if __name__ == "__main__":
    unittest.main()
