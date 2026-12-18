"""Check the read-only projection used by the home snapshot."""
import json
import runpy
from pathlib import Path
from types import SimpleNamespace

import unittest
from tempfile import TemporaryDirectory

HOOK = Path(__file__).resolve().parents[2] / "hooks" / "home_session_summary.py"
build = runpy.run_path(str(HOOK))["on_post_build"]


def project(tmp_path, rows):
    data = tmp_path / "data"
    data.mkdir()
    catalog = data / "scientific-session-catalog.json"
    source = json.dumps({"sessions": rows}).encode()
    catalog.write_bytes(source)
    build(config=SimpleNamespace(site_dir=tmp_path))
    assert catalog.read_bytes() == source
    return json.loads((data / "home-session-summary.json").read_bytes())


class SummaryTest(unittest.TestCase):
    def test_preserve_missing_zero_null_and_order(self):
        rows = [
            {"sessionId": "b", "lightCompleted": 0, "target": "α", "integrationHours": None},
            {"sessionId": "a", "lightStarted": 1, "severity": "UNKNOWN", "rmsTotalArcsec": 0},
        ]
        with TemporaryDirectory() as tmp:
            result = project(Path(tmp), [dict(s, extra="ignored") for s in rows])
            self.assertEqual(result, {"sessions": rows})

    def test_invalid_catalog_rejected(self):
        for rows in [
            [{}], [{"sessionId": None}], [{"sessionId": " "}],
            [{"sessionId": "a"}, {"sessionId": "a"}], [None], {},
        ]:
            with self.subTest(rows=rows), TemporaryDirectory() as tmp:
                with self.assertRaises((KeyError, ValueError)):
                    project(Path(tmp), rows)


if __name__ == "__main__":
    unittest.main()
