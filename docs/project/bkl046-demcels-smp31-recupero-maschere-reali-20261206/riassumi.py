"""Report worst and typical error by physical aperture, without treating repeats as independent."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

METHODS = (
    "maskedOnlyFractionalError", "recoveredFractionalError", "fixedStellarScaleFractionalError",
)


def ranges(values):
    ordered = sorted(values)
    return {
        "signedRange": [ordered[0], ordered[-1]],
        "medianAbsolute": median(abs(value) for value in ordered),
        "withinFivePercent": sum(abs(value) <= .05 for value in ordered),
    }


def main(report, expected, output):
    raw = report.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError("Detector recovery report differs")
    payload = json.loads(raw)
    assert payload["runs"] == 240 and not payload["nativeLongRecovered"]
    dimensions = []
    for aperture in (1.5, 2.5, 3.5):
        cases = [(group["observedShort"], trial) for group in payload["results"]
                 for trial in group.get("apertures", ()) if trial["radiusArcsec"] == aperture and not trial.get("failure")]
        if not cases:
            raise ValueError("No valid recovery observations")
        targets = {obs for obs, _ in cases}
        dimensions.append({
            "apertureRadiusArcsec": aperture, "validCombinations": len(cases),
            "maskedAreaFractionRange": [min(row["maskedAreaFraction"] for _, row in cases),
                                        max(row["maskedAreaFraction"] for _, row in cases)],
            "byMethod": {method: ranges([row[method] for _, row in cases]) for method in METHODS},
            "worstAbsoluteFixedScaleErrorByObservedShort": {
                obs: max(abs(row["fixedStellarScaleFractionalError"]) for name, row in cases if obs == name)
                for obs in sorted(targets)
            },
        })
    result = {
        "schema": "BKL046_SMP31_REAL_LONG_MASK_SHORT_FLUX_RECOVERY_SUMMARY_V1",
        "recoveryReportSha256": expected, "distinctObservedShorts": payload["shortPoses"],
        "distinctActualLongMasks": payload["actualLongMasks"], "apertures": dimensions,
        "combinationsIndependent": False, "nativeLongRecovered": False, "scientificClosure": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    report, expected, output = sys.argv[1:]
    main(Path(report), expected, Path(output))
