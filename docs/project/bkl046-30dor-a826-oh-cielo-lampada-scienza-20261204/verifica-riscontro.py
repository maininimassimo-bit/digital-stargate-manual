"""Rebuild the public summary from the archived per-slice detector comparisons."""
from hashlib import file_digest
import json
from pathlib import Path
from statistics import median
import sys

first, second, output = map(Path, sys.argv[1:])
def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()

reference = digest(first)
if digest(second) != reference:
    raise ValueError("Replica differs from the original report")
data = json.loads(first.read_bytes())
names = [r["label"] for r in data["inputExposures"]]
seconds = [r["seconds"] for r in data["inputExposures"]]
if names != ["sky", "lamp", "science1", "science2", "science3", "science4"]:
    raise ValueError("Unexpected original exposure order")
channels = data["channels"]
if [x["ifu"] for x in channels] != [f"CHAN{i:02}" for i in range(1, 25)]:
    raise ValueError("Missing or repeated detector")
for block in channels:
    if [x["slice"] for x in block["slices"]] != list(range(1, 49)):
        raise ValueError("Missing or repeated slice")
offsets = [str(x) for x in data["fixedOffsetAngstrom"]]
summaries = {}
for offset in offsets:
    rows = [r["comparisons"][offset] for c in channels for r in c["slices"]
            if offset in r["comparisons"]]
    if any(len(r["supportSamePixels"]) != 3 or min(r["supportSamePixels"]) < 8 for r in rows):
        raise ValueError("Unexpected core/sideband common support")
    summary = {}
    for i, name in enumerate(names):
        summary[name] = {}
        for j, quantile in enumerate(("q25", "q50")):
            vals = [r["perExposureQuantileIndexAdu"][i][j] for r in rows]
            previous = data["aggregate"][offset][name][quantile]
            rebuilt = {"n": len(vals), "median": median(vals), "positive": sum(v > 0 for v in vals)}
            if any(previous[key] != value for key, value in rebuilt.items()):
                raise ValueError("Aggregate did not match the independently rebuilt median and sign census")
            if name.startswith("science"):
                deltas = [v / seconds[i] - r["perExposureQuantileIndexAdu"][0][j] / seconds[0]
                          for v, r in zip(vals, rows, strict=True)]
                delta = {"n": len(deltas), "median": median(deltas), "positive": sum(v > 0 for v in deltas)}
                if any(previous["pairedRawRateDifferenceAduPerSecond"][k] != v for k, v in delta.items()):
                    raise ValueError("Rate difference did not match the independently rebuilt median and sign census")
                rebuilt["rawScienceMinusSkyRateAduPerSecond"] = delta
            summary[name][quantile] = rebuilt
    summaries[offset] = summary

report = {
    "schema": "BKL046_30DOR_A826_MATCHED_RAW_OH_SUMMARY_V1",
    "fullReportSha256": reference, "identicalRawReportReplica": True,
    "inputExposures": data["inputExposures"], "inputPins": data["pins"],
    "detectorCount": len(channels), "potentialSlices": sum(len(x["slices"]) for x in channels),
    "fixedCenterAirAngstrom": data["fixedCenterAirAngstrom"], "summaries": summaries,
    "zeroOffsetByDetector": data["byChannel"]["0"],
    "historicalSkyModelRecovered": False, "fluxCalibrationApplied": False,
    "scientificClosures": 0, "nativeExecutions": 0,
}
with output.open("x", encoding="utf-8", newline="\n") as f:
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False), file=f)
