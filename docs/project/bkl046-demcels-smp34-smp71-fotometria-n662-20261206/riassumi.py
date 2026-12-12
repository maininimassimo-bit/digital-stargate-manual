"""Compare the usable N662 flux distributions without replacing flagged measurements."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


def report(rows, radius):
    values = []
    excluded = []
    for row in rows:
        object_ap, = [item for item in row["object"] if item["radiusArcsec"] == radius]
        if "relativeScaleFromTrainingStars" in row and object_ap["eligibleForPhotometricComparison"]:
            ap, = [item for item in row["normalizedObjectPerSecond"] if item["radiusArcsec"] == radius]
            values.append(ap["netFluxPerSecondAtReferenceScale"])
        else:
            excluded.append({
                "observation": row["observation"],
                "saturationOrBleed": not object_ap["noSaturationOrBleedInOuterCheckedRadius"],
                "noRelativeScale": "relativeScaleFromTrainingStars" not in row,
            })
    if not values:
        return {"eligible": 0, "excluded": excluded}
    middle = median(values)
    return {
        "eligible": len(values), "excluded": excluded, "median": middle, "range": [min(values), max(values)],
        "fullRangeOverMedian": (max(values) - min(values)) / middle,
    }


def main(source, expected, output):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError("Photometric report changed")
    result = json.loads(raw)
    fields = []
    for field in result["controls"]:
        summaries = []
        for radius in (1.5, 2.5, 3.5):
            short, long = [report(field[role], radius) for role in ("shortFrames", "longFrames")]
            change = long["median"] / short["median"] - 1 if short["eligible"] and long["eligible"] else None
            summaries.append({
                "radiusArcsec": radius, "short": short, "long": long,
                "fractionalDifferenceOfLongAndShortMedians": change,
            })
        held = [abs(delta) for role in ("shortFrames", "longFrames") for row in field[role]
                if row["observation"] != field["referenceShortObservation"]
                for delta in row.get("heldOutFractionalFluxResidualBySourceId", {}).values()]
        fields.append({"target": field["target"], "heldOutComparisonObservations": len(held),
                       "heldOutMedianAbsoluteFractionalResidual": median(held) if held else None,
                       "heldOutMaximumAbsoluteFractionalResidual": max(held) if held else None,
                       "apertures": summaries})
    report_body = {"schema": "BKL046_N662_CONTROL_NEBULAE_MASKED_LONG_SHORT_FLUX_SUMMARY_V1",
                   "photometryReportSha256": expected, "fields": fields,
                   "absoluteFluxCalibrated": False, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report_body, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    source, expected, output = sys.argv[1:]
    main(Path(source), expected, Path(output))
