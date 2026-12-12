import argparse
from hashlib import sha256
import json
from math import ceil, floor
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


PINS = {
    "verifica.py": "c5b556069050659f027a4ee5e17d353a9deabf2b13d3f5497c444e2cdc2f6fc8",
    "riscontro.json": "e912eb54b5e480d997e31d505dc701230f9d34728619f14f97f8411d291c6cfa",
}


def interpolate(np, plane, rows, cols, dy, dx):
    """Interpolate the sampled parity on the native pixel grid."""
    xs = (cols - dx) / 2
    ys = (rows - dy) / 2
    x0 = np.floor(xs).astype(int)
    y0 = np.floor(ys).astype(int)
    fx = xs - x0
    fy = ys - y0
    result = np.zeros((len(rows), len(cols)))
    peak = np.zeros_like(result)
    for j, wy in enumerate((1-fy, fy)):
        for i, wx in enumerate((1-fx, fx)):
            weights = wy[:, None] * wx[None, :]
            samples = plane[(y0+j)[:, None], (x0+i)[None, :]]
            result += weights * samples
            peak = np.maximum(peak, np.where(weights > 0, samples, 0))
    return result, peak


def measure(np, image, center, limits, aperture, annulus):
    x, y = center
    outer = annulus[1]
    h, w = image.shape
    if min(x, y, w-1-x, h-1-y) < outer+2:
        return {"status": "UNSUPPORTED_BILINEAR_MARGIN"}
    rows = np.arange(ceil(y-outer), floor(y+outer)+1)
    cols = np.arange(ceil(x-outer), floor(x+outer)+1)
    distances = np.hypot(cols[None, :]-x, rows[:, None]-y)
    core = distances <= aperture
    ring = (distances >= annulus[0]) & (distances <= outer)
    signals = []
    for dy, dx, index in ((0, 0, 0), (1, 1, 2)):
        values, contributors = interpolate(np, image[dy::2, dx::2], rows, cols, dy, dx)
        if (contributors[core | ring] >= limits[index]).any():
            return {"status": "DECODER_LIMIT_IN_BILINEAR_SUPPORT", "channel": index}
        signal = (values[core] - np.median(values[ring])).sum()
        if signal <= 0:
            return {"status": "NONPOSITIVE_BILINEAR_FLUX", "channel": index}
        signals.append(float(signal))
    return {"status": "MEASURED", "blueMinusRedMag": float(-2.5 * np.log10(signals[1] / signals[0])),
            "redDN": signals[0], "blueDN": signals[1]}


def verify_interpolation(np):
    r, c = np.arange(2, 13), np.arange(2, 15)
    y, x = np.indices((18, 18))
    # Distinct signed gradients expose incorrect color-phase origins.
    field = 100. + .5*x - 1.25*y
    for parity in (0, 1):
        reconstructed, _ = interpolate(np, field[parity::2, parity::2], r, c, parity, parity)
        np.testing.assert_array_equal(reconstructed, field[np.ix_(r, c)])
    constant = np.full((32, 32), 100.)
    if measure(np, constant, (16., 16.), [200.]*4, 6, (9, 13))["status"] != "NONPOSITIVE_BILINEAR_FLUX":
        raise ValueError("Constant background control failed")
    constant[14, 14] = 201.
    if measure(np, constant, (16., 16.), [200.]*4, 6, (9, 13))["status"] != "DECODER_LIMIT_IN_BILINEAR_SUPPORT":
        raise ValueError("Saturated contributor control failed")


