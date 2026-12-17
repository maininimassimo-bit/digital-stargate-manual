import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


PIN = "445d2a6d52a25dd930c8513f359b87f2c5fb6b4f15ac004ba2d26fe591713612"


def interpolation(np, points, parity, width):
    lattice = (points-parity)/2
    bases = np.floor(lattice).astype(np.int64)
    frac = lattice-bases
    ids, weights = [], []
    for dy in (0, 1):
        for dx in (0, 1):
            ids.append((bases[:, 1]+dy)*width + bases[:, 0]+dx)
            weights.append((frac[:, 0] if dx else 1-frac[:, 0]) * (frac[:, 1] if dy else 1-frac[:, 1]))
    return np.stack(ids, axis=1), np.stack(weights, axis=1)


def variances(np, ids, weights, aperture):
    # Each original pixel may contribute to many reconstructed samples.
    _, inverse = np.unique(ids, return_inverse=True)
    coefficients = np.bincount(inverse.ravel(), weights=(weights*aperture[:, None]).ravel())
    exact = np.dot(coefficients, coefficients)
    diagonal = np.sum((weights*aperture[:, None])**2)
    return np.array((exact, diagonal))


def controls(np):
    points = np.array([[0., 0.], [1., 0.]])
    ids, weights = interpolation(np, points, 0, 8)
    np.testing.assert_array_equal(weights.sum(axis=1), [1., 1.])
    np.testing.assert_allclose(variances(np, ids, weights, np.array([1., 1.])), [2.5, 1.5])
    np.testing.assert_allclose(variances(np, ids, weights, np.array([1., -1.])), [.5, 1.5])


def sample(np, center, offsets, aperture, matrices, parity, shape):
    height, width = shape
    contributions = []
    for matrix, shift in matrices:
        points = (center+offsets)@matrix + shift
        if (points.min(axis=0) < parity).any() or (points.max(axis=0) > np.array([width, height])-2+parity).any():
            return None
        ids, weights = interpolation(np, points, parity, width//2+1)
        contributions.append(variances(np, ids, weights, aperture))
    return np.sum(contributions, axis=0)/len(contributions)**2


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np

    controls(np)
    raw = (args.sources / "BKL046-M51-copertura-intero-campo-20261203/riscontro.json").read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("Frozen field transformations differ")
    field = json.loads(raw)
    h, w = field["shapeYX"]
    x = np.rint(np.linspace(.1*w, .9*w, 21)).astype(int)
    y = np.rint(np.linspace(.1*h, .9*h, 15)).astype(int)
    centers = np.array([(column, row) for row in y for column in x])
    rows, cols = np.indices((27, 27)) - 13
    distance = np.hypot(rows, cols)
    results = {}
    for name, info in field["results"].items():
        matrices = [(np.array(matrix), np.array(shift)) for matrix, shift in info["frameMatricesAndOffsets"]]
        results[name] = {}
        for radius in (3, 6, 8):
            core = distance <= radius
            ring = (distance >= 9) & (distance <= 13)
            select = core | ring
            offsets = np.column_stack((cols[select], rows[select]))
            aperture = np.where(core[select], 1., -core.sum()/ring.sum())
            np.testing.assert_allclose(aperture.sum(), 0., atol=3e-14)
            by_channel = {}
            for label, parity in (("red", 0), ("blue", 1)):
                combined = [sample(np, center, offsets, aperture, matrices, parity, (h, w)) for center in centers]
                selected = np.array([row for row in combined if row is not None])
                if not len(selected) or (selected <= 0).any():
                    raise ValueError("No valid variance comparison")
                ratio = np.sqrt(selected[:, 0]/selected[:, 1])
                by_channel[label] = {
                    "probesWithFullSupport": len(selected),
                    "p05P50P95ExactToDiagonalStd": np.quantile(ratio, [.05, .5, .95]).tolist(),
                    "maximumExactToDiagonalStd": float(ratio.max()),
                    "medianVariancePerUnitRawVariance": np.median(selected, axis=0).tolist(),
                }
            results[name][str(radius)] = by_channel
    data = {
        "schema": "BKL046_M51_BILINEAR_APERTURE_COVARIANCE_MODEL_V1",
        "fieldCoverageSha256": PIN,
        "gridProbes": len(centers),
        "annulusNativePixels": [9, 13],
        "backgroundEstimator": "arithmetic mean to make the aperture a linear functional",
        "model": "independent equal-variance original samples and independent exposures",
        "threeFramesEqualWeight": True,
        "geometryOnlyNoPixelMask": True,
        "controlsPassed": ["sharedNoiseInSum", "sharedNoiseCancellationInDifference"],
        "results": results,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(data, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
