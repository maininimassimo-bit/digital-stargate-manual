"""Learn phase coefficients on one Canon 40D time block and test on the other."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import numpy as np


SOURCE = "BKL046-M42-Fase-CFA-Notte-Diversa-20261209"


def double_center(values):
    return values - values.mean(axis=0, keepdims=True) - values.mean(axis=1, keepdims=True) + values.mean(axis=(0, 1))


def errors(colors, design, coefficients, train):
    residual = colors - design @ coefficients
    centered = residual - residual.mean(axis=0, keepdims=True)
    offset = centered[:, train].mean(axis=1, keepdims=True)
    return centered[:, ~train] - offset


def assess(colors, phases, train, canon6d, source, target):
    matrix = double_center(phases[source][:, train, :]).reshape(-1, 4)
    signal = double_center(colors[source][:, train]).ravel()
    local, _, rank, singular = np.linalg.lstsq(matrix, signal, rcond=None)
    if rank != 4 or not np.isfinite(local).all():
        raise ValueError("Phase design has inadequate rank")
    names = ("nominal", "canon6d", "canon40dPreviousBlock")
    coefficients = (np.zeros(4), canon6d, local)
    residuals = [errors(colors[target], phases[target], candidate, train) for candidate in coefficients]
    per_star = [np.mean(r**2, axis=0) for r in residuals]
    draws = np.random.default_rng(515832).integers(len(per_star[0]), size=(4096, len(per_star[0])))
    paired = {}
    for name, loss in zip(names[1:], per_star[1:], strict=True):
        delta = loss - per_star[0]
        paired[name] = {"meanSquaredDeltaMag2": float(delta.mean()),
                        "starBootstrap95Mag2": np.quantile(delta[draws].mean(axis=1), [.025, .975]).tolist()}
    return {"rmsMag": {name: float(np.sqrt(loss.mean())) for name, loss in zip(names, per_star, strict=True)},
            "paired": paired, "coefficientsMag": local.tolist(), "designRank": int(rank),
            "designCondition": float(singular[0] / singular[-1])}


def main(workspace, originals, vc):
    path = workspace / SOURCE / "verifica.py"
    if sha256(path.read_bytes()).hexdigest() != "e8d18dab2d5d3e527c6d9dd10bb2f9b75147cc545368d8954867b538faf23a87":
        raise ValueError("Prior replay differs")
    prior = runpy.run_path(str(path))
    old = json.loads(prior["checked"](workspace / SOURCE / "riscontro.json",
                    "0db8ded90ad29bde247cc010e17d3d40a1adcc39d4c1e986478c9070b0b2b09b"))
    m51 = json.loads(prior["checked"](workspace / "BKL046-M51-Parita-Sottopixel-20261209/riscontro.json",
                    "dfbaf6753a915f71ebbad1228c544cca43836870c3ed8898a21cbc4a7c3be708"))
    colors, positions, train, statuses = prior["replay"](workspace, originals, vc)
    canon6d = np.asarray(m51["heldOutPhaseModel"]["coefficientsMag"])
    if (colors.shape != (16, 44) or positions.shape != (16, 44, 2)
            or not np.isfinite(colors).all() or int(train.sum()) != 20
            or statuses != old["measurementStatuses"]
            or prior["study"](colors, positions, train, canon6d) != old["phaseTransfer"]):
        raise ValueError("Original result did not reproduce")
    phases = np.concatenate((np.sin(np.pi * positions), np.cos(np.pi * positions)), axis=-1)
    first, last = slice(0, 8), slice(8, 16)
    return {"schema": "BKL046_M42_CFA_WITHIN_NIGHT_PHASE_TRANSFER_V1", "baselineReproduced": True,
            "camera": "Canon EOS 40D", "nights": 1, "raws": 16, "trainingStars": 20, "heldOutStars": 24,
            "directions": {"firstToLast": assess(colors, phases, train, canon6d, first, last),
                           "lastToFirst": assess(colors, phases, train, canon6d, last, first)},
            "nativeExecutions": 0, "scientificClosure": False}


if __name__ == "__main__":
    print(json.dumps(main(*map(Path, sys.argv[1:])), sort_keys=True, allow_nan=False))