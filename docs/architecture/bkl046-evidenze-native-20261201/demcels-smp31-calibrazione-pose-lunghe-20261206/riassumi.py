"""Classify which real long/short pairs permit independent calibration and broadening."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


def main(source, expected, output):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError("Detector calibration report changed")
    payload = json.loads(raw)
    cases = []
    fractions = []
    for row in payload["longExposures"]:
        refs = row["shortReferences"]
        phot = [case for case in refs if "relativeFluxScale" in case]
        cov = [case for case in refs if "differentialPsfEigenvaluesArcsec2" in case]
        useful = [case for case in phot if case.get("positiveBroadeningOnlyCompatible")]
        fractions.extend(abs(delta) for case in phot for delta in case["heldOutFractionalResiduals"].values())
        cases.append({
            "observation": row["observation"],
            "withRelativeScale": [case["reference"] for case in phot],
            "withPsfCovariance": [case["reference"] for case in cov],
            "withPositiveBroadeningOnlyAndScale": [case["reference"] for case in useful],
            "relativeScaleRange": [min(case["relativeFluxScale"] for case in phot),
                                   max(case["relativeFluxScale"] for case in phot)] if phot else None,
            "trainingMatchesAcrossShorts": [min(case["trainingPhotometryMatches"] for case in refs),
                                            max(case["trainingPhotometryMatches"] for case in refs)],
            "holdoutMatchesAcrossShorts": [min(case["heldOutPhotometryMatches"] for case in refs),
                                           max(case["heldOutPhotometryMatches"] for case in refs)],
        })
    result = {
        "schema": "BKL046_SMP31_ACTUAL_LONG_STELLAR_CALIBRATION_SUMMARY_V1",
        "sourceReportSha256": expected,
        "distinctTrainingStarsConsidered": len(payload["trainingSourceIds"]),
        "distinctHeldOutStarsConsidered": len(payload["holdoutSourceIds"]),
        "comparisonPairs": sum(len(row["shortReferences"]) for row in payload["longExposures"]),
        "pairsWithPhotometricScale": sum(len(case["withRelativeScale"]) for case in cases),
        "pairsWithMeasuredPsfCovariance": sum(len(case["withPsfCovariance"]) for case in cases),
        "pairsWithScaleAndPositiveBroadeningOnly": sum(len(case["withPositiveBroadeningOnlyAndScale"]) for case in cases),
        "heldOutAbsoluteMedianResidual": median(fractions) if fractions else None,
        "heldOutAbsoluteMaximumResidual": max(fractions) if fractions else None,
        "longExposures": cases, "nativeLongRecovered": False, "scientificClosure": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    source, expected, output = sys.argv[1:]
    main(Path(source), expected, Path(output))
