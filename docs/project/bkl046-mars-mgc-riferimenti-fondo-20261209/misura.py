"""Compare independent background estimators on fixed Orion injections."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import zlib

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates


ROOT = Path(__file__).resolve().parent
EVALUATOR = ROOT.parent / "BKL046-MARS-MGC-Differenziale-Bitstream-20261209/valuta.py"
ENCODER = ROOT.parent / "BKL046-MARS-MGC-XISF-Zlib-20261209/collauda.py"
PINS = {
    ROOT / "PROTOCOLLO.md": "a39b099f93f441f171e287f85bb4077779aa37064bde6e7a5705c8ff57372e4a",
    EVALUATOR: "a9c9e127c6db5ac9a436b87d03a90992c6e1fdb7c72fa8de64d0d03b65350d6e",
    ENCODER: "bc78c0055d4d195e5f8c50a54c343403b49ec252779d96d554134867325fba8a",
}


def tiles(image):
    borders = [np.linspace(0, extent, int(round(extent/64))+1, dtype=int) for extent in image.shape]
    ys, xs = borders
    medians = np.array([[np.median(image[top:bottom, left:right]) for left, right in zip(xs[:-1], xs[1:])]
                        for top, bottom in zip(ys[:-1], ys[1:])])
    return medians, [(edge[1:]+edge[:-1]-1)/2 for edge in borders]


def basis(x, y, degree):
    degrees = [(0, 0), (1, 0), (0, 1)] if degree == 1 else [(0, 0), (1, 0), (0, 1), (2, 0), (1, 1), (0, 2)]
    return np.column_stack([(x**p*y**q).ravel() for p, q in degrees]), degrees


def polynomial(statistics, axes, shape, degree):
    y, x = [2*coord/(size-1)-1 for coord, size in zip(axes, shape, strict=True)]
    xx, yy = np.meshgrid(x, y)
    design, degrees = basis(xx, yy, degree)
    response = statistics.ravel()
    keep = np.ones(response.size, dtype=bool)
    for iteration in range(4):
        coeffs, _, rank, _ = np.linalg.lstsq(design[keep], response[keep], rcond=None)
        if rank != design.shape[1]:
            raise ValueError("Rank-deficient background estimator")
        if iteration == 3:
            break
        residual = response-design @ coeffs
        center = np.median(residual[keep])
        scale = np.median(np.abs(residual[keep]-center))*1.4826022185
        if scale == 0:
            break
        keep &= np.abs(residual-center) <= 4*scale
    yy, xx = np.ogrid[-1:1:complex(shape[0]), -1:1:complex(shape[1])]
    image = np.zeros(shape)
    for c, (p, q) in zip(coeffs, degrees, strict=True):
        image += c*xx**p*yy**q
    return image


def smooth(statistics, axes, shape, sigma):
    filtered = gaussian_filter(statistics, sigma/64, mode="nearest")
    y, x = [np.interp(np.arange(size), positions, np.arange(len(positions)))
            for positions, size in zip(axes, shape, strict=True)]
    xx, yy = np.meshgrid(x, y)
    return map_coordinates(filtered, [yy, xx], order=1, mode="nearest")


def main(output, archive, decoder):
    for path, digest in PINS.items():
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Fixed reference differs: {path.name}")
    sys.path.insert(0, str(ENCODER.parent))
    encode = runpy.run_path(str(ENCODER))["build"]
    evaluator = runpy.run_path(str(EVALUATOR))
    experiment = evaluator["build"](archive, decoder)
    fixed_tiles = {arm: tiles(frame) for arm, frame in experiment.inputs.items()}
    estimates = {
        "plane": lambda grid, axes: polynomial(grid, axes, experiment.dimensions, 1),
        "quadratic": lambda grid, axes: polynomial(grid, axes, experiment.dimensions, 2),
        "smooth128": lambda grid, axes: smooth(grid, axes, experiment.dimensions, 128),
        "smooth512": lambda grid, axes: smooth(grid, axes, experiment.dimensions, 512),
    }

    def serialize(plane):
        data = plane.astype("<f4").tobytes()
        return encode(experiment.header, zlib.compress(data, 1), "Float32", "little",
                      f"zlib:{len(data)}", checksum="fill")

    results = {}
    for label, estimate in estimates.items():
        models = {arm: serialize(estimate(grid, axes)) for arm, (grid, axes) in fixed_tiles.items()}
        pins = {arm: sha256(value).hexdigest() for arm, value in models.items()}
        results[label] = experiment.evaluate(models, pins)
    report = {"results": results, "protocolSha256": PINS[ROOT / "PROTOCOLLO.md"],
              "inputManifestSha256": "052d7a2a54a21192ad39914932580b22ee7863e4544b58707e3ee12a4fee548f",
              "modelsAreOfflineEstimators": True, "nativeExecutions": 0, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
