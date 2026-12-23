"""Verify captured API 35 weather reads against an independently downloaded catalog."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy

asset = runpy.run_path(str(Path(__file__).with_name("audit-bkl050-weather-asset.py")))


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=asset["unique"])


def verify(folder):
    reference = folder / "reference.json"
    document = read(reference)
    if type(document.get("schema_version")) is not int or document["schema_version"] != 1:
        raise ValueError("Unexpected catalog schema")
    nights = document["nights"]
    bundled = read(folder / "bundle.json")
    if not isinstance(nights, dict) or not isinstance(bundled, dict) or not bundled.keys() < nights.keys():
        raise ValueError("Need distinct bundled and published catalogs")
    if not asset["same"](bundled, {key: nights[key] for key in bundled}):
        raise ValueError("Bundle differs from corresponding published nights")
    pids = set()
    for name, network, before, after in [
        ("cold", False, False, False), ("https", True, False, True), ("offline", False, True, True)
    ]:
        report = read(folder / f"{name}-report.json")
        pid = report.pop("pid")
        if type(pid) is not int or pid <= 0 or pid in pids:
            raise ValueError("Missing or repeated process identity")
        pids.add(pid)
        expected = nights if after else bundled
        fields = dict(api=35, network=network, before=before, after=after, count=len(expected))
        if set(report) != set(fields) or any(type(report[k]) is not type(v) or report[k] != v
                                             for k, v in fields.items()):
            raise ValueError(f"{name}: inconsistent probe state")
        if not asset["same"](read(folder / f"{name}-returned.json"), expected):
            raise ValueError(f"{name}: reader differs from reference")
        cache = folder / f"{name}-cache.json"
        if cache.exists() != after or (after and not asset["same"](read(cache), expected)):
            raise ValueError(f"{name}: inconsistent cache")
    return dict(reference_sha256=hashlib.sha256(reference.read_bytes()).hexdigest(),
                bundled=len(bundled), https=len(nights), offline=len(nights))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(verify(parser.parse_args().folder)))
