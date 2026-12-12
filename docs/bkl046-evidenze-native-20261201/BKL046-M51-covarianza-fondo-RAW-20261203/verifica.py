import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


PINS = {
    "geometry": "445d2a6d52a25dd930c8513f359b87f2c5fb6b4f15ac004ba2d26fe591713612",
    "model": "b15a274f7aa64faf750ebb7009595094d2b57518c663b2b659673269f7039761",
    "acquisition": "95e4253dd93eca3ab2b8565bd12fe598967cd0e7fa290011bca8438db73fde36",
    "wheel": "fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562",
}


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen source differs: {path.name}")
    return raw


def load_images(np, sources, vc, shape):
    original = sources / "BKL046-CFA-Whirlpool-EOS6D-v1/originali"
    acquisition = json.loads(pinned(original / "acquisizione.json", PINS["acquisition"]))
    wheel = pinned(sources / "BKL046-M51-fotometria-RAW-20261203/rawpy-0.25.1-cp312-cp312-win_amd64.whl", PINS["wheel"])
    arrays = []
    with TemporaryDirectory(prefix="bkl046-m51-sky-raw-", ignore_cleanup_errors=True) as directory:
        with ZipFile(BytesIO(wheel)) as archive:
            archive.extractall(directory)
        sys.path.insert(0, directory)
        with os.add_dll_directory(str(Path(directory)/"rawpy")), os.add_dll_directory(str(vc)):
            import rawpy
            if rawpy.__version__ != "0.25.1" or rawpy.libraw_version != (0, 21, 4):
                raise ValueError("Unexpected decoder")
            for sample in acquisition["samples"]:
                with rawpy.imread(BytesIO(pinned(original / sample["file"], sample["sha256"]))) as image:
                    if image.raw_image_visible.shape != shape:
                        raise ValueError("Unexpected frame dimensions")
                    np.testing.assert_array_equal(image.raw_colors_visible[:2, :2], [[0, 1], [3, 2]])
                    arrays.append(image.raw_image_visible.copy())
    return arrays


def mad(np, values):
    return 1.4826 * np.median(abs(values-np.median(values)))


def noise(np, plane, image_center, parity):
    cx, cy = (image_center-parity)/2
    x, y = int(np.floor(cx)), int(np.floor(cy))
    if x < 12 or y < 12 or x+13 > plane.shape[1] or y+13 > plane.shape[0]:
        return "GEOMETRIC_MARGIN", None
    patch = plane[y-12:y+13, x-12:x+13].astype(float)
    gy, gx = np.indices(patch.shape)
    radius = np.hypot(gx+x-12-cx, gy+y-12-cy)*2
    # Disjoint from the RAW footprint of the 9–13 pixel background aperture.
    outer = (radius >= 17) & (radius <= 23)
    dx = np.diff(patch, axis=1)[outer[:, :-1] & outer[:, 1:]]
    dy = np.diff(patch, axis=0)[outer[:-1] & outer[1:]]
    sigma = mad(np, np.concatenate((dx, dy))) / np.sqrt(2.)
    if len(dx) < 40 or len(dy) < 40 or not np.isfinite(sigma) or sigma <= 0:
        return "NO_ROBUST_NOISE", None
    if (patch[radius <= 16] > np.median(patch[outer])+12*sigma).any():
        return "BRIGHT_SAMPLE_IN_APERTURE_SUPPORT", None
    return "USED", sigma


def evaluate(np, module, images, transforms, centers, offsets, aperture, parity):
    planes = [np.ascontiguousarray(image[parity::2, parity::2]) for image in images]
    filters, results = {}, []
    for center in centers:
        partial = []
        for plane, (matrix, shift) in zip(planes, transforms, strict=True):
            status, sigma = noise(np, plane, center@matrix+shift, parity)
            if status != "USED":
                break
            ids, weights = module["interpolation"](np, (center+offsets)@matrix+shift, parity, plane.shape[1])
            flux = np.dot(aperture, np.sum(weights*plane.ravel()[ids], axis=1))
            variance = sigma**2 * module["variances"](np, ids, weights, aperture)
            partial.append((flux, *variance, sigma))
        filters[status] = filters.get(status, 0) + 1
        if status == "USED":
            results.append([center.tolist(), np.array(partial).tolist()])

    if len(results) < 100:
        raise ValueError("Too few independently spaced clean probes")
    values = np.asarray([row for _, row in results])
    observed = values[:, :, 0].mean(axis=1)
    predicted = np.sqrt(values[:, :, 1:3].sum(axis=1))/3
    z = observed[:, None]/predicted
    return {
        "statusCounts": filters,
        "medianRawNoiseDnByFrame": np.median(values[:, :, 3], axis=0).tolist(),
        "exactRobustStdOfNormalizedApertures": mad(np, z[:, 0]).item(),
        "diagonalRobustStdOfNormalizedApertures": mad(np, z[:, 1]).item(),
        "exactThenDiagonalP90AbsoluteNormalizedFlux": np.quantile(abs(z), .9, axis=0).tolist(),
        "exactToDiagonalPredictedStdMedian": float(np.median(predicted[:, 0]/predicted[:, 1])),
        "probeCentersAndFrameFluxVariances": results,
    }


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "vc", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np

    geometry = json.loads(pinned(args.sources / "BKL046-M51-copertura-intero-campo-20261203/riscontro.json", PINS["geometry"]))
    module = {"__name__": "frozen_covariance_model"}
    model = args.sources / "BKL046-M51-covarianza-apertura-20261203/verifica.py"
    exec(compile(pinned(model, PINS["model"]), str(model), "exec"), module)
    module["controls"](np)
    shape = tuple(geometry["shapeYX"])
    h, w = shape
    images = load_images(np, args.sources, args.vc, shape)
    x = np.rint(np.linspace(.1*w, .9*w, 21)).astype(int)
    y = np.rint(np.linspace(.1*h, .9*h, 15)).astype(int)
    centers = np.array([(column, row) for row in y for column in x])
    yy, xx = np.indices((27, 27)) - 13
    distance = np.hypot(xx, yy)
    core, ring = distance <= 6, (distance >= 9) & (distance <= 13)
    use = core | ring
    offsets = np.column_stack((xx[use], yy[use]))
    aperture = np.where(core[use], 1., -core.sum()/ring.sum())
    transforms = [(np.array(matrix), np.array(shift))
                  for matrix, shift in geometry["results"]["similarity"]["frameMatricesAndOffsets"]]
    report = {
        "schema": "BKL046_M51_EMPIRICAL_BLANK_APERTURE_VARIANCE_V1",
        "inputPins": PINS,
        "fixedProbePositions": len(centers),
        "brightSampleThresholdSigma": 12,
        "nativeNoiseEstimationAnnulus": [17, 23],
        "testApertureRadiusAndBackgroundAnnulus": [6, 9, 13],
        "methods": {name: evaluate(np, module, images, transforms, centers, offsets, aperture, parity)
                    for name, parity in (("red", 0), ("blue", 1))},
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
