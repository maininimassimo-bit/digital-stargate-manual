import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


FILES = {
    "psf": ("BKL046-Leo-M51-PSF-cromatica-20261203/riscontro.json", "c2100f2ec5ca9ee69f27e34e635f8685536bfa032667a3d7d1efb38dfd415169"),
    "zones": ("BKL046-Leo-zero-fuori-zona-20261203/riscontro.json", "dc7d5ef9e436367fe4627d4b7591c33efd994dda11edff54fd7e2df9a2b7ef5f"),
    "plate": ("BKL046-Leo-Gaia-20261203/riscontro.json", "91015d01fe823bce12ecbbbf678248abec44eef0394e547625197e8a6f3db195"),
    "acquisition": ("BKL046-Leo-RAW-indipendente-20261203/originali/acquisizione.json", "692c16c9ef34b6b114e0b1f2bb763ec276d76758e0d03da674e4bace48f3292e"),
    "bpRp": ("BKL046-Leo-GaiaXP-disponibilita-20261203/bp-rp.vot", "6af52da0844852cfc09d49e1f4eb3d7c5246ebc7df2536e6c18e43871672b235"),
    "transfer": ("BKL046-Leo-GaiaXP-disponibilita-20261203/riscontro.json", "4df7ac0d47685a1291b20fdc1190de148da61079bebb96252ed2109ab3922876"),
    "interpolator": ("BKL046-M51-bilineare-20261203/verifica.py", "a5228a3ed1cf6e1c27020b6f45764b650ed1abec064e744038e0c2494d9f2fed"),
    "wheel": ("BKL046-M51-fotometria-RAW-20261203/rawpy-0.25.1-cp312-cp312-win_amd64.whl", "fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562"),
}
METHODS = ("commonGreen", "commonRedCorrection", "separateColorCorrections", "swappedColorCorrections")


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen source differs: {path.name}")
    return raw


def color(np, interpolate, image, centers, limits, grid, core, ring):
    fluxes = []
    for parity, index, center in zip((0, 1), (0, 2), centers, strict=True):
        x, y = center
        if min(x, y, image.shape[1]-1-x, image.shape[0]-1-y) < 15:
            raise ValueError("Selected aperture outside fixed field margin")
        values, contributors = interpolate(np, image[parity::2, parity::2], y+grid, x+grid, parity, parity)
        if (contributors[core | ring] >= limits[index]).any():
            return None
        signal = (values[core]-np.median(values[ring])).sum()
        if signal <= 0:
            return None
        fluxes.append(signal)
    return float(-2.5 * np.log10(fluxes[1]/fluxes[0]))


