"""Measure cross-exposure covariance transfer on frozen blank M51 apertures."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

import numpy as np


WORKSPACE = Path(__file__).resolve().parents[1]
PARENT = WORKSPACE / "BKL046-M51-Rumore-Covarianza-Quadranti-20261209"


def interval(centers, scores, shape, step, seed, mad):
    h, w = shape
    x = np.rint(np.linspace(.1*w, .9*w, 21)).astype(int)
    y = np.rint(np.linspace(.1*h, .9*h, 15)).astype(int)
    gx, gy = np.searchsorted(x, centers[:, 0]), np.searchsorted(y, centers[:, 1])
    if not (np.array_equal(x[gx], centers[:, 0]) and np.array_equal(y[gy], centers[:, 1])):
        raise ValueError("Frozen grid differs")
    cells = np.column_stack((gx//step, gy//step))
    _, inverse = np.unique(cells, axis=0, return_inverse=True)
    groups = [np.flatnonzero(inverse == i) for i in range(inverse.max()+1)]
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(2048):
        sample = np.concatenate([groups[i] for i in rng.integers(len(groups), size=len(groups))])
        spread = mad(scores[sample])
        if (spread <= 0).any():
            raise ValueError("Undefined bootstrap dispersion")
        distance = np.abs(np.log(spread))
        values.append(distance[1] - distance[0])
    return {"blocks": len(groups), "quantile025_50_975": np.quantile(values, [.025, .5, .975]).tolist()}


def predicted(correlation, sigma):
    variance = np.einsum("ni,ij,nj->n", sigma, correlation, sigma)
    if not np.all(np.isfinite(variance) & (variance > 0)):
        raise ValueError("Nonpositive stack variance")
    return np.sqrt(variance) / 3


def main():
    source = PARENT / "verifica.py"
    if sha256(source.read_bytes()).hexdigest() != "6d291cf7404d9543d9c1d0f9b30c695bc5bcfcf7d7ce951e4e134397bb7547b5":
        raise ValueError("Frozen quadrant verifier differs")
    model = runpy.run_path(str(source))
    old = model["load"](PARENT / "riscontro.json", "45265c550d483ce288ed6d93f9c67406f30f3291c27c127a2931868d73beb19f")
    names = ("BKL046-M51-covarianza-fondo-RAW-20261203", "BKL046-M51-fondo-mediano-20261203",
             "BKL046-M51-copertura-intero-campo-20261203")
    blank, median, geom = (model["load"](WORKSPACE / name / "riscontro.json", pin)
                           for name, pin in zip(names, model["PINS"], strict=True))
    shape = geom["shapeYX"]
    h, w = shape
    np.testing.assert_allclose(predicted(np.eye(3), np.ones((1, 3))), np.sqrt(1/3))
    np.testing.assert_allclose(predicted(np.full((3, 3), .25) + .75 * np.eye(3), np.ones((1, 3))), np.sqrt(.5))
    channels = {}
    for index, name in enumerate(("red", "blue")):
        rows = blank["methods"][name]["probeCentersAndFrameFluxVariances"]
        centers, data = (np.array(sequence) for sequence in zip(*rows, strict=True))
        empirical = median["results"][name]["empiricalProbeFluxesInAnalyticMeanStdUnits"]
        folds, _ = model["field_folds"](centers, data, empirical, shape)
        if folds != old["channels"][name]["folds"]:
            raise ValueError("Archived quadrant comparison differs")
        partitions = (centers[:, 0] >= w/2).astype(int) + 2*(centers[:, 1] >= h/2).astype(int)
        flux = data[:, :, 0]
        sigma = np.sqrt(data[:, :, 1])
        normalized = flux / sigma
        baseline = predicted(np.eye(3), sigma)
        output = []
        for quad in range(4):
            holdout = partitions == quad
            matrix = np.corrcoef(normalized[~holdout], rowvar=False)
            local = predicted(matrix, sigma[holdout])
            measured = flux[holdout].mean(axis=1)
            z = np.column_stack((measured / baseline[holdout], measured / local))
            independent, corrected = map(model["score"], z.T)
            if any(not np.isclose(independent[key], folds[quad]["raw"]["localCovariance"][key], atol=2e-13, rtol=0)
                   for key in independent):
                raise ValueError("Independent exposure model changed")
            output.append({"quadrant": quad, "holdoutCount": int(holdout.sum()),
                           "trainCrossPoseCorrelation": matrix[np.triu_indices(3, 1)].tolist(),
                           "testCrossPoseCorrelation": np.corrcoef(normalized[holdout], rowvar=False)[np.triu_indices(3, 1)].tolist(),
                           "independent": independent, "spatialTransfer": corrected,
                           "medianPredictedSigmaRatio": float(np.median(local / baseline[holdout])),
                           "pairedSpatialBlockBootstrap": {str(step): interval(centers[holdout], z, shape, step,
                                      12501+100*index+10*quad+step, model["mad"]) for step in (2, 3)}})
        channels[name] = output
    return {"schema": "BKL046_M51_CROSS_EXPOSURE_BLANK_APERTURE_COVARIANCE_V1",
            "previousQuadrantsReproduced": True, "channels": channels, "exposures": 3,
            "observingSeries": 1, "independentNightReplication": False,
            "nativeExecutions": 0, "scientificClosure": False}


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, allow_nan=False))