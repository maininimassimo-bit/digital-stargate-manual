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
    session = "2026-01-01_2026-01-02"

    def audit(
        self, data=b"line\r\n", path="raw\\test.txt", duplicate=False, extra=None, baseline=None,
        session=None, month="2026/01", changes=None, additional=None
    ):
        expected = b"line\r\n"
        entry = dict(
            path=path,
            size_bytes=len(expected),
            sha256=hashlib.sha256(expected).hexdigest(),
        )
        session = session or self.session
        base = f"data/sessions/{month}/{session}/"
        record = dict(schema_version="1.0", report_status="COMPLETE", session_id=session,
                      start_local=session[:10] + "T19:00:00.0000000",
                      end_local=session[11:] + "T06:00:00.0000000",
                      files=[entry] * (2 if duplicate else 1))
        record.update(changes or {})
        tree = {
            base + "manifest.json": json.dumps(record).encode(),
            f"docs/session-reports/{month}/{session}/report.pdf": b"test",
        }
        if data is not None:
            tree[base + "raw/test.txt"] = data
        if extra:
            tree[base + "raw/extra.txt"] = b"not listed"
        tree.update(additional or {})
        return scan(tree, lambda blob: blob, baseline)

    def test_manifest_boundary(self):
        raw = dict(path="raw/test.txt", size_bytes=6, sha256=hashlib.sha256(b"line\r\n").hexdigest())
        legacy = dict(path=r"normalized\session-metrics.json", size_bytes=1243,
                      sha256="4b0b8fb10c6994ef2773a391a1b376d75cb42ee19960fc7f44697d38a4aa3646",
                      modified_local="2026-09-01T15:54:33.1976609+02:00")
        august = dict(session="2026-08-31_2026-09-01", month="2026/08")
        for options, entries, passed in [
            ({}, [], True), (august, [legacy], False), (august, [], False),
            ({}, [legacy], False), (august, [legacy, legacy], False),
            (august, [dict(legacy, size_bytes=1244)], False),
            ({}, [dict(legacy, path="report/test.pdf")], False),
            (august, [legacy, dict(legacy, path="report/test.pdf")], False),
        ]:
            with self.subTest(options=options, entries=entries):
                result = self.audit(changes={"files": [raw, *entries]}, baseline=[], **options)
                self.assertTrue(result["exact_match"])  # RAW bytes only
                self.assertEqual(result["outside_raw_declarations"], len(entries))
                self.assertEqual(result["manifest_scope_drift_sessions"], int(not passed))
                self.assertEqual(result["regression"]["manifest_scope_drift_sessions"], int(not passed))
                self.assertEqual(result["regression"]["passed"], passed)

        item = dict(revision="c73ea2f795472b34bb538840b96aa4f2d2e0585a", declaration=legacy)
        mutations = [dict(item, declaration=dict(legacy, **{key: "changed"})) for key in legacy]
        for history in [[item], [], None, [item, item], [dict(item, extra=True)],
                        [dict(item, revision="wrong")], *[[m] for m in mutations]]:
            for options in [august, {}]:
                changes = dict(historical_derivatives=history)
                result = self.audit(changes=changes, baseline=[], **options)
                self.assertEqual(result["regression"]["passed"], bool(options) and history == [item])
        with self.assertRaises(ValueError):
            json.loads('{"files":[],"files":[]}', object_pairs_hook=audit_api["unique_object"])

    def test_ambiguous_raw_paths(self):
        for path in ["raw//test.txt", "raw/./test.txt", "./raw/test.txt", "raw/test?.txt"]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.audit(path=path, baseline=[])

    def test_calendar_and_partition(self):
        for session, month in [("2026-02-29_2026-03-01", "2026/02"),
                               ("2026-01-03_2026-01-02", "2026/01"),
                               ("2026-01-31_2026-02-01", "2026/02"),
                               ("2026-01-31_2026-02-01", "2025/01"),
                               ("20260101_20260102", "2026/01")]:
            with self.subTest(session=session, month=month), self.assertRaises(ValueError):
                self.audit(session=session, month=month, baseline=[])
        for session, month in [("2024-02-29_2024-03-01", "2024/02"),
                               ("2026-12-31_2027-01-01", "2026/12")]:
            self.assertTrue(self.audit(session=session, month=month)["exact_match"])

    def test_local_time_order(self):
        same_day = "2026-10-25_2026-10-25"
        options = dict(session=same_day, month="2026/10")
        with self.assertRaisesRegex(ValueError, "ends before"):
            self.audit(**options)
        with self.assertRaisesRegex(ValueError, "time zone"):
            self.audit(**options, changes={"start_local": "2026-10-25T02:45:00+02:00"})
        # The second 02:15 occurs after the first 02:45 when daylight saving ends.
        times = {"start_local": "2026-10-25T02:45:00+02:00",
                 "end_local": "2026-10-25T02:15:00+01:00"}
        self.assertTrue(self.audit(**options, changes=times)["exact_match"])

    def test_manifest_identity(self):
        for changes in [{"session_id": "other"}, {"schema_version": 1}, {"report_status": "PARTIAL"},
                        {"start_local": None}, {"end_local": "2026-01-03T06:00:00"},
                        {"start_local": "2026-01-01T25:00:00"}]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.audit(changes=changes)

    def test_misplaced_inventory(self):
        for path in ["data/sessions/2026/01/raw/extra.txt",
                     "data/sessions/2026/01/extra/nested/manifest.json",
                     "data/sessions/2026/01/extra/nested/raw/test.txt"]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.audit(additional={path: b"ignored before"}, baseline=[])


    def test_historical_gap_never_certifies_exactness(self):
        entry = dict(size_bytes=6, sha256=hashlib.sha256(b"line\r\n").hexdigest())
        key = f"data/sessions/2026/01/{self.session}/raw/test.txt"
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