def main():
    parser = argparse.ArgumentParser()
    for key in ("sources", "packages", "vc", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.packages))
    import numpy as np
    from astropy.io.votable import parse

    raw = {key: pinned(args.sources / name, digest) for key, (name, digest) in FILES.items()}
    data = {key: json.loads(raw[key]) for key in ("psf", "zones", "plate", "acquisition", "transfer")}
    xp = parse(BytesIO(raw["bpRp"]), verify="exception").get_first_table().to_table()
    bp_rp = {str(r["SOURCE_ID"]): float(r["bp_rp"]) for r in xp if not np.ma.is_masked(r["bp_rp"])}
    scope = {"__name__": "frozen_bilinear_interpolator"}
    exec(compile(raw["interpolator"], "frozen_bilinear_interpolator", "exec"), scope)
    scope["verify_interpolation"](np)
    interpolation = scope["interpolate"]

    moments = data["psf"]["fields"]["leo"]["momentsBySource"]
    keys = sorted(set.intersection(*(set(frame) for frame in moments)), key=int)
    if len(keys) != 50 or not set(keys) <= set(bp_rp):
        raise ValueError("Unexpected shared chromatic cohort")
    division = np.array(data["zones"]["quadrantSplitNativeXY"])
    coord = np.array([data["plate"]["frames"][0]["gaiaCentroidsNativeXY"]["test"][key] for key in keys])
    quadrant = (coord[:, 0] >= division[0]).astype(int) + 2*(coord[:, 1] >= division[1]).astype(int)
    np.testing.assert_array_equal(np.bincount(quadrant, minlength=4), data["zones"]["quadrantCounts"])
    grid = np.arange(-13., 14.)
    radial = np.hypot(grid[:, None], grid[None, :])
    core, ring = radial <= 6, (radial >= 9) & (radial <= 13)
    frames, shifts = [], []
    original = args.sources / "BKL046-Leo-RAW-indipendente-20261203/originali"
    with TemporaryDirectory(prefix="bkl046-leo-chromatic-raw-", ignore_cleanup_errors=True) as directory:
        with ZipFile(BytesIO(raw["wheel"])) as archive:
            archive.extractall(directory)
        sys.path.insert(0, directory)
        with os.add_dll_directory(str(Path(directory)/"rawpy")), os.add_dll_directory(str(args.vc)):
            import rawpy
            if rawpy.__version__ != "0.25.1" or rawpy.libraw_version != (0, 21, 4):
                raise ValueError("Unexpected decoder")
            for sample, astro, observed in zip(data["acquisition"]["samples"], data["plate"]["frames"], moments, strict=True):
                if sample["sha256"] != astro["sha256"]:
                    raise ValueError("RAW and astrometry differ")
                offsets = np.array([[observed[key][band]["centroidXY"] for band in ("red", "blue")] for key in keys])
                spatial_models = np.array([np.median(offsets[quadrant != k], axis=0) for k in range(4)])
                shifts.append(spatial_models.tolist())
                with rawpy.imread(BytesIO(pinned(original / sample["file"], sample["sha256"]))) as camera:
                    image = camera.raw_image_visible
                    np.testing.assert_array_equal(camera.raw_colors_visible[:2, :2], [[0, 1], [3, 2]])
                    values = []
                    for key, group in zip(keys, quadrant, strict=True):
                        anchor = np.array(astro["gaiaCentroidsNativeXY"]["test"][key])
                        red, blue = anchor+spatial_models[group]
                        models = ((anchor, anchor), (red, red), (red, blue), (blue, red))
                        values.append([color(np, interpolation, image, pair, camera.camera_white_level_per_channel, grid, core, ring)
                                       for pair in models])
                frames.append(values)
    usable = np.array([[all(value is not None for value in options) for options in frame] for frame in frames]).all(axis=0)
    if usable.sum() < 30:
        raise ValueError("Insufficient common valid apertures")
    observed = np.asarray(frames, dtype=float)[:, usable]
    reference = data["transfer"]["fitsM51FirstFrameOnly"]["bilinear"]
    predicted = reference["zeroMag"] + reference["slope"]*np.array([bp_rp[key] for key in keys])[usable]
    residual = observed - predicted[None, :, None]
    delta = observed-observed[:, :, :1]
    report = {
        "schema": "BKL046_LEO_CROSS_REGION_CHROMATIC_CENTERING_V1",
        "inputPins": FILES,
        "starsCommonAllModelsAllPoses": int(usable.sum()),
        "methodOrder": list(METHODS),
        "frameZoneRedBlueCentroidCorrectionPx": shifts,
        "medianBiasMagByPoseThenMethod": np.median(residual, axis=1).tolist(),
        "p90AbsErrorMagByPoseThenMethod": np.quantile(abs(residual), .9, axis=1).tolist(),
        "medianColorChangeFromCommonGreenMag": np.median(delta, axis=1).tolist(),
        "p90AbsoluteColorChangeFromCommonGreenMag": np.quantile(abs(delta), .9, axis=1).tolist(),
        "modelsFitOnOtherQuadrants": True,
        "m51BroadbandCalibrationHeldFixed": True,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
