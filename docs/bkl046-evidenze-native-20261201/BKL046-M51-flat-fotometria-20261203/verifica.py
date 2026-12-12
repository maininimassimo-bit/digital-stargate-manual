import argparse
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


PINS = {
    "acquisition": "19c617a96c12f065bad512b04c8a7c3da2a1d07d6c9c24403735cbce10a1e4cc",
    "rawProgram": "c5b556069050659f027a4ee5e17d353a9deabf2b13d3f5497c444e2cdc2f6fc8",
    "rawReport": "e912eb54b5e480d997e31d505dc701230f9d34728619f14f97f8411d291c6cfa",
    "split": "21b425374b071bb126738ceb2bf9401820431274e1660c59c1c3ce64c15aa9f1",
    "wheel": "fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562",
}
TILE = 64


def pinned(path, key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PINS[key]:
        raise ValueError(f"Frozen source differs: {path.name}")
    return raw


def flat_grid(np, plane, zero):
    height, width = plane.shape
    by, bx = height//TILE, width//TILE
    view = plane[:by*TILE, :bx*TILE].reshape(by, TILE, bx, TILE).transpose(0, 2, 1, 3)
    grid = np.median(view, axis=(2, 3))-zero
    if (grid <= 0).any():
        raise ValueError("Nonpositive flat tile")
    return grid/np.median(grid)


def interpolate(np, grid, x, y):
    px = np.clip((x-(TILE-1)/2)/TILE, 0, grid.shape[1]-1)
    py = np.clip((y-(TILE-1)/2)/TILE, 0, grid.shape[0]-1)
    a, b = np.floor(px).astype(int), np.floor(py).astype(int)
    c, d = np.minimum(a+1, grid.shape[1]-1), np.minimum(b+1, grid.shape[0]-1)
    fx, fy = px-a, py-b
    return ((1-fx)*(1-fy)*grid[b, a] + fx*(1-fy)*grid[b, c]
            + (1-fx)*fy*grid[d, a] + fx*fy*grid[d, c])


def load_flats(np, sources, vc, wheel):
    original = sources / "BKL046-M51-flat-bias-20261203/originali"
    manifest = json.loads(pinned(original / "acquisizione.json", "acquisition"))
    biases = [[], []]
    grids = [[], []]
    with TemporaryDirectory(prefix="bkl046-m51-flat-gain-", ignore_cleanup_errors=True) as directory:
        with ZipFile(BytesIO(wheel)) as archive:
            archive.extractall(directory)
        sys.path.insert(0, directory)
        with os.add_dll_directory(str(Path(directory)/"rawpy")), os.add_dll_directory(str(vc)):
            import rawpy
            if rawpy.__version__ != "0.25.1" or rawpy.libraw_version != (0, 21, 4):
                raise ValueError("Unexpected decoder")
            for sample in sorted(manifest["samples"], key=lambda row: row["name"]):
                path = original / sample["name"]
                raw = path.read_bytes()
                if sha256(raw).hexdigest() != sample["sha256"]:
                    raise ValueError("Calibration image differs")
                with rawpy.imread(BytesIO(raw)) as image:
                    np.testing.assert_array_equal(image.raw_colors_visible[:2, :2], [[0, 1], [3, 2]])
                    if image.raw_image_visible.shape != (3670, 5496):
                        raise ValueError("Unexpected calibration image extent")
                    for parity in (0, 1):
                        plane = image.raw_image_visible[parity::2, parity::2]
                        if path.name.startswith("bias"):
                            biases[parity].append(float(np.median(plane)))
                        else:
                            grids[parity].append(flat_grid(np, plane, np.median(biases[parity])))
    if any(len(channel) != 3 for channel in grids) or any(len(channel) != 2 for channel in biases):
        raise ValueError("Incomplete flat or bias cohort")
    return np.array([np.median(v) for v in biases]), np.array(grids)


def magnitudes(np, image, colors, center, zeros, gains):
    x, y = center
    x0, y0 = int(x)-13, int(y)-13
    box = np.s_[y0:y0+28, x0:x0+28]
    values, phases = image[box], colors[box]
    yy, xx = np.indices(values.shape)
    xx, yy = xx+x0, yy+y0
    distance = np.hypot(xx-x, yy-y)
    corrected = []
    for parity, index in ((0, 0), (1, 2)):
        select = phases == index
        response = interpolate(np, gains[parity], (xx[select]-parity)/2, (yy[select]-parity)/2)
        if (response <= 0).any():
            raise ValueError("Invalid local flat response")
        calibrated = (values[select]-zeros[parity])/response
        inner = calibrated[distance[select] <= 6]
        outer = calibrated[(distance[select] >= 9) & (distance[select] <= 13)]
        signal = (inner-np.median(outer)).sum()
        if signal <= 0:
            raise ValueError("Nonpositive corrected aperture flux")
        corrected.append(signal)
    return float(-2.5 * np.log10(corrected[1]/corrected[0]))


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "vc", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np

    directory = args.sources / "BKL046-M51-fotometria-RAW-20261203"
    wheel_path = directory / "rawpy-0.25.1-cp312-cp312-win_amd64.whl"
    np.testing.assert_array_equal(interpolate(np, np.ones((3, 4)), np.array([0., 92., 245.]),
                                              np.array([0., 59., 180.])), [1., 1., 1.])
    zeros, gains = load_flats(np, args.sources, args.vc, pinned(wheel_path, "wheel"))
    scope = {"__name__": "frozen_photometry"}
    exec(compile(pinned(directory / "verifica.py", "rawProgram"), str(directory / "verifica.py"), "exec"), scope)
    previous = pinned(directory / "riscontro.json", "rawReport")
    direct = scope["photometry"]
    variants = [np.median(gains, axis=1), *[gains[:, i] for i in range(3)]]
    rows = []

    def observe(np, image, colors, center, peaks, limits):
        base = direct(np, image, colors, center, peaks, limits)
        if base["status"] != "MEASURED":
            raise ValueError("Frozen cohort no longer measured")
        np.testing.assert_allclose(magnitudes(np, image, colors, center, zeros, np.ones_like(variants[0])),
                                   base["blueMinusRedMag"], atol=1e-14, rtol=0)
        rows.append((base, [magnitudes(np, image, colors, center, zeros, grid) for grid in variants]))
        return base

    scope["photometry"] = observe
    with TemporaryDirectory(prefix="bkl046-m51-flat-photometry-") as work:
        replay = Path(work) / "raw.json"
        saved = sys.argv
        try:
            sys.argv = ["verifica.py", "--sources", str(args.sources), "--packages", str(args.packages),
                        "--vc", str(args.vc), "--wheel", str(wheel_path), "--output", str(replay)]
            scope["main"]()
        finally:
            sys.argv = saved
        if replay.read_bytes() != previous:
            raise ValueError("The direct baseline did not replay exactly")

    seq = iter(rows)
    frames = []
    for frame in json.loads(previous)["frames"]:
        values = {}
        for key, base in frame["stars"].items():
            original, corrected = next(seq)
            if base != original:
                raise ValueError("Photometry row identity differs")
            values[key] = [base["blueMinusRedMag"], *corrected]
        frames.append(values)
    if next(seq, None) is not None:
        raise ValueError("Unexpected extra photometry")
    split = json.loads(pinned(args.sources / "BKL046-M51-colore-GaiaXP-20261203/riscontro.json", "split"))
    stars = split["fitIds"] + split["testIds"]
    nfit, ntest = len(split["fitIds"]), len(split["testIds"])
    measurements = np.array([[frame[key] for key in stars] for frame in frames])
    sample = np.random.default_rng(split["bootstrapSeed"]).integers(ntest, size=(split["bootstrapDraws"], ntest))
    results = []
    for i, j in combinations(range(3), 2):
        difference = measurements[j]-measurements[i]
        zero = np.median(difference[:nfit], axis=0)
        errors = abs(difference[nfit:]-zero)
        p90 = np.quantile(errors, .9, axis=0)
        paired = np.quantile(errors[:, 1][sample], .9, axis=1)-np.quantile(errors[:, 0][sample], .9, axis=1)
        results.append({"frames": [i+1, j+1], "heldOutP90MagByModel": p90.tolist(),
                        "bootstrapP05P95StackedFlatMinusDirect": np.quantile(paired, [.05, .95]).tolist()})
    report = {
        "schema": "BKL046_M51_SMOOTH_FLAT_APERTURE_COLOR_V1",
        "inputPins": PINS,
        "methodOrder": ["direct", "stackedSmoothFlat", "flat1", "flat2", "flat3"],
        "flatTileSizeParityPixels": TILE,
        "biasPhasePedestalsDnRedThenBlue": zeros.tolist(),
        "fitStars": nfit,
        "testStars": ntest,
        "pairs": results,
        "directReplayAndUnityFlatControlsPassed": True,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
