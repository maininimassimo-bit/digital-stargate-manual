"""Report aperture dependence and held-out control spread for the SMP31 repeatability test."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

INPUT = "28c58bcd1e0bd9e07a1f4de9ed6fec28651d89bee9fe7a4c3ad7c915e07d7135"


def aperture(row, radius):
    item, = [a for a in row["normalizedObjectPerSecond"] if a["radiusArcsec"] == radius]
    if not item["eligible"]:
        raise ValueError(f"{row['observation']}: failed aperture support")
    return item["netFluxPerSecondAtReferenceScale"]


def main(source, output):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != INPUT:
        raise ValueError("Photometric report changed")
    result = json.loads(raw)
    short = result["shortFrames"]
    intermediate, = result["otherExposure"]
    assert len(short) == 6 and len(result["trainingGaiaIds"]) == 5 and len(result["holdoutGaiaIds"]) == 4
    reference = result["relativeReferenceObservation"]
    held_out = [abs(delta) for row in short if row["observation"] != reference
                for delta in row["heldOutFractionalFluxResidualBySourceId"].values()]
    dimensions = []
    for radius in result["apertureRadiiArcsec"]:
        values = [aperture(row, radius) for row in short]
        mean = median(values)
        bounds = [min(values), max(values)]
        extra = aperture(intermediate, radius)
        dimensions.append({
            "apertureArcsec": radius, "shortExposureMedian": mean, "shortExposureRange": bounds,
            "shortExposureFullRangeOverMedian": (bounds[1] - bounds[0]) / mean,
            "intermediateExposure": extra, "intermediateFractionalDifferenceFromShortMedian": (extra - mean)/mean,
            "intermediateInsideShortExposureRange": bounds[0] <= extra <= bounds[1],
        })
    summary = {
        "schema": "BKL046_SMP31_SHORT_EXPOSURE_RELATIVE_REPEATABILITY_V1",
        "photometricReportSha256": INPUT, "shortFrames": len(short),
        "relativeControlFitStars": len(result["trainingGaiaIds"]), "heldOutStars": len(result["holdoutGaiaIds"]),
        "heldOutStarResidualsExcludingReferenceFrame": len(held_out),
        "heldOutMedianAbsoluteFractionalResidual": median(held_out),
        "heldOutMaximumAbsoluteFractionalResidual": max(held_out),
        "otherExposureSeconds": intermediate["exposureSeconds"],
        "otherExposureHeldOutMaximumAbsoluteFractionalResidual":
            max(abs(value) for value in intermediate["heldOutFractionalFluxResidualBySourceId"].values()),
        "apertures": dimensions, "absoluteFluxCalibrated": False, "exposureIndependenceAssumedForUncertainty": False,
        "scientificClosure": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(summary, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
