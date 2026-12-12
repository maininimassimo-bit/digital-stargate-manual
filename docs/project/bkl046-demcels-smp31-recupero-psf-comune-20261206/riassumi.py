"""Summarize paired recovery errors before and after common-resolution smoothing."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

RECOVERY = "13aa9fe7c5ae9c318a661e9687bf03d75a8118076f6318d79a4fcf91558e362f"
HELD = "f555dae88d20a18fcdbfd7a07e1fea887c55fe967a26c6a36443d031654e578c"


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"{path.name}: fingerprint differs")
    return json.loads(data)


def descriptive(rows):
    return {"signedRange": [min(rows), max(rows)], "medianAbsolute": median(map(abs, rows)),
            "withinFivePercent": sum(abs(row) <= .05 for row in rows)}


def main(recovery, held, output):
    result = checked(recovery, RECOVERY)
    stars = checked(held, HELD)
    assert result["validShortPoses"] == 6 and result["actualLongMasks"] == 8
    assert len(result["cases"]) == 240 and not result["nativeLongRecovered"]
    reserved = [star for row in stars["measurements"] for star in row["heldOutStarMeasurements"]]
    accepted = [star for star in reserved if "convolvedAxesArcsec" in star]
    before = [axis for star in accepted for axis in star["rawAxesArcsec"]]
    blurred = [axis for star in accepted for axis in star["convolvedAxesArcsec"]]
    summaries = []
    for i, aperture in enumerate((1.5, 2.5, 3.5)):
        data = [ap for case in result["cases"] for ap in case.get("apertures", ())
                if ap["radiusArcsec"] == aperture and not ap.get("failure")
                and "beforeMatchingFixedStellarError" in ap]
        shift = [row["originalAndSmoothedFluxByAperture"][i]["smoothed"] /
                 row["originalAndSmoothedFluxByAperture"][i]["original"] - 1
                 for row in result["shortAudit"] if not row.get("failure")]
        summaries.append({
            "apertureRadiusArcsec": aperture, "matchedCaseCount": len(data),
            "beforeMatchingFixedStellarScale": descriptive([ap["beforeMatchingFixedStellarError"] for ap in data]),
            "afterMatchingFixedStellarScale": descriptive([ap["fixedStellarScaleFractionalError"] for ap in data]),
            "shortFluxShiftFromBroadeningRange": [min(shift), max(shift)],
        })
    data = {
        "schema": "BKL046_SMP31_COMMON_PSF_MASK_RECOVERY_SUMMARY_V1",
        "recoverySha256": RECOVERY, "stellarHoldoutSha256": HELD,
        "gaussianTargetFwhmArcsec": result["commonModelFwhmArcsec"],
        "reservedStarCases": len(reserved), "reservedAcceptedStarCases": len(accepted),
        "rawStellarAxesArcsecRange": [min(before), max(before)],
        "smoothedStellarAxesArcsecRange": [min(blurred), max(blurred)],
        "apertures": summaries, "nativeLongRecovered": False, "scientificClosure": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(data, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
