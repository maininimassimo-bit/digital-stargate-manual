"""Reproduce the six S12 dome flats and evaluate leave-one-night transfer."""

import argparse
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import itertools
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
DRIVER_SHA = "412da1511e48bb6d86904318f466432c185f41c96984ecbe444fe1c1fd0de5dd"
PLAN_SHA = "e865060b35fb3b760f7c1ae86308e9bd3498539f59ddade6e49fe6a88b826172"
PRIOR_SHA = "20de9778ffdd57eb21e1fb70b1a9fb39d47f3c6dd4d648247dfb4961e98a9d5b"
PROTOCOL_SHA = "bba0ab94b8c22aa165fc813a033e293d44ca43de09b6c732253390af0805de50"


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Fixed data differ: {path.name}")
    return raw


def evaluate(folder):
    pinned(ROOT / "PROTOCOLLO.md", PROTOCOL_SHA)
    driver = folder / "verifica.py"
    pinned(driver, DRIVER_SHA)
    pinned(folder / "protocollo-misura.json", PLAN_SHA)
    previous = json.loads(pinned(folder / "riscontro.json", PRIOR_SHA))
    with redirect_stdout(StringIO()) as capture:
        scope = runpy.run_path(str(driver))
    if json.loads(capture.getvalue()) != previous:
        raise ValueError("Frozen dome-flat comparison did not reproduce")
    np = scope["np"]
    groups = scope["groups"]
    labels = sorted(groups)
    levels = [[row for row in previous["levels"] if row["window"] == night] for night in labels]
    maps = np.stack([image for night in labels for image in groups[night]])
    if maps.shape != (6, 256, 128) or len(labels) != 3 or any(len(rows) != 2 for rows in levels):
        raise ValueError("Unexpected frame roster")
    exposures = [item["archiveMd5"] for night in levels for item in night]
    night_index = np.repeat(np.arange(len(labels)), 2)

    def design(illumination):
        scaled = illumination / illumination.mean()
        matrix = np.column_stack((np.ones(len(scaled)), scaled))
        if np.linalg.matrix_rank(matrix) != 2:
            raise ValueError("Real data do not identify both model columns")
        inverse = np.linalg.pinv(matrix)
        return scaled, inverse, {
            "illuminationAdu": [float(x) for x in illumination],
            "contrastFractionOfMean": float(np.ptp(scaled)),
            "conditionNumber": float(np.linalg.cond(matrix)),
            "worstCaseCoefficientAduPerAduOfFrameError": {
                "additive": float(np.abs(inverse[0]).sum()),
                "multiplicativeAtTrainingMean": float(np.abs(inverse[1]).sum()),
            },
        }

    results = {}
    for amplifier, columns in (("B", slice(0, 64)), ("A", slice(64, 128))):
        index = 0 if amplifier == "B" else 1
        illumination = np.array([item["centralAduBThenA"][index] for night in levels for item in night])
        center = scope["center"][:, columns]
        frame_maps = maps[:, :, columns]
        common = center & np.all(np.isfinite(frame_maps), axis=0)
        coverage = float(common.sum() / center.sum())
        if coverage < 0.8:
            raise ValueError("Insufficient held common support")
        # Model only spatial variation around each frame's central level.
        signals = (frame_maps[:, common] - 1) * illumination[:, None]
        _, _, combined = design(illumination)
        per_night = {label: design(illumination[night_index == i])[2] for i, label in enumerate(labels)}
        held_out = []
        additive_maps = []
        for i, label in enumerate(labels):
            training = night_index != i
            test = ~training
            x, inverse, fit = design(illumination[training])
            additive, gain = inverse @ signals[training]
            additive_maps.append(additive)
            gain_only = x @ signals[training] / (x @ x)
            test_x = illumination[test, None] / illumination[training].mean()
            predictions = {"constant": np.zeros_like(signals[test]), "gainOnly": test_x * gain_only,
                           "additiveAndGain": additive + test_x * gain}
            metrics = {model: np.quantile(
                np.abs(values - signals[test]) / illumination[test, None], 0.95, axis=1
            ) for model, values in predictions.items()}
            held_out.append({"night": label, "trainingDesign": fit, "heldOutAdu": illumination[test].tolist(),
                             "archiveMd5": list(itertools.compress(exposures, test)),
                             "p95AbsoluteFractionByExposure": {k: v.tolist() for k, v in metrics.items()}})
        pairwise = [{"excludedNights": [labels[i], labels[j]],
                     "rmsAdditiveChangeAdu": float(np.sqrt(np.mean((additive_maps[i] - additive_maps[j]) ** 2)))}
                    for i, j in itertools.combinations(range(len(labels)), 2)]
        results[amplifier] = {"centralBlocks": int(common.sum()), "commonCoverage": coverage, "allSix": combined,
                              "sameNight": per_night, "heldOut": held_out, "additiveAcrossFits": pairwise}
    return {"schema": "BKL046_DECAM_S12_REAL_ILLUMINATION_TRANSFER_V1", "protocolSha256": PROTOCOL_SHA,
            "predecessorSha256": PRIOR_SHA, "priorComparisonReproduced": True, "observedFrames": 6,
            "observedNights": 3, "amplifiers": results, "nativeExecutions": 0, "scientificClosure": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predecessor", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    report = evaluate(args.predecessor)
    with args.report.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
