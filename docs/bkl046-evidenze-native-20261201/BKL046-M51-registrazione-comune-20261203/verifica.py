import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


LOCAL = "BKL046-M51-combinazione-locale-20261203"
PROGRAM_PIN = "10a8f7aadfad0579872bd31b0446a2f02c66f6f48fb86b54b7000a548ef1cc71"
REPORT_PIN = "d6222b2ddd81a0afafbb4ec92e17644b1eb48f16276724e4a4c6e7940acce689"


def warp(np, patch, origin, coordinates, active, limits):
    channels = []
    for parity, index in ((0, 0), (1, 2)):
        xy = (coordinates - origin - parity) / 2
        x0, y0 = np.floor(xy).astype(int).transpose(2, 0, 1)
        fx, fy = (xy - np.floor(xy)).transpose(2, 0, 1)
        plane = patch[parity::2, parity::2]
        if min(x0.min(), y0.min()) < 0 or x0.max()+1 >= plane.shape[1] or y0.max()+1 >= plane.shape[0]:
            raise ValueError("Shared mapping exceeds retained RAW cutout")
        result = np.zeros_like(fx)
        for dy, wy in enumerate((1-fy, fy)):
            for dx, wx in enumerate((1-fx, fx)):
                weight = wx*wy
                samples = plane[y0+dy, x0+dx]
                if ((samples >= limits[index]) & (weight > 0) & active).any():
                    raise ValueError("Registration uses a saturated sample")
                result += weight*samples
        channels.append(result)
    return np.array(channels)


def fit_transform(np, reference, observed, kind):
    center = reference.mean(axis=0)
    centered = reference-center
    design = np.column_stack((centered, np.ones(len(centered))))
    if kind == "affine":
        coefficients, _, rank, _ = np.linalg.lstsq(design, observed, rcond=None)
        if rank != 3:
            raise ValueError("Degenerate affine fit")
        matrix, offset = coefficients[:2], coefficients[2]
    else:
        target_center = observed.mean(axis=0)
        u, s, vt = np.linalg.svd(centered.T @ (observed-target_center))
        matrix = u@vt
        if np.linalg.det(matrix) <= 0:
            raise ValueError("Unexpected reflection between poses")
        matrix *= s.sum() / np.sum(centered**2)
        offset = target_center
    return matrix, offset-center@matrix


