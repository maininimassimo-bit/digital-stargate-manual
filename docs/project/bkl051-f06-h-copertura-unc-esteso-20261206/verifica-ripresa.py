"""Verify the completed extended-UNC search and its exact staged object."""
import hashlib
import json
from pathlib import Path
import sys

SCAN = "171e6657efe64ee9a824517ee8de02eb7a743662190bfe081ec5e16e255db9aa"
CHECKPOINT = "e506e8ab760dc80a08c1459e26a96f3011c822f12f6bd66467f25413933d3f97"
RESUME = "0b67e25dedf4090cab19689dc915b5c527fd30f4093418982ae865d99c0054b9"
PRIOR = "7e22dfdcaa89e1d75958b1f1cb9fbcbdb4ef9bc6afeb2449ddcbd022ccc76192"


def read(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name}: fingerprint differs")
    return json.loads(data)


def main(root, output):
    whole = read(root / "unc-esteso/riscontro-h.json", SCAN)
    part = read(root / "unc-esteso-ripresa/riscontro-h.json", RESUME)
    checkpoint = read(root / "unc-esteso/diagnostica-h-locale.json", CHECKPOINT)
    prior = read(root / "riconciliazione.json", PRIOR)
    assert whole["scope"] == part["scope"] == "H" and whole["extendedUncUsed"] and part["extendedUncUsed"]
    assert whole["pinMapSha256"] == part["pinMapSha256"] == prior["pinMapSha256"]
    assert whole["enumerationReachedDeadline"] and checkpoint["partialDirectory"]
    assert len(checkpoint["pendingDirectories"]) == whole["unvisitedQueuedDirectories"] == 37
    assert part["checkpointSha256"] == CHECKPOINT and part["checkpointPaths"] == part["startingDirectories"] == 38
    assert not part["enumerationReachedDeadline"] and part["unvisitedQueuedDirectories"] == 0
    assert not whole["readErrors"] and not part["readErrors"]
    assert all(not receipt["counts"].get("unstableFiles") for receipt in (whole, part))
    assert not part["exactMatches"]
    match, = whole["exactMatches"]
    source = root / "unc-esteso" / f"h-{match['sha256']}.bin"
    blob = source.read_bytes()
    assert len(blob) == match["length"] and hashlib.sha256(blob).hexdigest() == match["sha256"]
    original, = prior["exactAdditionalObjects"]
    assert (original["length"], original["sha256"]) == (match["length"], match["sha256"])
    result = {
        "schema": "BKL051_BLU06_COMPLETED_EXTENDED_UNC_SHARE_SCAN_V1",
        "extendedScanSha256": SCAN, "resumeSha256": RESUME, "checkpointSha256": CHECKPOINT,
        "previousReportSha256": PRIOR, "hRegularFileCoverageCompleted": True,
        "filesInspectedDuringFirstExtendedPass": whole["counts"]["filesInspected"],
        "filesInspectedDuringResume": part["counts"]["filesInspected"],
        "resumedPartMayRepeatPreviouslyInspectedEntries": True, "readErrors": 0,
        "linksOrOfflineSkipped": whole["counts"].get("linksOrOfflineSkipped", 0) +
                                  part["counts"].get("linksOrOfflineSkipped", 0),
        "archivesExaminedInternally": False, "nativeReplay": False,
        "verifiedObjects": prior["verifiedObjects"], "expectedObjects": prior["expectedObjects"],
        "missingObjects": prior["missingObjects"], "mappedHistoricalAliases": prior["mappedHistoricAliases"],
        "missingAliasesByRecordedRoot": prior["missingHistoricAliasesByRecordedRoot"],
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
