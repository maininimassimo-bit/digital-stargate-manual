"""Compare the bundled AllSky nightly fallback with a generated catalog. Read-only."""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def same(a, b):
    if isinstance(b, dict):
        return isinstance(a, dict) and a.keys() == b.keys() and all(same(a[k], b[k]) for k in b)
    if type(b) in (float, int):
        return type(a) in (float, int) and a == b
    return type(a) is type(b) and a == b


def asset_bytes(path):
    """Read the actual base-module resource without unpacking the application."""
    suffix = path.suffix.lower()
    if suffix not in (".apk", ".aab"):
        return path.read_bytes()
    name = ("base/" if suffix == ".aab" else "") + "assets/cloudwatcher_nights.json"
    with zipfile.ZipFile(path) as archive:
        entries = [item for item in archive.infolist() if item.filename == name]
        if len(entries) != 1 or entries[0].file_size > 1_000_000:
            raise ValueError("Missing, ambiguous or oversized packaged weather asset")
        return archive.read(entries[0])


def decode_asset(path, data):
    if path.suffix.lower() in (".apk", ".aab"):
        data = data.decode("utf-8")
    return json.loads(data, object_pairs_hook=unique)


def load_asset(path):
    return decode_asset(path, asset_bytes(path))


def compare(asset, catalog, expected):
    if (not isinstance(catalog, dict) or type(catalog.get("schema_version")) is not int
            or catalog["schema_version"] != 1):
        raise ValueError("Expected generated schema 1 catalog")
    nights = catalog.get("nights")
    if not expected or not isinstance(nights, dict) or not isinstance(asset, dict):
        raise ValueError("Missing source nights or invalid catalog")
    if any(not isinstance(row, dict) for rows in (asset, nights) for row in rows.values()):
        raise ValueError("Invalid night record")
    return {
        "expected": len(expected),
        "bundled": len(asset),
        "missing": sorted(expected - asset.keys()),
        "unexpected": sorted(asset.keys() - expected),
        "unpublished": sorted(asset.keys() - nights.keys()),
        "differences": {
            key: sorted(name for name in row.keys() | nights[key].keys()
                        if name not in row or name not in nights[key] or not same(row[name], nights[key][name]))
            for key, row in sorted(asset.items()) if key in nights and not same(row, nights[key])
        },
    }


def failed(report):
    return any(report[k] for k in ("missing", "unexpected", "unpublished", "differences"))


def check_pair(first, second, catalog, dates):
    paths = {p.suffix.lower(): p for p in (first, second)}
    if set(paths) != {".apk", ".aab"}:
        raise ValueError("Expected one APK and one AAB")
    resources = {ext: asset_bytes(path) for ext, path in paths.items()}
    result = {"identicalWeatherBytes": resources[".apk"] == resources[".aab"]}
    for ext, data in resources.items():
        report = compare(decode_asset(paths[ext], data), catalog, dates)
        report["weatherSHA256"] = hashlib.sha256(data).hexdigest()
        result[ext[1:]] = report
    result["passed"] = result["identicalWeatherBytes"] and not any(
        failed(result[key]) for key in ("apk", "aab"))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset", type=Path, help="Weather JSON, APK or Android App Bundle")
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--companion", type=Path, help="Require a matching APK/AAB weather pair")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    dates = {p.stem.split("_")[1].replace("-", "") for p in
             (root / "data/sessions").glob("**/raw/weather/CloudWatcher_*.csv")}
    catalog = json.loads(args.catalog.read_bytes(), object_pairs_hook=unique)
    if args.companion:
        report = check_pair(args.asset, args.companion, catalog, dates)
        passed = report["passed"]
    else:
        report = compare(load_asset(args.asset), catalog, dates)
        passed = not failed(report)
    print(json.dumps(report, indent=2))
    if not passed:
        raise SystemExit(1)
