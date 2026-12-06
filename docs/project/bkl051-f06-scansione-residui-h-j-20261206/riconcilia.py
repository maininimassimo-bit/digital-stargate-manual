"""Reconcile completed H/J search receipts against immutable BLU06 pins."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import sys

PIN_MAP = "9ae9b59941944373d58398e8c38be366b44e2575439653fd228230282cf59252"
BASELINE = "42405b30499871ae16be018d532cc348d0209a638a76cd4e1248a39849995f0b"


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"{path.name}: original fingerprint differs")
    return json.loads(data)


def historic_root(path):
    parts = PureWindowsPath(path).parts
    if len(parts) < 2:
        raise ValueError("Invalid historic alias")
    if parts[0].upper() == "C:\\" and parts[1] == "Program Files":
        return "C:/Program Files/PixInsight"
    return parts[0].replace("\\", "/").upper() + parts[1]


def reconcile(directory, pin_path, before):
    pin_records = checked(pin_path, PIN_MAP)
    prior = checked(before, BASELINE)
    pinned = {(row["length"], row["sha256"]): row["historicPaths"] for row in pin_records}
    if (len(pinned) != prior["missingObjects"] or
            sum(map(len, pinned.values())) != prior["expectedHistoricAliases"] - prior["mappedHistoricAliases"]):
        raise ValueError("Recovery cursor differs from preceding receipt")

    located = defaultdict(list)
    coverage = []
    for label in ("h", "j"):
        receipt = directory / f"riscontro-{label}.json"
        payload = receipt.read_bytes()
        scan = json.loads(payload)
        if (scan["schema"], scan["scope"], scan["pinMapSha256"], scan["uniqueMissingPinsConsidered"]) != (
            "BKL051_MISSING_BYTES_SHARE_SCAN_V1", label.upper(), PIN_MAP, len(pinned)
        ):
            raise ValueError(f"{receipt.name}: inconsistent scope")
        for entry in scan["exactMatches"]:
            oid = (entry["length"], entry["sha256"])
            if oid not in pinned or label.upper() in located[oid]:
                raise ValueError(f"{receipt.name}: duplicate or unknown object")
            source = directory / f"{label}-{oid[1]}.bin"
            data = source.read_bytes()
            if (len(data), sha256(data).hexdigest()) != oid:
                raise ValueError(f"{source.name}: staged bytes differ")
            located[oid].append(label.upper())
        coverage.append({
            "share": label.upper(), "receiptSha256": sha256(payload).hexdigest(),
            "counts": scan["counts"], "matches": len(scan["exactMatches"]),
            "reachedDeadline": scan["enumerationReachedDeadline"],
            "unvisitedQueuedDirectories": scan["unvisitedQueuedDirectories"],
            "readErrors": scan["readErrors"],
        })

    missing = {key: paths for key, paths in pinned.items() if key not in located}
    matching_aliases = sum(len(pinned[key]) for key in located)
    missing_by_root = dict(sorted(Counter(
        historic_root(path) for paths in missing.values() for path in paths
    ).items()))
    return {
        "schema": "BKL051_BLU06_RECOVERY_H_J_RECONCILIATION_V1",
        "previousReportSha256": BASELINE,
        "pinMapSha256": PIN_MAP,
        "scans": coverage,
        "regularScopeCompleted": all(
            item["readErrors"] == 0 and not item["reachedDeadline"]
            and item["unvisitedQueuedDirectories"] == 0 and item["counts"].get("unstableFiles", 0) == 0
            for item in coverage
        ),
        "exactAdditionalObjects": [
            {"length": key[0], "sha256": key[1], "onShares": shares,
             "historicAliasCount": len(pinned[key])}
            for key, shares in sorted(located.items())
        ],
        "verifiedObjects": prior["verifiedObjects"] + len(located),
        "expectedObjects": prior["expectedObjects"],
        "missingObjects": len(missing),
        "mappedHistoricAliases": prior["mappedHistoricAliases"] + matching_aliases,
        "expectedHistoricAliases": prior["expectedHistoricAliases"],
        "missingHistoricAliasesByRecordedRoot": missing_by_root,
        "archiveContentsInspected": False,
        "nativeReplay": False,
    }


def main(directory, pin_path, before, output):
    result = reconcile(directory, pin_path, before)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
