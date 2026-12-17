"""Read project shares for exact missing historic BKL-051 bytes, including renamed copies."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import time

MAP_SHA = "9ae9b59941944373d58398e8c38be366b44e2575439653fd228230282cf59252"
ROOTS = {
    "j": r"\\172.30.246.1\DSG-J-Codex$\2026-10-09",
    "h": r"\\172.30.246.1\DSG-H-Codex$\Produzione\2026-10-13",
}
UNFOLLOWED_FLAGS = stat.FILE_ATTRIBUTE_REPARSE_POINT | stat.FILE_ATTRIBUTE_OFFLINE


def emit(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(value, file, indent=2)
        file.write("\n")


def scan(label, output, pinmap):
    data = pinmap.read_bytes()
    if hashlib.sha256(data).hexdigest() != MAP_SHA:
        raise ValueError("Historic pin map changed")
    pending = {(item["length"], item["sha256"]): item["historicPaths"]
               for item in json.loads(data) if item["gitBlob"] is None}
    if len(pending) != 25:
        raise ValueError("Wrong set of missing objects")
    sizes = {size for size, _ in pending}
    names = {path.rsplit("/", 1)[-1].casefold() for aliases in pending.values() for path in aliases}
    counts = Counter()
    stack = [ROOTS[label]]
    root_state = os.stat(stack[0], follow_symlinks=False)
    if not stat.S_ISDIR(root_state.st_mode) or root_state.st_file_attributes & UNFOLLOWED_FLAGS:
        raise ValueError("Root is not an ordinary online directory")
    errors, found = [], {}
    deadline = time.monotonic() + 720
    limited = False
    while stack and not limited:
        current = stack.pop()
        try:
            with os.scandir(current) as listing:
                for entry in listing:
                    if time.monotonic() >= deadline:
                        limited = True
                        break
                    try:
                        attr = entry.stat(follow_symlinks=False)
                        if attr.st_file_attributes & UNFOLLOWED_FLAGS:
                            counts["linksOrOfflineSkipped"] += 1
                            continue
                        if stat.S_ISDIR(attr.st_mode):
                            if entry.name.casefold() == ".git":
                                counts["gitDirectoriesSkipped"] += 1
                            else:
                                stack.append(entry.path)
                            continue
                        if not stat.S_ISREG(attr.st_mode):
                            counts["specialFilesSkipped"] += 1
                            continue
                        counts["filesInspected"] += 1
                        if entry.name.casefold() in names:
                            counts["historicalNamesSeen"] += 1
                        if attr.st_size not in sizes:
                            continue
                        counts["matchingLengthsSeen"] += 1
                        with open(entry.path, "rb") as file:
                            before = os.fstat(file.fileno())
                            blob = file.read(attr.st_size + 1)
                            after = os.fstat(file.fileno())
                        if (before.st_mtime_ns, before.st_size) != (after.st_mtime_ns, after.st_size):
                            counts["unstableFiles"] += 1
                            continue
                        key = len(blob), hashlib.sha256(blob).hexdigest()
                        counts["matchingLengthHashesComputed"] += 1
                        if key not in pending or key in found:
                            continue
                        dest = output / f"{label}-{key[1]}.bin"
                        with dest.open("xb") as file:
                            file.write(blob)
                        if dest.read_bytes() != blob:
                            raise ValueError("Reread of staged object differs")
                        found[key] = entry.path
                    except OSError as exc:
                        errors.append({"path": entry.path, "winerror": exc.winerror})
                if not limited:
                    counts["directoryListingsCompleted"] += 1
        except OSError as exc:
            errors.append({"path": current, "winerror": exc.winerror})
    emit(output / f"diagnostica-{label}-locale.json", {
        "errors": errors,
        "exactSources": [{"sha256": key[1], "source": source} for key, source in sorted(found.items())],
    })
    emit(output / f"riscontro-{label}.json", {
        "schema": "BKL051_MISSING_BYTES_SHARE_SCAN_V1",
        "scope": label.upper(), "pinMapSha256": MAP_SHA, "uniqueMissingPinsConsidered": len(pending),
        "uniqueExpectedSizes": len(sizes), "uniqueExpectedNames": len(names), "counts": dict(counts),
        "enumerationReachedDeadline": limited, "unvisitedQueuedDirectories": len(stack),
        "readErrors": len(errors), "exactMatches": [
            {"length": key[0], "sha256": key[1]} for key in sorted(found)
        ],
        "nativeTrial": False,
    })


if __name__ == "__main__":
    scan(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]))
