"""Read-only comparison of tracked session RAW blobs against committed manifests."""

import argparse
import collections
import hashlib
import json
import re
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path, PurePosixPath


def classify(data, size, digest):
    if data is None:
        return "missing"
    if (
        type(size) is not int
        or size < 0
        or not re.fullmatch("[0-9a-fA-F]{64}", str(digest))
    ):
        raise ValueError("Invalid RAW metadata")

    def matches(value):
        return (
            len(value) == size and hashlib.sha256(value).hexdigest() == digest.lower()
        )

    if matches(data):
        return "exact"
    if matches(data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")):
        return "mismatch_crlf_reproducible"
    return "mismatch_other"


def read_blob(proc, oid):
    proc.stdin.write(oid.encode("ascii") + b"\n")
    proc.stdin.flush()
    returned, kind, length = proc.stdout.readline().split()
    if kind != b"blob" or returned.decode() != oid:
        raise ValueError("Unexpected Git object")
    data = proc.stdout.read(int(length))
    if len(data) != int(length) or proc.stdout.read(1) != b"\n":
        raise ValueError("Incomplete Git response")
    return data


def fingerprint(key, data, entry):
    # Bind each historical path to both the stored bytes and the declared metadata.
    record = [key, hashlib.sha256(data).hexdigest(), entry["size_bytes"], entry["sha256"]]
    return hashlib.sha256(json.dumps(record, separators=(",", ":")).encode()).hexdigest()


def compare_history(inventory, baseline):
    previous = set(baseline)
    missing = previous - inventory.keys()
    unexpected = [state for token, state in inventory.items()
                  if state != "exact" and
                  (token not in previous or state != "mismatch_crlf_reproducible")]
    return dict(historical_missing_or_changed=len(missing),
                unexpected_discrepancies=len(unexpected))


def validate_session(folder, record):
    if (record.get("schema_version") != "1.0" or record.get("report_status") != "COMPLETE"
            or record.get("session_id") != folder.name):
        raise ValueError("Inconsistent session identity or manifest status")
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}_[0-9]{4}-[0-9]{2}-[0-9]{2}", folder.name):
        raise ValueError("Invalid session date format")
    start, end = [date.fromisoformat(day) for day in folder.name.split("_")]
    if start > end or folder.parts[2:4] != tuple(start.isoformat().split("-")[:2]):
        raise ValueError("Invalid session chronology or year/month partition")
    timestamps = []
    for field, expected in (("start_local", start), ("end_local", end)):
        value = record.get(field)
        if not isinstance(value, str) or not value.startswith(expected.isoformat() + "T"):
            raise ValueError("Inconsistent session timestamp: " + field)
        timestamps.append(datetime.fromisoformat(value))
    first, last = timestamps
    if (first.tzinfo is None) != (last.tzinfo is None):
        raise ValueError("Inconsistent session time zone offsets")
    if last < first:
        raise ValueError("Session ends before it starts")


# Only this exact historical declaration is known. It remains INVALID on the portal.
def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate manifest key")
    return result


def valid_history(session, record):
    if session != LEGACY_SESSION:
        return "historical_derivatives" not in record
    items = record.get("historical_derivatives")
    if not isinstance(items, list) or len(items) != 1:
        return False
    item = items[0]
    return (isinstance(item, dict) and set(item) == {"revision", "declaration"}
            and item["revision"] == "c73ea2f795472b34bb538840b96aa4f2d2e0585a"
            and hashlib.sha256(json.dumps(item["declaration"], sort_keys=True).encode()).hexdigest()
            == LEGACY_DECLARATION)


LEGACY_SESSION = "2026-08-31_2026-09-01"
LEGACY_DECLARATION = "5694cf356aa40fe56b24480b986c9e096e695eacb8aaa1326a6bde9fd8279ef3"


