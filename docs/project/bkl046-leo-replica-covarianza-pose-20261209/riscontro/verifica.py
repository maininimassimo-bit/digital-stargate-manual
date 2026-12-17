"""Replicate the frozen blank-aperture covariance experiment on Leo RAWs."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np


WORKSPACE = Path(__file__).resolve().parents[1]


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Frozen source differs: {path.name}")
    return data


def load_images(originals, samples, vc, shape):
    wheel = pinned(WORKSPACE / "BKL046-M51-fotometria-RAW-20261203/rawpy-0.25.1-cp312-cp312-win_amd64.whl",
                   "fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562")
    pinned(vc / "msvcp140.dll", "59d325227321d52b9a523ea401ce6787a5d59f78229a0ff3a6f124e5d3445685")
    images = []
    with TemporaryDirectory(prefix="leo-covariance-", ignore_cleanup_errors=True) as directory:
        with ZipFile(BytesIO(wheel)) as archive:
            archive.extractall(directory)
        sys.path.insert(0, directory)
        try:
            with os.add_dll_directory(str(Path(directory) / "rawpy")), os.add_dll_directory(str(vc)):
                import rawpy
                if rawpy.libraw_version != (0, 21, 4):
                    raise ValueError("Unexpected decoder")
                for row in samples:
                    with rawpy.imread(BytesIO(pinned(originals / row["file"], row["sha256"]))) as camera:
                        np.testing.assert_array_equal(camera.raw_colors_visible[:2, :2], [[0, 1], [3, 2]])
                        if camera.raw_image_visible.shape != shape:
                            raise ValueError("Unexpected RAW geometry")
                        images.append(camera.raw_image_visible.copy())
        finally:
            sys.path.remove(directory)
    return images


def geometry(astrometry, fit):
    frames = [row["gaiaCentroidsNativeXY"] for row in astrometry["frames"]]
    result = [(np.eye(2), np.zeros(2))]
    details = []
    first = frames[0]
    for live, previous in zip(frames[1:], astrometry["relativeToFirst"], strict=True):
        train = sorted(first["train"].keys() & live["train"].keys(), key=int)
        test = sorted(first["test"].keys() & live["test"].keys(), key=int)
        if len(train) != previous["training"] or len(test) != previous["heldout"] or set(train) & set(test):
            raise ValueError("Astrometric partition differs")
        matrix, offset = fit(np.asarray([first["train"][i] for i in train]),
                             np.asarray([live["train"][i] for i in train]))
        error = np.asarray([first["test"][i] for i in test]) @ matrix + offset - np.asarray([live["test"][i] for i in test])
        p90 = float(np.quantile(np.linalg.norm(error, axis=1), .9))
        if not np.isclose(p90, previous["heldoutP90NativePx"]["similarity"], rtol=0, atol=1e-8):
            raise ValueError(f"Astrometric similarity residual differs: {p90}, {previous['heldoutP90NativePx']['similarity']}")
        result.append((matrix, offset))
        details.append({"train": len(train), "holdout": len(test), "p90NativePixels": p90,
                        "matrix": matrix.tolist(), "offset": offset.tolist()})
    return result, details


def main(originals, vc):
    receipt = json.loads(pinned(originals / "acquisizione.json",
                         "692c16c9ef34b6b114e0b1f2bb763ec276d76758e0d03da674e4bace48f3292e"))
    astrometry = json.loads(pinned(WORKSPACE / "BKL046-Leo-Gaia-20261203/riscontro.json",
                            "91015d01fe823bce12ecbbbf678248abec44eef0394e547625197e8a6f3db195"))
    sample = receipt["samples"]
    if len(sample) != 3 or [row["sha256"] for row in sample] != [row["sha256"] for row in astrometry["frames"]]:
        raise ValueError("Plate and RAW identities differ")
    pins = {
        "raw": ("BKL046-M51-covarianza-fondo-RAW-20261203", "1297edd6c01b25a049c4c515061fb38ee766475e9a71160aabcbc920a31b7be0"),
        "model": ("BKL046-M51-covarianza-apertura-20261203", "b15a274f7aa64faf750ebb7009595094d2b57518c663b2b659673269f7039761"),
        "registration": ("BKL046-M51-registrazione-comune-20261203", "5ac6924656d1476deb3ecdbd0450dd907bf31f2aa420aae121f180cd195d8436"),
        "transfer": ("BKL046-M51-Rumore-Dipendenza-Pose-20261209", "d29d9c0499c22ee159e70d3ee0d5e107679a99de8dca02814c0a4b2a49ac90d2"),
        "score": ("BKL046-M51-Rumore-Covarianza-Quadranti-20261209", "6d291cf7404d9543d9c1d0f9b30c695bc5bcfcf7d7ce951e4e134397bb7547b5"),
    }
    modules = {}
    for key, (directory, pin) in pins.items():
        path = WORKSPACE / directory / "verifica.py"
        pinned(path, pin)
        modules[key] = runpy.run_path(str(path))
    old = json.loads(pinned(WORKSPACE / pins["transfer"][0] / "riscontro.json",
                            "2d64629d739b95cf080e52c439f020bc514e21565a6ad27822e51f8421cb0eae"))
    transfers, align = geometry(astrometry, lambda x, y: modules["registration"]["fit_transform"](np, x, y, "similarity"))
    shape = (3670, 5496)
    h, w = shape
    images = load_images(originals, sample, vc, shape)
    x = np.rint(np.linspace(.1*w, .9*w, 21)).astype(int)
    y = np.rint(np.linspace(.1*h, .9*h, 15)).astype(int)
    centers = np.array([(column, row) for row in y for column in x])
    yy, xx = np.indices((27, 27)) - 13
    radius = np.hypot(xx, yy)
    core, ring = radius <= 6, (radius >= 9) & (radius <= 13)
    include = core | ring
    offsets = np.column_stack((xx[include], yy[include]))
    aperture = np.where(core[include], 1., -core.sum()/ring.sum())
    summary = {}
    for index, (channel, parity) in enumerate((("red", 0), ("blue", 1))):
        probes = modules["raw"]["evaluate"](np, modules["model"], images, transfers, centers, offsets, aperture, parity)
        coordinates, data = (np.array(seq) for seq in zip(*probes["probeCentersAndFrameFluxVariances"], strict=True))
        flux = data[:, :, 0]
        sigma = np.sqrt(data[:, :, 1])
        normalized = flux / sigma
        quadrants = (coordinates[:, 0] >= w/2).astype(int) + 2*(coordinates[:, 1] >= h/2).astype(int)
        cases = []
        scoring = modules["score"]
        transfer = modules["transfer"]
        for quad in range(4):
            test = quadrants == quad
            if int(test.sum()) < 40:
                raise ValueError("Sparse held-out quadrant")
            training = np.corrcoef(normalized[~test], rowvar=False)
            a, b, c = old["channels"][channel][quad]["trainCrossPoseCorrelation"]
            imported = np.array([[1., a, b], [a, 1., c], [b, c, 1.]])
            matrices = (np.eye(3), training, imported)
            error = flux[test].mean(axis=1)
            scores = np.column_stack([error / transfer["predicted"](m, sigma[test]) for m in matrices])
            names = ("independentExposures", "fromOtherLeoQuadrants", "fromM51")
            cases.append({"quadrant": quad, "holdout": int(test.sum()),
                "metrics": {name: scoring["score"](z) for name, z in zip(names, scores.T, strict=True)},
                "localTrainingCorrelation": training[np.triu_indices(3, 1)].tolist(),
                "bootstrap": {name: {str(step): transfer["interval"](coordinates[test], scores[:, [0, k]],
                    shape, step, 25119+100*index+10*quad+step, scoring["mad"]) for step in (2, 3)}
                    for k, name in enumerate(names[1:], 1)}})
        summary[channel] = {"probes": len(data), "exclusions": probes["statusCounts"], "quadrants": cases}
    return {"schema": "BKL046_LEO_BLANK_APERTURE_CROSS_EXPOSURE_TRANSFER_V1", "astrometryReproduced": True,
            "alignment": align, "channels": summary, "rawExposures": 3, "differentFieldFromM51": True,
            "sameNightAsM51": True, "nativeExecutions": 0, "scientificClosure": False}


if __name__ == "__main__":
    print(json.dumps(main(*map(Path, sys.argv[1:])), sort_keys=True, allow_nan=False))