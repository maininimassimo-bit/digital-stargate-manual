"""Summarize residuals on identical observed pixels for the four stellar models."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


def main(report, summary):
    raw = report.read_bytes()
    cases = json.loads(raw)["cases"]
    good = [row for row in cases if "wings" in row]
    result = {
        "inputSha256": sha256(raw).hexdigest(),
        "cases": len(cases),
        "compared": len(good),
        "exposuresCompared": len({row["long"] for row in good}),
        "exclusions": [{k: row[k] for k in ("short", "long", "failure")}
                       for row in cases if "failure" in row],
        "astrometricHoldoutImproved": sum(
            c["stellarCalibration"]["centroidHoldoutMedianArcsecAfter"]
            < c["stellarCalibration"]["centroidHoldoutMedianArcsecBefore"] for c in good),
        "astrometricHoldoutMedianAcrossPairsArcsec": {
            key: median(c["stellarCalibration"]["centroidHoldoutMedianArcsec" + key] for c in good)
            for key in ["Before", "After"]
        },
        "annuli": [],
    }
    for i, bounds in enumerate([(1.5, 2.5), (2.5, 3.5), (1.5, 3.5)]):
        rows = [case["wings"][i] for case in good]
        assert all(tuple(row["arcsec"]) == bounds for row in rows)
        annulus = {"arcsec": list(bounds)}
        for key in ["original", "apertureOnly", "shiftOnly", "apertureAndShift"]:
            annulus[key] = {
                "medianRelativeL2": median(row[key]["relativeL2"] for row in rows),
                "medianIntegratedBias": median(row[key]["fractionalIntegratedBias"] for row in rows
                                               if row[key]["fractionalIntegratedBias"] is not None),
                "improvedRelativeL2": sum(row[key]["relativeL2"] < row["original"]["relativeL2"]
                                          for row in rows),
            }
        result["annuli"].append(annulus)
    with summary.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))