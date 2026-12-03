"""Re-evaluate the StarDICE r instrumental slope on common airmass support."""

import argparse
from hashlib import sha256
import json
from math import log10
from pathlib import Path
from statistics import median


PIN = "527dab93ecd78dd4c6cd62a78cef71e908d0c606d4cd246c80fde7dab47a5b0b"


def median_or_none(values):
    return median(values) if values else None


def evaluate(train, test, series):
    xlo = min(row["airmassApprox"] for row in train)
    xhi = max(row["airmassApprox"] for row in train)
    a = [(row["airmassApprox"], series[row["exposure"]]) for row in train]
    b = [(row["airmassApprox"], series[row["exposure"]]) for row in test
         if xlo <= row["airmassApprox"] <= xhi]
    slope = median([(y2-y1)/(x2-x1) for i, (x1, y1) in enumerate(a)
                    for x2, y2 in a[i+1:] if abs(x2-x1) >= 0.02])
    intercept = median(y - slope*x for x, y in a)
    constant = median(y for _, y in a)
    return {
        "slopeMagnitudePerAirmass": slope,
        "trainingCount": len(a), "trainingAirmassRange": [xlo, xhi],
        "heldOutCount": len(test), "heldOutCountWithinTrainingSupport": len(b),
        "constantMedianAbsoluteResidualMagnitude": median_or_none([abs(y-constant) for _, y in b]),
        "linearMedianAbsoluteResidualMagnitude": median_or_none([abs(y-(intercept+slope*x)) for x, y in b]),
    }


def analyze(raw):
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("Unexpected upstream measurement report")
    report = json.loads(raw)
    night = report["nights"]["2023_09_05"]
    rows = [row for row in night["sample"] if not row["reasons"]]
    if report["selection"] != "ALL_ABOVE_30_DEGREES" or len(rows) != night["accepted"] or len(rows) != 26:
        raise ValueError("Unexpected photometric sample")
    small = {row["exposure"]: -2.5*log10(row["aperture"]["14.30"]["rateADUPerSecond"]) for row in rows}
    large = {row["exposure"]: -2.5*log10(row["aperture"]["19.60"]["rateADUPerSecond"]) for row in rows}
    delta = {key: large[key] - small[key] for key in small}
    ordered = sorted(rows, key=lambda row: row["exposure"])
    even = [row for row in rows if row["rank"] % 2 == 0]
    odd = [row for row in rows if row["rank"] % 2 != 0]
    mid = len(ordered) // 2
    splits = {
        "evenAltitudeRankTrains": (even, odd),
        "oddAltitudeRankTrains": (odd, even),
        "earlierExposureHalfTrains": (ordered[:mid], ordered[mid:]),
        "laterExposureHalfTrains": (ordered[mid:], ordered[:mid]),
    }
    return {
        "schema": "BKL046_STARDICE_DR0_R_COMMON_AIRMASS_SUPPORT_V1",
        "upstreamSha256": PIN, "sourceExposureCount": len(rows),
        "models": {name: {label: evaluate(*split, series) for label, series in (
            ("14.30", small), ("19.60", large), ("pairedLargeMinusSmall", delta)
        )} for name, split in splits.items()},
        "absoluteCalibrationQualified": False, "nativeExecutions": 0, "scientificClosures": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = analyze(args.upstream.read_bytes())
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
