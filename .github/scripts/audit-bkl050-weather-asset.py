"""Compare the bundled AllSky nightly fallback with a generated catalog. Read-only."""
import argparse
import json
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset", type=Path)
    parser.add_argument("catalog", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    dates = {p.stem.split("_")[1].replace("-", "") for p in
             (root / "data/sessions").glob("**/raw/weather/CloudWatcher_*.csv")}
    report = compare(*(json.loads(p.read_bytes(), object_pairs_hook=unique)
                       for p in (args.asset, args.catalog)), dates)
    print(json.dumps(report, indent=2))
    if any(report[k] for k in ("missing", "unexpected", "unpublished", "differences")):
        raise SystemExit(1)
