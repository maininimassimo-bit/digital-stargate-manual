"""Measure whether signed DeMCELS stellar residuals scale with Gaia G brightness."""
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
import statistics


RESIDUAL_DIGEST = "cf97b7e9f6e7719d5656309fb202601bf4930b2b9c5e57565df2425c52f8ec25"
CATALOG_DIGEST = "245f7231f9cc66ae215161946178a7abe8d4cdec6280dd1c8ed9e49fe5cf9055"


def load(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"{path.name}: source digest differs")
    return json.loads(raw)


def median_model(x, y):
    slopes = [(y[j]-y[i])/(x[j]-x[i]) for i, j in itertools.combinations(range(len(x)), 2) if x[j] != x[i]]
    slope = statistics.median(slopes)
    return statistics.median([v-slope*u for u, v in zip(x, y)]), slope


def tile_summary(items):
    x = [10.0 ** (-0.4 * (r["gaiaG"] - 18)) for r in items]
    y = [r["signedDn"] for r in items]
    predictions = []
    for i, item in enumerate(items):
        xx, yy = x[:i] + x[i+1:], y[:i] + y[i+1:]
        intercept, slope = median_model(xx, yy)
        predictions.append({
            "gaiaId": item["gaiaId"], "gaiaG": item["gaiaG"], "observedSignedDn": y[i],
            "fluxModelAbsoluteErrorDn": abs(y[i] - (intercept + slope*x[i])),
            "constantModelAbsoluteErrorDn": abs(y[i] - statistics.median(yy)),
            "trainingSlopeDnPerFluxAtG18": slope,
        })
    intercept, slope = median_model(x, y)
    a = statistics.mean(row["fluxModelAbsoluteErrorDn"] for row in predictions)
    b = statistics.mean(row["constantModelAbsoluteErrorDn"] for row in predictions)
    return {
        "rows": len(items), "gaiaGMagnitudeRange": [min(r["gaiaG"] for r in items), max(r["gaiaG"] for r in items)],
        "nonnegativeResidualsRetained": sum(v >= 0 for v in y),
        "slopeDnPerFluxAtG18": slope, "interceptDn": intercept,
        "negativeSlopeHeldOutFolds": sum(row["trainingSlopeDnPerFluxAtG18"] < 0 for row in predictions),
        "heldOutFluxModelMaeDn": a, "heldOutConstantMaeDn": b,
        "heldOutImprovementFraction": (b-a)/b,
        "heldOutAbsoluteErrorWins": sum(row["fluxModelAbsoluteErrorDn"] < row["constantModelAbsoluteErrorDn"] for row in predictions),
        "heldOut": predictions,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("residuals", type=Path)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    residual = load(args.residuals, RESIDUAL_DIGEST)
    catalog = load(args.catalog, CATALOG_DIGEST)
    magnitudes = {row["gaiaId"]: row["g"] for row in catalog["candidates"]}
    if len(magnitudes) != len(catalog["candidates"]):
        raise ValueError("Duplicated Gaia identifier")
    tiles = {name: [] for name in sorted(residual["tiles"])}
    seen = set()
    for row in residual["rows"]:
        key = (row["tile"], row["gaiaId"])
        magnitude, signal = magnitudes[row["gaiaId"]], row["signedAmplitudeDn"]
        if key in seen or not math.isfinite(magnitude) or not math.isfinite(signal):
            raise ValueError("Invalid signed measurement")
        seen.add(key)
        tiles[row["tile"]].append({"gaiaId": row["gaiaId"], "gaiaG": magnitude, "signedDn": signal})
    if sorted(len(items) for items in tiles.values()) != [16, 28]:
        raise ValueError("The frozen stellar selection differs")
    ids = [{r["gaiaId"] for r in items} for items in tiles.values()]
    shared = len(set.intersection(*ids))
    if shared != residual["repeated"]["repeatedGaiaStars"]:
        raise ValueError("Tile overlap differs")
    report = {
        "schema": "BKL046_DEMCELS_SIGNED_RESIDUAL_GAIA_FLUX_V1",
        "sourceSha256": {"residuals": RESIDUAL_DIGEST, "catalog": CATALOG_DIGEST},
        "pairedGaiaStars": shared,
        "distinctGaiaStars": len(set.union(*ids)),
        "tiles": {tile: tile_summary(sorted(items, key=lambda x: x["gaiaId"])) for tile, items in tiles.items()},
        "physicalFluxOrPsfCalibrated": False,
        "scientificClosuresAdded": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
