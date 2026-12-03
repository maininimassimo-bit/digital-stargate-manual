import argparse
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


PINS = {
    "rawProgram": ("BKL046-M51-fotometria-RAW-20261203/verifica.py", "c5b556069050659f027a4ee5e17d353a9deabf2b13d3f5497c444e2cdc2f6fc8"),
    "rawReport": ("BKL046-M51-fotometria-RAW-20261203/riscontro.json", "e912eb54b5e480d997e31d505dc701230f9d34728619f14f97f8411d291c6cfa"),
    "bilinearProgram": ("BKL046-M51-bilineare-20261203/verifica.py", "a5228a3ed1cf6e1c27020b6f45764b650ed1abec064e744038e0c2494d9f2fed"),
    "cameraProgram": ("BKL046-M51-risposta-EOS6D-20261203/verifica.py", "fd5310881095e52ece2b9c055f74d99ff85c3ba1f303c08a9875344f8b288d56"),
    "split": ("BKL046-M51-colore-GaiaXP-20261203/riscontro.json", "21b425374b071bb126738ceb2bf9401820431274e1660c59c1c3ce64c15aa9f1"),
    "xp": ("BKL046-M51-GaiaXP-coorte-20261203/gavo.vot", "cb345729459e3a437cfc12cf038dc8072c1c04e42cadd94b40279fea78e69dc1"),
}


def module(raw, name):
    scope = {"__name__": name}
    exec(compile(raw, name, "exec"), scope)
    return scope


def extract(np, interpolate, image, center, offsets, active, limits):
    x, y = center
    r = int(offsets[-1])
    if min(x, y, image.shape[1]-1-x, image.shape[0]-1-y) < r+2:
        raise ValueError("Insufficient bilinear margin in fixed cohort")
    grids = []
    for parity, index in ((0, 0), (1, 2)):
        values, contributors = interpolate(np, image[parity::2, parity::2], y+offsets, x+offsets, parity, parity)
        if (contributors[active] >= limits[index]).any():
            raise ValueError("Clipped input contributor in fixed cohort")
        grids.append(values)
    return np.array(grids)


def color(np, maps, core, ring):
    median = np.median(maps[..., ring], axis=-1)
    sums = maps[..., core].sum(axis=-1) - core.sum()*median
    if not np.isfinite(sums).all() or (sums <= 0).any():
        raise ValueError("Nonpositive flux in reconstructed aperture")
    return -2.5 * np.log10(sums[..., 1]/sums[..., 0])


