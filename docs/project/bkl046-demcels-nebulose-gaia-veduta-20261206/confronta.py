"""Compare the paired stellar widths with interior nebular fits on the same tiles."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

STARS = "4220bd7b97cb6abb65dda04860f8e0220e251ddcb3f1dc4b15e563995546e3fd"
NEBULAE = "f457e5edd6450b2b22c3261fa3c7aba1d0b5aa18fdc673397e86a5b433caa8cd"


def read(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name}: fingerprint differs")
    return json.loads(data)


def interior_by_tile(payload):
    index = {}
    for target in payload["targets"]:
        for case in target["cases"]:
            if ".N662.t030." in case["product"]:
                role = "short"
            elif ".N662.t800." in case["product"]:
                role = "long"
            else:
                continue
            field = target["target"], case["tile"]
            items = index.setdefault(field, {})
            for fit in case["fits"]:
                if "widthArcsec" not in fit or fit["widthAtBoundary"] or fit["shiftAtBoundary"]:
                    continue
                key = case["crossHalfWidthArcsec"], fit["reference"], tuple(fit["windowAngstrom"])
                items.setdefault(key, {})[role] = fit["widthArcsec"]
    return {field: [pair["short"] - pair["long"] for pair in cases.values() if len(pair) == 2]
            for field, cases in index.items()}


def main(stellar, nebula, output):
    stars = read(stellar, STARS)
    widths = interior_by_tile(read(nebula, NEBULAE))
    unique = set()
    rows = []
    for group in stars["groups"]:
        unique.update(row["sourceId"] for row in group["samples"]
                      if all("parallelToStisArcsec" in row[stage] for stage in ("short", "long")))
        differences = widths[(group["target"], group["tile"])]
        if not differences or group["pairedStellarFits"] == 0:
            raise ValueError("Both comparisons require paired values")
        nebular = median(differences)
        stellar = group["pairedMedianStisAxisDifferenceArcsec"]
        rows.append({
            "target": group["target"], "tile": group["tile"],
            "pairedStellarFits": group["pairedStellarFits"], "pairedInteriorNebularFits": len(differences),
            "stellarMedianShortMinusLongArcsec": stellar, "nebularMedianShortMinusLongArcsec": nebular,
            "stellarRangeArcsec": group["pairedStisAxisDifferenceRangeArcsec"],
            "nebularRangeArcsec": [min(differences), max(differences)],
            "differenceOfWidthDifferencesArcsec": nebular - stellar,
        })
    result = {
        "schema": "BKL046_DEMCELS_N662_GAIA_NEBULA_PAIRED_CONTRAST_V1",
        "stellarEvidenceSha256": STARS, "nebularEvidenceSha256": NEBULAE,
        "distinctGaiaSources": len(unique),
        "pairedFittedStarOccurrences": sum(row["pairedStellarFits"] for row in rows),
        "bothAxesFitForStars": True, "nebularMeasurementsAreOneDimensional": True,
        "interpretation": "Descriptive contrasts; stellar and nebular widths are not identical estimands.",
        "singlePhysicalCauseIdentified": False, "scientificClosure": False, "groups": rows,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
