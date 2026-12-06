"""Audit projected profiles and validate why the SMP80 images fail."""
from hashlib import sha256
import io
import json
from pathlib import Path
from statistics import median
import sys

from astropy.io import fits
import numpy as np

REPORT = "f457e5edd6450b2b22c3261fa3c7aba1d0b5aa18fdc673397e86a5b433caa8cd"
ACQUISITION = "f9c79e81407ee7b37f48ad9a35169fac00feafd65e65ac8a2a5b194fc59e296e"


def read(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"{path.name}: fingerprint differs")
    return raw


def paired_differences(cases):
    index = {}
    for case in cases:
        for record in case["fits"]:
            if "widthArcsec" not in record or record["widthAtBoundary"] or record["shiftAtBoundary"]:
                continue
            product = case["product"]
            stage = "short" if ".N662.t030." in product else "long" if ".N662.t800." in product else None
            if stage is None:
                continue
            key = (case["tile"], case["crossHalfWidthArcsec"], record["reference"], tuple(record["windowAngstrom"]))
            index.setdefault(key, {})[stage] = record["widthArcsec"]
    return [abs(pair["short"] - pair["long"]) for pair in index.values() if len(pair) == 2]


def main(directory, acquisition, report, output):
    acq = json.loads(read(acquisition, ACQUISITION))
    data = json.loads(read(report, REPORT))
    summary = []
    for row in data["targets"]:
        all_fits = [fit for case in row["cases"] for fit in case["fits"]]
        good = [fit for fit in all_fits if "widthArcsec" in fit]
        interior = [fit for fit in good if not (fit["widthAtBoundary"] or fit["shiftAtBoundary"])]
        wings = [fit["heldOutWingRmsRelativeToObservedPeak"] for fit in good]
        differences = paired_differences(row["cases"])
        summary.append({
            "target": row["target"], "projectedCases": len(row["cases"]),
            "projectionFailures": sum("failure" in case for case in row["cases"]),
            "successfulFits": len(good), "failedFits": len(all_fits) - len(good),
            "fitsAtWidthOrShiftBoundary": len(good) - len(interior),
            "heldOutWingFractionRange": [min(wings), max(wings)] if wings else None,
            "shortLongPairsBothInterior": len(differences),
            "shortLongInteriorMedianWidthDifferenceArcsec": median(differences) if differences else None,
            "shortLongInteriorMaxWidthDifferenceArcsec": max(differences) if differences else None,
        })
    smp80, = [item for item in acq["report"] if item["target"] == "LMC-SMP-80"]
    blank = []
    for products in smp80["demcelsTiles"].values():
        for product in products:
            path = directory / "fits" / smp80["target"] / product["file"]
            with fits.open(io.BytesIO(read(path, product["sha256"])), memmap=False) as stack:
                pixels = stack[0].data
                finite = np.isfinite(pixels)
                values = np.unique(pixels[finite])
                blank.append({"file": product["file"], "sha256": product["sha256"],
                              "imageShapeYX": list(pixels.shape), "finite": int(finite.sum()),
                              "distinctFiniteValues": len(values),
                              "soleFiniteValue": float(values[0]) if len(values) == 1 else None})
    result = {
        "schema": "BKL046_DEMCELS_EIGHT_PROJECTED_PROFILE_TRANSFER_SUMMARY_V1",
        "projectionReportSha256": REPORT, "acquisitionSha256": ACQUISITION,
        "comparisonScope": "Gaussian broadening along one fixed axis, core fitted, spatial wings held out",
        "allCases": sum(row["projectedCases"] for row in summary),
        "projectionFailures": sum(row["projectionFailures"] for row in summary),
        "totalFits": sum(row["successfulFits"] for row in summary),
        "fitFailures": sum(row["failedFits"] for row in summary),
        "fitsAtBoundary": sum(row["fitsAtWidthOrShiftBoundary"] for row in summary),
        "smp80RetainedImagePixels": blank, "targets": summary,
        "absolutePsfQualified": False, "scientificClosure": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
