import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


INPUTS = {
    "xp": ("BKL046-Bayer-XP-GAVO-v1/riscontro.json", "a7f6cf854bd974f6eda3f37efbb3908897f1fdae394b52cab12273452aaeca08"),
    "optical": ("BKL046-Bayer-passband-v1/riscontro-verificato.json", "829812223d0e6076ec419f77c425574ae54436fd4cb76440162845ac15699ab9"),
    "ic": ("BKL046-Bayer-Gaia-sensibilita-v1/replay-H/ic-plate.json", "e205be51911ba9d4ea5a8132c0ec2dc2133f5049049e02da0f0531be75912071"),
    "m8": ("BKL046-Bayer-Gaia-sensibilita-v1/replay-H/m8-pairs.json", "a2d46c85c9695bf71f7402eafea55434040785e66e3bfe42b7297e931f6db0bb"),
}
METHODS = ("drop1", "drop07", "bilinearByParity")
SEED = 46034
BOOTSTRAPS = 4096


def load_inputs(root):
    results = {}
    for key, (name, pin) in INPUTS.items():
        raw = (root / name).read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError(f"Frozen source differs: {name}")
        results[key] = json.loads(raw)
    return results


def evaluate_field(np, rows, optical, positions, models, counts):
    catalog = {row["sourceId"]: row for row in optical["perStar"]}
    astrometry = {row["rawId"]: row for row in positions}
    ids = {row["sourceId"] for row in rows}
    if len(ids) != len(rows) or len(ids) != len(optical["perStar"]) or ids != set(catalog):
        raise ValueError("Frozen cohort differs")
    for row in rows:
        if (row["fit"] != catalog[row["sourceId"]]["fit"]
                or row["sourceId"] != astrometry[row["rawId"]]["sourceId"]):
            raise ValueError("Frozen cohort identity or role differs")

    fit = np.array([row["fit"] for row in rows], dtype=bool)
    if (int(fit.sum()), int((~fit).sum())) != counts:
        raise ValueError("Unexpected split")
    observed = np.array([row["instrumentalBminusR6"] for row in rows])
    tiles = [json.dumps(astrometry[row["rawId"]]["tile"]) for row in rows if row["fit"]]
    regions = sorted(set(tiles))
    if len(regions) < 2:
        raise ValueError("Training cohort has fewer than two regions")
    region_masks = {region: np.array([tile != region for tile in tiles]) for region in regions}
    bootstrap = np.random.default_rng(SEED).integers(counts[0], size=(BOOTSTRAPS, counts[0]))
    results = {}

    for model in models:
        colors = np.array([catalog[row["sourceId"]]["colors"][model] for row in rows])
        methods = {}
        for i, method in enumerate(METHODS):
            train = observed[fit, i] - colors[fit, None]
            test = observed[~fit, i]
            test_colors = colors[~fit]
            zero = np.median(train[:, 0])

            def p90(offsets):
                prediction = test_colors[None, :, None] + np.atleast_1d(offsets)[:, None, None]
                return np.quantile(abs(test[None, :, :] - prediction), .9, axis=1)

            baseline = p90(zero)[0]
            ref = optical["metrics"][method][model]
            np.testing.assert_allclose(zero, ref["offsetCalibrationA"], rtol=0, atol=1e-14)
            np.testing.assert_allclose(baseline, ref["p90Abs"], rtol=0, atol=1e-14)
            single = np.array([np.median(np.delete(train[:, 0], j)) for j in range(len(train))])
            regional = np.array([np.median(train[mask, 0]) for mask in region_masks.values()])
            boot = np.median(train[bootstrap, 0], axis=1)
            zero_b = np.median(train[:, 1])

            def summarize(offsets, quantiles):
                return {
                    "zeroShiftMag": np.quantile(offsets - zero, quantiles).tolist(),
                    "heldOutP90Mag": np.quantile(p90(offsets), quantiles, axis=0).tolist(),
                }

            methods[method] = {
                "baselineZeroAMag": float(zero),
                "baselineHeldOutP90Mag": baseline.tolist(),
                "leaveOneTrainingStarMinMax": summarize(single, [0, 1]),
                "leaveOneTrainingRegionMinMax": summarize(regional, [0, 1]),
                "trainingBootstrapP05P50P95": summarize(boot, [.05, .5, .95]),
                "trainingCalibrationBZeroShiftMag": float(zero_b - zero),
                "trainingCalibrationBHeldOutP90Mag": p90(zero_b)[0].tolist(),
            }
        results[model] = methods
    return {"trainingStars": counts[0], "heldOutStars": counts[1],
            "trainingRegionsWithStarCount": {tile: tiles.count(tile) for tile in regions},
            "models": results}


def main():
    parser = argparse.ArgumentParser()
    for name in ("sources", "packages", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np

    data = load_inputs(args.sources)
    cases = {
        "IC1805": (data["ic"]["associations"]["pairs"], ("stockCanon400to720",), (13, 9)),
        "M8M20": (data["m8"]["pairs"], ("pixSony_UVIR_LPro", "sirilIMX571_LPro"), (20, 19)),
    }
    results = {
        "schema": "BKL046_BAYER_XP_TRAINING_ZERO_SENSITIVITY_V1",
        "inputs": INPUTS,
        "baselineReproduced": True,
        "testCohortsFixed": True,
        "bootstrapUnit": "training star, conditional on fixed images and reference curves",
        "seed": SEED,
        "bootstrapDraws": BOOTSTRAPS,
        "calibrationOrder": ["A", "B"],
        "fields": {
            field: evaluate_field(np, data["xp"][field]["rows"], data["optical"]["fields"][field],
                                  positions, models, counts)
            for field, (positions, models, counts) in cases.items()
        },
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as output:
        json.dump(results, output, indent=2, allow_nan=False)
        output.write("\n")


if __name__ == "__main__":
    main()
