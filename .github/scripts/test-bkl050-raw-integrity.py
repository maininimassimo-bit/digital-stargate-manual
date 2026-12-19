"""Synthetic tests for the read-only RAW integrity audit."""

import hashlib
import json
from pathlib import Path
import runpy
import unittest
import tempfile

audit_api = runpy.run_path(str(Path(__file__).with_name("audit-bkl050-raw-integrity.py")))
scan = audit_api["scan"]
fingerprint = audit_api["fingerprint"]


verify_candidate = runpy.run_path(
    str(Path(__file__).with_name("audit-bkl050-july-candidates.py"))
)["verify_candidate"]


class CandidateTest(unittest.TestCase):
    def test_candidate_bytes_and_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            name = Path("sample.txt")
            data = b"line\r\n"
            entry = dict(size_bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
            self.assertFalse(verify_candidate(root, name, b"line\n", entry))
            for content, expected in [(data, True), (b"lime\r\n", False), (b"line\n", False)]:
                (root / name).write_bytes(content)
                self.assertEqual(verify_candidate(root, name, b"line\n", entry), expected)
                self.assertEqual((root / name).read_bytes(), content)
            (root / name).write_bytes(data)
            self.assertFalse(verify_candidate(root, name, b"lime\n", entry))

    def test_unsafe_path(self):
        with self.assertRaises(ValueError):
            verify_candidate(Path("."), Path("../sample.txt"), b"", {})

    def test_linked_path(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            try:
                (root / "link").symlink_to(root, target_is_directory=True)
            except OSError:
                self.skipTest("Directory symlinks unavailable")
            with self.assertRaises(ValueError):
                verify_candidate(root, Path("link/test.txt"), b"", {})


class RawAuditTest(unittest.TestCase):
    def audit(
        self, data=b"line\r\n", path="raw\\test.txt", duplicate=False, extra=None, baseline=None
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
        return scan(tree, lambda blob: blob, baseline)

    def test_historical_gap_never_certifies_exactness(self):
        entry = dict(size_bytes=6, sha256=hashlib.sha256(b"line\r\n").hexdigest())
        key = "data/sessions/2026/01/sample/raw/test.txt"
        token = fingerprint(key, b"line\n", entry)
        report = self.audit(b"line\n", baseline=[token])
        self.assertTrue(report["regression"]["passed"])
        self.assertFalse(report["exact_match"])
        for other in (fingerprint(key + "2", b"line\n", entry),
                      fingerprint(key, b"lime\n", entry),
                      fingerprint(key, b"line\n", dict(entry, size_bytes=7)),
                      fingerprint(key, b"line\n", dict(entry, sha256="0" * 64))):
            self.assertFalse(self.audit(b"line\n", baseline=[other])["regression"]["passed"])

    def test_new_records(self):
        self.assertTrue(self.audit(baseline=[])["regression"]["passed"])
        for data in (b"line\n", b"lime\r\n"):
            self.assertFalse(self.audit(data, baseline=[])["regression"]["passed"])
        with self.assertRaisesRegex(ValueError, "Empty RAW inventory"):
            self.audit(None, baseline=[])
        missing = self.audit(None, extra=True, baseline=[])["regression"]
        self.assertEqual(missing["missing_files"], 1)
        self.assertFalse(missing["passed"])
        self.assertFalse(self.audit(extra=True, baseline=[])["regression"]["passed"])

    def test_deleted_history(self):
        self.assertFalse(self.audit(baseline=["missing"])["regression"]["passed"])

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
