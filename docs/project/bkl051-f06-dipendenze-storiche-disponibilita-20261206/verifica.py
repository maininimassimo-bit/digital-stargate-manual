"""Check the historic BLU06 dependency manifest against the VM's current storage."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import re
import stat
import sys

INPUT = "5a24cb791f79a2086c02a918cec70b1b786a309947cf473f39334a232da02579"
MEMBERS = "2dd727ae92a1c72486808359249fa20c1b7e37dca3737b865c8db680749cf5f4"
PREFIXES = {("c:", "program files", "pixinsight", "doc"), ("k:", "digitalstargate")}
PREFIXES.update(("k:", name) for name in (
    "dsg051-cal-f01-r1", "dsg051-cal-f02-k2", "dsg051-cal-f03-k1",
    "dsg051-cal-f04-k1", "dsg051-cal-f05-k1", "dsg051-cal-r5", "dsg051-cal-r6",
))


def read_pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Different pin for {path.name}")
    return json.loads(raw)


def checked_path(text):
    parts = text.casefold().split("/")
    if not any(tuple(parts[:len(prefix)]) == prefix for prefix in PREFIXES):
        raise ValueError("Reference outside the historic perimeter")
    if any(part in ("", ".", "..") or "\\" in part or ":" in part for part in parts[1:]):
        raise ValueError("Invalid reference")
    return Path(PureWindowsPath(text))


def classify(ref):
    path = checked_path(ref["path"])
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            return "notOrdinaryFile"
        if info.st_size != ref["byteLength"]:
            return "lengthMismatch"
        with path.open("rb") as stream:
            checksum = sha256()
            count = 0
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                checksum.update(chunk)
                count += len(chunk)
        after = path.lstat()
        if (info.st_ino, info.st_size, info.st_mtime_ns) != (after.st_ino, after.st_size, after.st_mtime_ns):
            return "changedDuringRead"
    except FileNotFoundError:
        return "missing"
    except PermissionError:
        return "accessDenied"
    except OSError as exc:
        return f"osError{exc.winerror}"
    return "exact" if (count, checksum.hexdigest()) == (ref["byteLength"], ref["sha256"]) else "digestMismatch"


def write(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(data, indent=2, allow_nan=False) + "\n")


def main(root, output):
    gate = root / "work/calibration-flat06-completed-evidence-gate-20261115-r1"
    manifest = read_pinned(gate / "ARCHIVE-EXTERNAL-DEPENDENCIES.json", INPUT)
    members = read_pinned(gate / "ARCHIVE-MEMBERS.json", MEMBERS)
    refs = manifest["references"]
    if len(refs) != 10995 or len({r["path"].casefold() for r in refs}) != len(refs):
        raise ValueError("Reference coverage differs")
    for ref in refs:
        if not re.fullmatch(r"[a-f0-9]{64}", ref["sha256"]) or not isinstance(ref["byteLength"], int):
            raise ValueError("Invalid length or digest claim")
    def key(ref):
        return ref["sha256"], ref["byteLength"]
    embedded = {key(item["source"]) for item in members}
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(classify, refs))
    summary = Counter(results)
    unique = {key(ref) for ref in refs}
    live = {key(ref) for ref, result in zip(refs, results, strict=True) if result == "exact"}
    astronomical = {key(ref) for ref in manifest["originalAstronomicalSources"]}
    by_root = {}
    detail = []
    for ref, result in zip(refs, results, strict=True):
        prefix = "/".join(ref["path"].split("/")[:2])
        by_root.setdefault(prefix, Counter())[result] += 1
        detail.append(dict(ref, status=result, exactBytesAtOtherListedPath=key(ref) in live,
                           sameDigestListedInsideVerifiedArchive=key(ref) in embedded))
    write(output / "dettaglio-locale.json", detail)
    write(output / "riscontro.json", dict(
        schema="BKL051_BLU06_EXTERNAL_DEPENDENCIES_READBACK_V1", manifestSha256=INPUT,
        memberManifestSha256=MEMBERS, references=len(refs), statusCounts=dict(summary),
        uniqueByteObjects=len(unique), objectsAvailableAtListedPaths=len(live),
        objectsMatchedByVerifiedArchiveMemberManifest=len(unique & embedded),
        objectsAvailableAtListedPathOrVerifiedArchive=len(unique & (live | embedded)),
        unresolvedByteObjects=len(unique - (live | embedded)),
        originalAstronomicalSources=len(astronomical),
        exactOriginalAstronomicalSources=len(astronomical & live),
        rootCounts=by_root, standaloneScientificReplayVerified=False,
    ))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