def compare(np, direct, reconstructed, draw):
    comparisons = []
    for i, j in ((0, 1), (0, 2), (1, 2)):
        raw_change = direct[j] - direct[i]
        bilinear_change = reconstructed[j] - reconstructed[i]
        raw = abs(raw_change)
        bilinear = abs(bilinear_change)
        delta = np.quantile(bilinear[draw], .9, axis=1) - np.quantile(raw[draw], .9, axis=1)
        comparisons.append({
            "frames": [i+1, j+1],
            "directP90Mag": float(np.quantile(raw, .9)),
            "bilinearP90Mag": float(np.quantile(bilinear, .9)),
            "directCenteredP90Mag": float(np.quantile(abs(raw_change-np.median(raw_change)), .9)),
            "bilinearCenteredP90Mag": float(np.quantile(abs(bilinear_change-np.median(bilinear_change)), .9)),
            "bilinearLowerAbsoluteChangeStars": int((bilinear < raw).sum()),
            "pairedBootstrapP05P95BilinearMinusDirectP90Mag": np.quantile(delta, [.05, .95]).tolist(),
        })
    return comparisons


def main():
    parser = argparse.ArgumentParser()
    for name in ("sources", "packages", "vc", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    previous = args.sources / "BKL046-M51-fotometria-RAW-20261203"
    files = {name: (previous / name).read_bytes() for name in PINS}
    for name, raw in files.items():
        if sha256(raw).hexdigest() != PINS[name]:
            raise ValueError(f"Frozen photometry input differs: {name}")
    baseline = json.loads(files["riscontro.json"])
    sys.path.insert(0, str(args.packages))
    import numpy as np

    verify_interpolation(np)
    scope = {"__name__": "frozen_m51_photometry"}
    exec(compile(files["verifica.py"], str(previous / "verifica.py"), "exec"), scope)
    photometry = scope["photometry"]
    measured = []

    def paired(np, image, colors, center, peaks, limits):
        direct = photometry(np, image, colors, center, peaks, limits)
        bilinear = {"status": "DIRECT_FILTER_EXCLUDED"}
        if direct["status"] == "MEASURED":
            bilinear = measure(np, image, center, limits, scope["APERTURE"], scope["ANNULUS"])
        measured.append((direct, bilinear))
        return direct

    scope["photometry"] = paired
    with TemporaryDirectory(prefix="bkl046-m51-paired-") as directory:
        report_path = Path(directory) / "direct.json"
        saved = sys.argv
        try:
            sys.argv = ["verifica.py", "--sources", str(args.sources), "--packages", str(args.packages),
                        "--vc", str(args.vc), "--wheel", str(previous / "rawpy-0.25.1-cp312-cp312-win_amd64.whl"),
                        "--output", str(report_path)]
            scope["main"]()
        finally:
            sys.argv = saved
        if report_path.read_bytes() != files["riscontro.json"]:
            raise ValueError("Direct RAW measurements did not replay byte for byte")

    cursor = iter(measured)
    frames = []
    for frame in baseline["frames"]:
        rows = {}
        for source_id, direct in frame["stars"].items():
            original, bilinear = next(cursor)
            if direct != original:
                raise ValueError("Photometry replay order differs")
            rows[source_id] = bilinear
        frames.append(rows)
    if next(cursor, None) is not None:
        raise ValueError("Unexpected extra reconstructed measurements")
    stars = [source_id for source_id in frames[0]
             if all(frame[source_id]["status"] == "MEASURED" for frame in frames)]
    if len(stars) < 10:
        raise ValueError("Insufficient supported stars in all three frames")
    colors_direct = np.array([[frame["stars"][key]["blueMinusRedMag"] for key in stars] for frame in baseline["frames"]])
    colors_bilinear = np.array([[frame[key]["blueMinusRedMag"] for key in stars] for frame in frames])
    seed = 46051
    draw = np.random.default_rng(seed).integers(len(stars), size=(4096, len(stars)))
    result = {
        "schema": "BKL046_M51_NATIVE_GRID_BILINEAR_REPEATABILITY_V1",
        "inputPins": PINS,
        "controlsPassed": ["affineFieldByParity", "constantBackground", "saturatedContributor"],
        "directRawMeasurementReplayedExactly": True,
        "scope": "Per-frame bilinear reconstruction on the native grid; no registration or stacking",
        "candidateStars": baseline["candidateStars"],
        "commonMeasuredStars": len(stars),
        "bootstrapSeed": seed,
        "bootstrapDraws": len(draw),
        "frames": frames,
        "repeatability": compare(np, colors_direct, colors_bilinear, draw),
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