def test_registration(np, interpolate, offsets, active, core, ring):
    y, x = np.indices((50, 50))
    center = (24.25, 23.625)
    field = 100. + .5*(x-center[0]) - .25*(y-center[1])
    grids = extract(np, interpolate, field, center, offsets, active, [500.]*4)
    expected = 100. + .5*offsets[None, :] - .25*offsets[:, None]
    np.testing.assert_array_equal(grids[0], expected)
    np.testing.assert_array_equal(grids[1], expected)
    synthetic = np.full((2, len(offsets), len(offsets)), 100.)
    synthetic[0, core] += 5.
    synthetic[1, core] += 10.
    np.testing.assert_allclose(color(np, synthetic, core, ring), -2.5*np.log10(2))


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "vc", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np
    from astropy.io.votable import parse

    frozen = {}
    for key, (name, pin) in PINS.items():
        frozen[key] = (args.sources / name).read_bytes()
        if sha256(frozen[key]).hexdigest() != pin:
            raise ValueError(f"Frozen input differs: {name}")
    raw = module(frozen["rawProgram"], "frozen_raw_photometry")
    in_direct = raw["photometry"]
    interpolate = module(frozen["bilinearProgram"], "frozen_bilinear")["interpolate"]
    radius = raw["ANNULUS"][1]
    offsets = np.arange(-radius, radius+1)
    radial = np.hypot(offsets[:, None], offsets[None, :])
    core = radial <= raw["APERTURE"]
    ring = (radial >= raw["ANNULUS"][0]) & (radial <= radius)
    test_registration(np, interpolate, offsets, core | ring, core, ring)
    observations = []

    def observe(np, image, colors, center, peaks, limits):
        datum = in_direct(np, image, colors, center, peaks, limits)
        if datum["status"] != "MEASURED":
            raise ValueError("Direct control not measured")
        grids = extract(np, interpolate, image, center, offsets, core | ring, limits)
        observations.append((datum, grids))
        return datum

    raw["photometry"] = observe
    with TemporaryDirectory(prefix="bkl046-m51-coadd-") as work:
        output = Path(work) / "direct.json"
        wheel = args.sources / "BKL046-M51-fotometria-RAW-20261203/rawpy-0.25.1-cp312-cp312-win_amd64.whl"
        saved = sys.argv
        try:
            sys.argv = ["verifica.py", "--sources", str(args.sources), "--packages", str(args.packages),
                        "--vc", str(args.vc), "--wheel", str(wheel), "--output", str(output)]
            raw["main"]()
        finally:
            sys.argv = saved
        if output.read_bytes() != frozen["rawReport"]:
            raise ValueError("Direct photometry did not replay")
    direct = json.loads(frozen["rawReport"])
    seq = iter(observations)
    maps = []
    for frame in direct["frames"]:
        per_star = {}
        for key, expected in frame["stars"].items():
            datum, grids = next(seq)
            if datum != expected:
                raise ValueError("Direct measurement order differs")
            per_star[key] = grids
        maps.append(per_star)
    if next(seq, None) is not None or len(maps) != 3:
        raise ValueError("Unexpected reconstructed cohort")

    split = json.loads(frozen["split"])
    stars = split["fitIds"] + split["testIds"]
    nfit = len(split["fitIds"])
    ntest = len(split["testIds"])
    maps = np.array([[frame[key] for key in stars] for frame in maps])
    camera = module(frozen["cameraProgram"], "frozen_camera")
    lab_dir = args.sources / "BKL046-M51-risposta-EOS6D-20261203"
    curve, _ = camera["replay_curve"](np, camera["checked"](lab_dir, camera["CAMERA_PINS"]))
    table = parse(BytesIO(frozen["xp"]), verify="exception").get_first_table().to_table()
    catalog = {str(row["source_id"]): row["flux"] for row in table}
    wave = np.arange(400, 721, 10)
    flux = np.asarray([catalog[key][:len(wave)] for key in stars], dtype=float)
    b, r = [np.trapezoid(flux*np.interp(wave, curve[:, 0], curve[:, c]), wave, axis=1) for c in (3, 1)]
    if not np.isfinite(flux).all() or (b <= 0).any() or (r <= 0).any():
        raise ValueError("Invalid reference spectrum")
    reference = -2.5 * np.log10(b/r)

    metrics, held_out = {}, {}
    for k in (1, 2, 3):
        for selection in combinations(range(3), k):
            name = "+".join(str(i+1) for i in selection)
            combined = maps[list(selection)].mean(axis=0)
            residual = color(np, combined, core, ring) - reference
            zero = np.median(residual[:nfit])
            errors = abs(residual[nfit:] - zero)
            held_out[name] = errors
            metrics[name] = {"fitZeroMag": float(zero), "testP90Mag": float(np.quantile(errors, .9)),
                             "testMedianAbsMag": float(np.median(errors))}
    draw = np.random.default_rng(split["bootstrapSeed"]).integers(ntest, size=(split["bootstrapDraws"], ntest))
    all_errors = held_out["1+2+3"]
    for name in metrics:
        compare = np.quantile(all_errors[draw], .9, axis=1) - np.quantile(held_out[name][draw], .9, axis=1)
        metrics[name]["threeFrameMinusThisP90MagP05P95"] = np.quantile(compare, [.05, .95]).tolist()
    report = {
        "schema": "BKL046_M51_LOCAL_CENTROID_COADD_V1",
        "inputs": PINS,
        "fitStars": nfit,
        "testStars": ntest,
        "registration": "per-star translation to frozen green centroid on a native-pixel grid",
        "combination": "equal-weight mean of bilinear red and blue maps before aperture measurement",
        "frozenDirectPhotometryReplayedExactly": True,
        "controlsPassed": ["shiftedAffineFieldBothParities", "knownApertureColor"],
        "subsets": metrics,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
