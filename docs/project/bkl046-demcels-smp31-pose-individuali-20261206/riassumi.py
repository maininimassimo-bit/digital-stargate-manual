"""Summarize verified native detector masks, keeping unmatched observations separate."""
from hashlib import sha256
import json
from pathlib import Path
import sys

INPUT = "532194c15c22f6fb48262a9f007b8957b798ec124f6f72f791a784d4d07c6bbd"
ACQUISITION = "5f0c125fbc5076079a06ea38680afb380200e2ad0f7c7277e6e8586fdce90c9b"


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"{path.name}: fingerprint differs")
    return json.loads(data)


def main(root, output):
    values = checked(root / "riscontro.json", INPUT)["observations"]
    assert len(values) == 15 and not any("failed" in row for row in values)
    groups = []
    for label, rows in (
        ("30s", [r for r in values if r["exposureSeconds"] == 30]),
        ("800s", [r for r in values if r["exposureSeconds"] == 800]),
        ("other", [r for r in values if r["exposureSeconds"] not in (30, 800)]),
    ):
        source = [r["measurement"] for r in rows]
        metrics = {}
        for radial in (.5, 1, 1.5, 3.5):
            circle = [next(m for m in r["maskMetrics"] if m["radiusArcsec"] == radial) for r in source]
            fractions = [(r["saturatedFlag3"] + r["bleedFlag4"])/r["totalPixels"] for r in circle]
            metrics[str(radial)] = [min(fractions), max(fractions)]
        groups.append({
            "group": label, "detectorMeasurements": len(rows),
            "centralFlagZero": sum(row["maskAtNearestPixel"] == 0 for row in source),
            "centralSaturatedFlag3": sum(row["maskAtNearestPixel"] == 3 for row in source),
            "saturatedOrBleedFractionRangeByApertureRadiusArcsec": metrics,
        })
    sid = checked(root / "acquisizione.json", ACQUISITION)
    result = {
        "schema": "BKL046_SMP31_INDIVIDUAL_N662_SATURATION_SUMMARY_V1",
        "detectorReportSha256": INPUT, "queryAcquisitionSha256": ACQUISITION,
        "distinctSiaIndexOffsets": sorted({row["detectorsContainingSource"][0]["actualFitsHduIndex"] -
                                          row["archiveHduIndexReportedBySia"] for row in values}),
        "unmatchedArchiveCandidates": len(sid["noMatchingMasksInSiaHduSearch"]),
        "groups": groups, "stackExactInputJoinVerified": False, "scientificClosure": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
