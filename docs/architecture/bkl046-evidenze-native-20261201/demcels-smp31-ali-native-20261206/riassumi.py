"""Summarize paired wing residuals with repeated exposures kept visible."""
import hashlib
import json
from pathlib import Path
from statistics import median
import sys


def describe(rows):
    a = [row for row in rows if "broadened" in row]
    plain = [row["unbroadened"]["relativeL2"] for row in a]
    broad = [row["broadened"]["relativeL2"] for row in a]
    flux = [row["broadened"]["fractionalIntegratedBias"] for row in a
            if row["broadened"]["fractionalIntegratedBias"] is not None]
    return {
        "cases": len(rows), "compared": len(a),
        "relativeL2MedianUnbroadened": median(plain) if a else None,
        "relativeL2MedianBroadened": median(broad) if a else None,
        "pairedRelativeL2MedianChange": median(y - x for x, y in zip(plain, broad)) if a else None,
        "improvements": sum(y < x for x, y in zip(plain, broad)),
        "integratedPositiveObservedSignalCases": len(flux),
        "integratedFractionalBiasMedianBroadened": median(flux) if flux else None,
        "integratedFractionalBiasRangeBroadened": [min(flux), max(flux)] if flux else None,
        "pixelsPerCase": [min(row["comparedPixels"] for row in a),
                          max(row["comparedPixels"] for row in a)] if a else None,
    }


def main(report, summary):
    raw = report.read_bytes()
    cases = json.loads(raw)["cases"]
    exposures = sorted({case["long"] for case in cases})
    result = {
        "inputSha256": hashlib.sha256(raw).hexdigest(),
        "annuli": [{"arcsec": list(arc), **describe([
            row for case in cases for row in case["annuli"] if tuple(row["arcsec"]) == arc
        ])} for arc in [(1.5, 2.5), (2.5, 3.5), (1.5, 3.5)]],
        "longExposures": [{"observation": name, **describe([
            row for case in cases if case["long"] == name for row in case["annuli"]
            if row["arcsec"] == [1.5, 3.5]
        ])} for name in exposures],
        "sharedExposuresAcrossComparisons": True,
        "scientificClosure": False,
    }
    with summary.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))