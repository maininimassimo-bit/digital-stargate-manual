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
    "acquisition": "19c617a96c12f065bad512b04c8a7c3da2a1d07d6c9c24403735cbce10a1e4cc",
    "smoothFlatProgram": "ac6a2a185950977c4f7b5ace8449266df21808d5a83dedba898ac5f14d01d23f",
    "wheel": "fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562",
}
SIZE = 32


def pinned(path, key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PINS[key]:
        raise ValueError(f"Frozen source differs: {path.name}")
    return raw


def read_camera(np, sources, vc, scope):
    root = sources / "BKL046-M51-flat-bias-20261203/originali"
    manifest = json.loads(pinned(root / "acquisizione.json", "acquisition"))
    wheel = pinned(sources / "BKL046-M51-fotometria-RAW-20261203/rawpy-0.25.1-cp312-cp312-win_amd64.whl", "wheel")
    biases = [[], []]
    responded = [[], []]
    with TemporaryDirectory(prefix="bkl046-m51-pixel-flat-", ignore_cleanup_errors=True) as directory:
        with ZipFile(BytesIO(wheel)) as archive:
            archive.extractall(directory)
        sys.path.insert(0, directory)
        with os.add_dll_directory(str(Path(directory)/"rawpy")), os.add_dll_directory(str(vc)):
            import rawpy
            if rawpy.__version__ != "0.25.1" or rawpy.libraw_version != (0, 21, 4):
                raise ValueError("Unexpected decoder")
            for entry in sorted(manifest["samples"], key=lambda item: item["name"]):
                raw = (root / entry["name"]).read_bytes()
                if sha256(raw).hexdigest() != entry["sha256"]:
                    raise ValueError("Calibration image differs")
                with rawpy.imread(BytesIO(raw)) as camera:
                    image = camera.raw_image_visible
                    if image.shape != (3670, 5496) or camera.camera_white_level_per_channel != [12507]*4:
                        raise ValueError("Unexpected camera geometry or signal limit")
                    np.testing.assert_array_equal(camera.raw_colors_visible[:2, :2], [[0, 1], [3, 2]])
                    for phase in (0, 1):
                        plane = image[phase::2, phase::2]
                        if entry["name"].startswith("bias"):
                            biases[phase].append(float(np.median(plane)))
                        else:
                            zero = np.median(biases[phase])
                            responded[phase].append((plane.copy(), zero, scope["flat_grid"](np, plane, zero)))
    if any(len(channel) != 3 for channel in responded):
        raise ValueError("Unexpected flat cohort")
    return responded


def measure(np, interpolate, flat_images):
    height, width = flat_images[0][0].shape
    yy, xx = np.indices((SIZE, SIZE))
    tiles = []
    for row, y in enumerate(range(96, height-96-SIZE, 113)):
        for col, x in enumerate(range(96, width-96-SIZE, 113)):
            series, accept = [], np.ones((SIZE, SIZE), dtype=bool)
            for plane, pedestal, smooth in flat_images:
                cropped = plane[y:y+SIZE, x:x+SIZE]
                flux = (cropped-pedestal) / interpolate(np, smooth, x+xx, y+yy)
                relative = flux/np.median(flux)-1.
                accept &= (cropped < 12507) & (abs(relative) < .25)
                series.append(relative)
            if accept.sum() < .99*SIZE*SIZE:
                continue
            design = np.column_stack((xx[accept], yy[accept], np.ones(accept.sum())))
            values = np.column_stack([plane[accept] for plane in series])
            fitted, _, _, _ = np.linalg.lstsq(design, values, rcond=None)
            tiles.append(((row+col)%2 == 0, values - design@fitted))
    return tiles


def evaluate(np, tiles):
    training = np.concatenate([tile for fit, tile in tiles if fit])
    test = np.concatenate([tile for fit, tile in tiles if not fit])
    results = []
    for withheld in range(3):
        other = [i for i in range(3) if i != withheld]
        prediction_fit = training[:, other].mean(axis=1)
        prediction_test = test[:, other].mean(axis=1)
        weight = np.clip(np.dot(prediction_fit, training[:, withheld])/np.dot(prediction_fit, prediction_fit), 0., 1.)
        observed = test[:, withheld]
        residuals = [observed, observed-prediction_test, observed-weight*prediction_test]
        rms = [float(np.sqrt(np.mean(v**2))) for v in residuals]
        results.append({
            "withheldFlat": withheld+1,
            "shrinkageFractionFitOnSeparateTiles": float(weight),
            "heldOutRmsUncorrectedThenFullThenShrinkage": rms,
            "heldOutMseReductionFractionShrinkage": 1-(rms[2]/rms[0])**2,
            "heldOutFractionTilesImprovedShrinkage": float(np.mean([
                np.mean((tile[:, withheld]-weight*tile[:, other].mean(axis=1))**2) < np.mean(tile[:, withheld]**2)
                for fit, tile in tiles if not fit
            ])),
        })
    return {
        "trainingTiles": sum(fit for fit, _ in tiles),
        "heldOutTiles": sum(not fit for fit, _ in tiles),
        "trainingPixels": len(training),
        "heldOutPixels": len(test),
        "heldOutResidualCorrelation": np.corrcoef(test, rowvar=False).tolist(),
        "leaveOneFlatOut": results,
    }


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "vc", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np

    program = args.sources / "BKL046-M51-flat-fotometria-20261203/verifica.py"
    scope = {"__name__": "frozen_smooth_flat"}
    exec(compile(pinned(program, "smoothFlatProgram"), str(program), "exec"), scope)
    prepared = read_camera(np, args.sources, args.vc, scope)
    report = {
        "schema": "BKL046_M51_PIXEL_SCALE_FLAT_CROSS_VALIDATION_V1",
        "inputPins": PINS,
        "tileSizeParitySamples": SIZE,
        "tileStrideParitySamples": 113,
        "preprocessing": "remove previously defined smooth flat and then a fitted plane within each tile",
        "validation": "one flat excluded from map fitting and spatial checkerboard split for shrinkage",
        "results": {label: evaluate(np, measure(np, scope["interpolate"], data))
                    for label, data in zip(("red", "blue"), prepared, strict=True)},
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