def scan(tree, read, baseline=None):
    groups = {
        "with_report": collections.Counter(),
        "without_report": collections.Counter(),
    }
    sessions = collections.Counter()
    affected = collections.Counter()
    seen = set()
    inventory = {}
    raw = set()
    manifests = []
    outside_raw = 0
    scope_drift = 0
    for path in tree:
        if not path.startswith("data/sessions/"):
            continue
        parts = PurePosixPath(path).parts
        if "raw" in parts[2:-1]:
            if len(parts) < 7 or parts.index("raw") != 5:
                raise ValueError("Unexpected RAW location")
            raw.add(path)
        elif parts[-1] == "manifest.json":
            if len(parts) != 6:
                raise ValueError("Unexpected manifest location")
            manifests.append(path)
    reports = {
        str(PurePosixPath(p).parent)
        for p in tree
        if re.fullmatch(r"docs/session-reports/[^/]+/[^/]+/[^/]+/[^/]+\.pdf", p)
    }
    for path in sorted(manifests):
        folder = PurePosixPath(path).parent
        record = json.loads(read(tree[path]).decode("utf-8-sig"), object_pairs_hook=unique_object)
        validate_session(folder, record)
        report = "docs/session-reports/" + str(folder.relative_to("data/sessions"))
        group = "with_report" if report in reports else "without_report"
        reports.discard(report)
        sessions[group] += 1
        counts = collections.Counter()
        declarations = []
        for entry in record["files"]:
            name = entry["path"].replace("\\", "/")
            if name.startswith("/") or ".." in name.split("/") or ":" in name:
                raise ValueError("Unexpected manifest path")
            rel = PurePosixPath(name)
            if not rel.parts or rel.parts[0] != "raw":
                declarations.append(hashlib.sha256(json.dumps(entry, sort_keys=True).encode()).hexdigest())
                continue
            if (not re.fullmatch(r"raw/[A-Za-z0-9_./ -]+", name)
                    or any(part in ("", ".", "..") for part in name.split("/"))):
                raise ValueError("Invalid RAW path for transfer")
            key = str(folder / rel)
            if key in seen:
                raise ValueError("Duplicate RAW reference")
            seen.add(key)
            data = read(tree[key]) if key in tree else None
            state = classify(data, entry["size_bytes"], entry["sha256"])
            counts[state] += 1
            if data is not None and baseline is not None:
                inventory[fingerprint(key, data, entry)] = state
        outside_raw += len(declarations)
        scope_drift += int(bool(declarations) or not valid_history(folder.name, record))
        if not counts:
            raise ValueError("No RAW entries for session")
        groups[group].update(counts)
        if sum(counts.values()) != counts["exact"]:
            affected[group] += 1
    if not raw or not sessions:
        raise ValueError("Empty RAW inventory")
    result = dict(
        sessions=sessions,
        affected_sessions=affected,
        counts=groups,
        tracked_raw=len(raw),
        outside_raw_declarations=outside_raw,
        manifest_scope_drift_sessions=scope_drift,
        unlisted_raw=len(raw - seen),
        unmatched_report_folders=len(reports),
        exact_match=not affected and not (raw - seen) and not reports,
    )
    if baseline is not None:
        changes = compare_history(inventory, baseline)
        changes["manifest_scope_drift_sessions"] = scope_drift
        changes["missing_files"] = sum(group["missing"] for group in groups.values())
        changes["passed"] = not (any(changes.values()) or result["unlisted_raw"]
                                 or result["unmatched_report_folders"])
        result["regression"] = changes
    return result


def load_baseline():
    path = Path(__file__).with_name("bkl050-raw-baseline.json")
    document = json.loads(path.read_text(encoding="utf8"))
    baseline = document["fingerprints"]
    if (document["revision"] != "6457f60b58980b581cff42b71cdd719579093ba1" or
            hashlib.sha256("".join(baseline).encode()).hexdigest() !=
            "d661bee67f2aea237c58a09df67e28af9063dca4b3519662ca160dc0ea074297"):
        raise ValueError("Unexpected RAW baseline revision or inventory")
    if len(set(baseline)) != 207 or len(baseline) != 207 or not all(
        re.fullmatch("[0-9a-f]{64}", item) for item in baseline
    ):
        raise ValueError("Invalid RAW baseline")
    return baseline


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--regression", action="store_true",
                        help="Check preservation and new discrepancies separately from exact integrity")
    args = parser.parse_args()
    baseline = load_baseline() if args.regression else None
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    listing = subprocess.check_output(
        [
            "git",
            "ls-tree",
            "-r",
            "-z",
            revision,
            "--",
            "data/sessions",
            "docs/session-reports",
        ]
    )
    tree = {}
    for item in listing.split(b"\0"):
        if not item:
            continue
        meta, name = item.split(b"\t", 1)
        mode, kind, oid = meta.split()
        if kind != b"blob" or mode not in (b"100644", b"100755"):
            raise ValueError("Unexpected tree entry")
        tree[name.decode()] = oid.decode()
    with subprocess.Popen(
        ["git", "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as proc:
        result = scan(tree, lambda oid: read_blob(proc, oid), baseline)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("git cat-file failed")
    print(json.dumps(dict(revision=revision, **result), indent=2, sort_keys=True))
    if args.regression:
        if not result["exact_match"]:
            print("::warning::Q3-RAW-01 remains open. Regression is not exact integrity.", file=sys.stderr)
        return 0 if result["regression"]["passed"] else 1
    return 0 if result["exact_match"] else 1


if __name__ == "__main__":
    sys.exit(main())
