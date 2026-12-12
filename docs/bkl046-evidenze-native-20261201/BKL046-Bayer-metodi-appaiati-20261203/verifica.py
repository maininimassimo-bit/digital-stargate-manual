import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


PREVIOUS = "BKL046-Bayer-zero-cromatico-20261203"
PINS = {
    "verifica.py": "8186cfa5451ca4ac183f768123d9299e11bdebc013e95c8e88924c3e0a3cb81e",
    "riscontro.json": "e4a0c115a65d45b54e1fdfe596d5aae02de3ad2dae892299d7b197621106a915",
}


def paired_results(np, delta_p90):
    tolerance = 1e-12
    return {
        "bootstrapMedianDeltaP90Mag": np.median(delta_p90, axis=0).tolist(),
        "bootstrapP05P95DeltaP90Mag": np.quantile(delta_p90, [.05, .95], axis=0).tolist(),
        "drawsBilinearLowerP90": (delta_p90 < -tolerance).sum(axis=0).tolist(),
        "drawsBothCalibrationsBilinearLowerP90": int((delta_p90 < -tolerance).all(axis=1).sum()),
        "drawsTiedP90": (abs(delta_p90) <= tolerance).sum(axis=0).tolist(),
    }


def evaluate_field(np, data, field, model, method_order, regions, baseline, draws, seed):
    rows = data["xp"][field]["rows"]
    catalog = {row["sourceId"]: row for row in data["optical"]["fields"][field]["perStar"]}
    fit = np.array([row["fit"] for row in rows], dtype=bool)
    obs = np.array([row["instrumentalBminusR6"] for row in rows], dtype=float)
    predicted = np.array([catalog[row["sourceId"]]["colors"][model] for row in rows])
    train = obs[fit, :, 0] - predicted[fit, None]
    draw_indices = np.random.default_rng(seed).integers(len(train), size=(draws, len(train)))
    train_zero = np.median(train, axis=0)
    zeros_bootstrap = np.median(train[draw_indices], axis=1)
    region_masks = {region: np.array([tile != region for tile in regions]) for region in sorted(set(regions))}
    zeros_regions = np.array([np.median(train[mask], axis=0) for mask in region_masks.values()])

    def errors(zeros):
        prediction = predicted[~fit][None, :, None, None] + zeros[:, None, :, None]
        return abs(obs[~fit][None] - prediction)

    baseline_errors = errors(train_zero[None])
    bootstrap_errors = errors(zeros_bootstrap)
    region_errors = errors(zeros_regions)

    def p90(err):
        return np.quantile(err, .9, axis=1)

    for i, method in enumerate(method_order):
        previous = baseline["models"][model][method]
        np.testing.assert_allclose(p90(baseline_errors)[0, i], previous["baselineHeldOutP90Mag"], atol=1e-14, rtol=0)
        np.testing.assert_allclose(np.quantile(p90(bootstrap_errors)[:, i], [.05, .5, .95], axis=0),
                                   previous["trainingBootstrapP05P50P95"]["heldOutP90Mag"], atol=1e-14, rtol=0)

    method_i = method_order.index("bilinearByParity")
    bootstrap_p90 = p90(bootstrap_errors)
    results = {}
    for i, method in enumerate(method_order):
        if i == method_i:
            continue
        comparison = paired_results(np, bootstrap_p90[:, method_i] - bootstrap_p90[:, i])
        delta_baseline = baseline_errors[:, :, method_i] - baseline_errors[:, :, i]
        delta_regions = p90(region_errors[:, :, method_i]) - p90(region_errors[:, :, i])
        comparison.update({
            "baselineDeltaP90Mag": (p90(baseline_errors)[0, method_i] - p90(baseline_errors)[0, i]).tolist(),
            "baselineHeldOutStarsBilinearLowerAbsoluteError": (delta_baseline[0] < -1e-12).sum(axis=0).tolist(),
            "regionOmissionDeltaP90Mag": dict(zip(region_masks, delta_regions.tolist(), strict=True)),
        })
        results[method] = comparison
    return results


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np

    previous = args.sources / PREVIOUS
    frozen = {}
    for name, pin in PINS.items():
        frozen[name] = (previous / name).read_bytes()
        if sha256(frozen[name]).hexdigest() != pin:
            raise ValueError(f"Frozen predecessor differs: {name}")
    baseline = json.loads(frozen["riscontro.json"])
    module = {"__name__": "frozen_zero_reference"}
    exec(compile(frozen["verifica.py"], str(previous / "verifica.py"), "exec"), module)
    data = module["load_inputs"](args.sources)
    positions = {"IC1805": data["ic"]["associations"]["pairs"], "M8M20": data["m8"]["pairs"]}
    fields = {}
    for field, info in baseline["fields"].items():
        tiles = {row["rawId"]: json.dumps(row["tile"]) for row in positions[field]}
        regions = [tiles[row["rawId"]] for row in data["xp"][field]["rows"] if row["fit"]]
        fields[field] = {
            "heldOutStars": info["heldOutStars"],
            "models": {
                model: evaluate_field(np, data, field, model, module["METHODS"], regions, info,
                                      baseline["bootstrapDraws"], baseline["seed"])
                for model in info["models"]
            },
        }
    result = {
        "schema": "BKL046_BAYER_XP_PAIRED_RECONSTRUCTION_V1",
        "previousEvidencePins": PINS,
        "difference": "bilinearByParity minus comparison method",
        "calibrationOrder": ["A", "B"],
        "fixedHeldOutStars": True,
        "sharedTrainingStarDrawsAcrossMethods": baseline["bootstrapDraws"],
        "fields": fields,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