def controls(np, offsets, active):
    y, x = np.indices((50, 50))
    field = 100. + .5*x - .25*y
    transformed = offsets@np.array([[.99, .03], [-.02, 1.01]]) + [25.625, 23.25]
    expected = 100. + .5*transformed[..., 0] - .25*transformed[..., 1]
    np.testing.assert_allclose(warp(np, field, np.zeros(2), transformed, active, [500.]*4),
                               np.stack((expected, expected)), atol=3e-14, rtol=0)
    stars = np.array([[0., 0.], [1., 0.], [0., 1.], [2., 3.]])
    target = stars@np.array([[1.1, .1], [-.1, 1.1]]) + [6., -8.]
    for method in ("similarity", "affine"):
        matrix, translation = fit_transform(np, stars, target, method)
        np.testing.assert_allclose(stars@matrix+translation, target, atol=1e-14, rtol=0)


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "vc", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np
    from astropy.io.votable import parse

    previous = args.sources / LOCAL
    program, report = ((previous / name).read_bytes() for name in ("verifica.py", "riscontro.json"))
    if sha256(program).hexdigest() != PROGRAM_PIN or sha256(report).hexdigest() != REPORT_PIN:
        raise ValueError("Frozen local-registration evidence differs")
    local = {"__name__": "frozen_local_registration"}
    exec(compile(program, str(previous / "verifica.py"), "exec"), local)
    extract = local["extract"]
    samples = []

    def retain(np, interpolate, image, center, offsets, active, limits):
        grids = extract(np, interpolate, image, center, offsets, active, limits)
        origin = 2*np.floor((center-20)/2).astype(int)
        x, y = origin
        patch = image[y:y+42, x:x+42].copy()
        if patch.shape != (42, 42):
            raise ValueError("Cannot retain fixed-phase cutout")
        samples.append((center, origin, patch, limits))
        return grids

    local["extract"] = retain
    # Reuse the frozen proof unchanged. Its synthetic control has no source identity.
    original_control = local["test_registration"]

    def control_without_retention(*values):
        local["extract"] = extract
        try:
            original_control(*values)
        finally:
            local["extract"] = retain

    local["test_registration"] = control_without_retention
    with TemporaryDirectory(prefix="bkl046-m51-global-") as work:
        replay = Path(work) / "local.json"
        saved = sys.argv
        try:
            sys.argv = ["verifica.py", "--sources", str(args.sources), "--packages", str(args.packages),
                        "--vc", str(args.vc), "--output", str(replay)]
            local["main"]()
        finally:
            sys.argv = saved
        if replay.read_bytes() != report:
            raise ValueError("Local registration did not replay byte for byte")

    def pinned(key):
        path, pin = local["PINS"][key]
        raw = (args.sources / path).read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError(f"Frozen input differs: {path}")
        return raw

    direct, split = (json.loads(pinned(key)) for key in ("rawReport", "split"))
    seq = iter(samples)
    keyed = [{key: next(seq) for key in frame["stars"]} for frame in direct["frames"]]
    if next(seq, None) is not None:
        raise ValueError("Unexpected extra cutout")
    stars = split["fitIds"] + split["testIds"]
    nfit, ntest = len(split["fitIds"]), len(split["testIds"])
    frames = [[frame[key] for key in stars] for frame in keyed]
    centers = np.array([[row[0] for row in frame] for frame in frames])
    grid = np.arange(-13, 14)
    yy, xx = np.meshgrid(grid, grid, indexing="ij")
    offsets = np.stack((xx, yy), axis=-1)
    radial = np.hypot(xx, yy)
    core, ring = radial <= 6, (radial >= 9) & (radial <= 13)
    active = core | ring
    controls(np, offsets, active)

    camera = local["module"](pinned("cameraProgram"), "frozen_camera")
    lab_dir = args.sources / "BKL046-M51-risposta-EOS6D-20261203"
    curve, _ = camera["replay_curve"](np, camera["checked"](lab_dir, camera["CAMERA_PINS"]))
    table = parse(BytesIO(pinned("xp")), verify="exception").get_first_table().to_table()
    catalog = {str(row["source_id"]): row["flux"] for row in table}
    wave = np.arange(400, 721, 10)
    flux = np.asarray([catalog[key][:len(wave)] for key in stars], dtype=float)
    b, r = [np.trapezoid(flux*np.interp(wave, curve[:, 0], curve[:, c]), wave, axis=1) for c in (3, 1)]
    if (b <= 0).any() or (r <= 0).any():
        raise ValueError("Invalid reference spectrum")
    reference = -2.5 * np.log10(b/r)

    draws = np.random.default_rng(split["bootstrapSeed"]).integers(ntest, size=(split["bootstrapDraws"], ntest))
    results, errors = {}, {}
    for kind in ("local", "similarity", "affine"):
        registered, astrometry = [], []
        for i, frame in enumerate(frames):
            if kind == "local" or i == 0:
                matrix, shift = np.eye(2), None
                predicted = centers[i]
            else:
                matrix, shift = fit_transform(np, centers[0, :nfit], centers[i, :nfit], kind)
                predicted = centers[0]@matrix+shift
            astrometry.append(float(np.quantile(np.linalg.norm(predicted[nfit:]-centers[i, nfit:], axis=1), .9)))
            registered.append([warp(np, patch, origin, at + offsets@matrix, active, limits)
                               for at, (_, origin, patch, limits) in zip(predicted, frame, strict=True)])
        residual = local["color"](np, np.mean(registered, axis=0), core, ring)-reference
        zero = np.median(residual[:nfit])
        errors[kind] = abs(residual[nfit:]-zero)
        results[kind] = {"astrometryTestP90PxByFrame": astrometry,
                         "heldOutColorP90Mag": float(np.quantile(errors[kind], .9))}
        difference = np.quantile(errors[kind][draws], .9, axis=1)-np.quantile(errors["local"][draws], .9, axis=1)
        results[kind]["bootstrapP05P95VersusLocalMag"] = np.quantile(difference, [.05, .95]).tolist()
    np.testing.assert_allclose(results["local"]["heldOutColorP90Mag"],
                               json.loads(report)["subsets"]["1+2+3"]["testP90Mag"], atol=1e-13, rtol=0)
    output = {
        "schema": "BKL046_M51_SHARED_REGISTRATION_COLOR_V1",
        "localProgramSha256": PROGRAM_PIN,
        "localReportSha256": REPORT_PIN,
        "fitStars": nfit,
        "testStars": ntest,
        "fittedTransformsUseOnlyCalibrationStars": True,
        "testPhotometryUsesSharedTransforms": True,
        "measuresStarCutoutsOnly": True,
        "results": results,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(output, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
