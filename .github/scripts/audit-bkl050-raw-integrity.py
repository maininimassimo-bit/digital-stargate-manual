"""Read-only comparison of tracked session RAW blobs against committed manifests."""

import collections
import hashlib
import json
import re
import subprocess
import sys
from pathlib import PurePosixPath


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


def scan(tree, read):
    groups = {
        "with_report": collections.Counter(),
        "without_report": collections.Counter(),
    }
    sessions = collections.Counter()
    affected = collections.Counter()
    seen = set()
    raw = {
        p for p in tree if re.fullmatch(r"data/sessions/[^/]+/[^/]+/[^/]+/raw/.+", p)
    }
    reports = {
        str(PurePosixPath(p).parent)
        for p in tree
        if re.fullmatch(r"docs/session-reports/[^/]+/[^/]+/[^/]+/[^/]+\.pdf", p)
    }
    for path in sorted(tree):
        if not re.fullmatch(r"data/sessions/[^/]+/[^/]+/[^/]+/manifest\.json", path):
            continue
        folder = PurePosixPath(path).parent
        record = json.loads(read(tree[path]).decode("utf-8-sig"))
        if record["session_id"] != folder.name:
            raise ValueError("Inconsistent session identity")
        report = "docs/session-reports/" + str(folder.relative_to("data/sessions"))
        group = "with_report" if report in reports else "without_report"
        reports.discard(report)
        sessions[group] += 1
        counts = collections.Counter()
        for entry in record["files"]:
            name = entry["path"].replace("\\", "/")
            if name.startswith("/") or ".." in name.split("/") or ":" in name:
                raise ValueError("Unexpected manifest path")
            rel = PurePosixPath(name)
            if not rel.parts or rel.parts[0] != "raw":
                continue
            key = str(folder / rel)
            if key in seen:
                raise ValueError("Duplicate RAW reference")
            seen.add(key)
            data = read(tree[key]) if key in tree else None
            counts[classify(data, entry["size_bytes"], entry["sha256"])] += 1
        if not counts:
            raise ValueError("No RAW entries for session")
        groups[group].update(counts)
        if sum(counts.values()) != counts["exact"]:
            affected[group] += 1
    if not raw or not sessions:
        raise ValueError("Empty RAW inventory")
    return dict(
        sessions=sessions,
        affected_sessions=affected,
        counts=groups,
        tracked_raw=len(raw),
        unlisted_raw=len(raw - seen),
        unmatched_report_folders=len(reports),
        exact_match=not affected and not (raw - seen) and not reports,
    )


def main():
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
        result = scan(tree, lambda oid: read_blob(proc, oid))
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("git cat-file failed")
    print(json.dumps(dict(revision=revision, **result), indent=2, sort_keys=True))
    return 0 if result["exact_match"] else 1


if __name__ == "__main__":
    sys.exit(main())
