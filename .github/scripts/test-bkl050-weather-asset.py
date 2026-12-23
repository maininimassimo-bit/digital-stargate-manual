"""Exercise the Android weather audit with local package fixtures."""
import json
from pathlib import Path
import runpy
import tempfile
import unittest
import warnings
import zipfile

audit = runpy.run_path(str(Path(__file__).with_name("audit-bkl050-weather-asset.py")))
load_asset = audit["load_asset"]
name = "assets/cloudwatcher_nights.json"
row = {"20260814": {"max": 36.8, "partial": True}}
payload = json.dumps(row).encode()


class WeatherAssetTest(unittest.TestCase):
    def package(self, entries, suffix=".apk"):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / ("fixture" + suffix)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
            for entry, content in entries:
                archive.writestr(entry, content)
        return path

    def test_base_asset_only(self):
        for suffix, prefix in [(".apk", ""), (".aab", "base/")]:
            path = self.package([("other/" + name, b"{}"), (prefix + name, payload)], suffix)
            self.assertEqual(load_asset(path), row)

    def test_absent_or_wrong_module(self):
        for suffix, entry in [(".apk", "base/" + name), (".aab", name), (".aab", "feature/" + name)]:
            with self.assertRaises(ValueError):
                load_asset(self.package([(entry, payload)], suffix))

    def test_duplicate_resource(self):
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Duplicate name:")
            path = self.package([(name, payload), (name, payload)])
        with self.assertRaises(ValueError):
            load_asset(path)

    def test_invalid_content(self):
        for content in [b" " * 1_000_001, b'{"a":1,"a":2}', b'{"a":"\\xff"}', b'{']:
            with self.subTest(length=len(content)), self.assertRaises(ValueError):
                load_asset(self.package([(name, content)]))

    def test_mismatch_and_types(self):
        bad = {"20260814": {"max": 999, "partial": 1}}
        actual = load_asset(self.package([(name, json.dumps(bad))]))
        report = audit["compare"](actual, {"schema_version": 1, "nights": row}, set(row))
        self.assertEqual(report["differences"], {"20260814": ["max", "partial"]})


if __name__ == "__main__":
    unittest.main()
