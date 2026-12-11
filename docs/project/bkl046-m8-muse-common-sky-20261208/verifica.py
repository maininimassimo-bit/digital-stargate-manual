"""Compare archival M8 MUSE pointings on physically identical sky samples."""
from hashlib import file_digest, sha256
from itertools import combinations, product
import json
from pathlib import Path
import sys

POLICY_SHA = "adaebc3ea7db170fc99e7e2b0b377c7b042a5da89f14c5680878473098006ee5"
CURVE_SHA = "893d5e55c3f32eee9e3c496f2adc720ac869db6c3fcdce87a78eec810d82eb65"
CUBES = (
    ("ADP.2023-09-01T12:56:41.557", "7fc6a86337247d3c0c920ad0c1e56019a5899576bb16d6dc36805d1115a8b036"),
    ("ADP.2023-08-30T11:07:04.738", "fa195ee57fb282d007ae054932fc8eb8d65adcffdf845b89cc3892df490e7eb5"),
    ("ADP.2023-08-31T15:47:56.161", "102d52ca617683b32e5956b76083dcb063c4566208346649d3f46691d30c1d3d"),
)
METRICS = ("Halpha", "Nii6548", "Nii6583", "NB659MeasuredBand", "NB659HalphaOnly", "NB659Lines")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def pinned(path, pin):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == pin, path.name)
    return json.loads(raw.decode("utf-8-sig"))


def spectral_weights(np, wave, curve, policy):
    cfg = policy["windows"]
    centers = np.array(cfg["lineCentersAirAngstrom"])
    windows = np.abs(wave[None, :] - centers[:, None]) <= cfg["lineHalfWidthAngstrom"]
    background = np.logical_or.reduce([(wave >= lo) & (wave <= hi)
                                        for lo, hi in cfg["continuumAirAngstrom"]])
    require((windows.sum(axis=1) >= 7).all() and not (windows & background).any(), "WINDOW_SUPPORT")
    basis = np.column_stack((np.ones(len(wave)), (wave - centers[1]) / 50))
    projector = np.eye(len(wave))
    projector[:, background] -= basis @ np.linalg.pinv(basis[background])
    cx, cy = curve.T
    grid = np.union1d(wave, cx[(cx > wave[0]) & (cx < wave[-1])])
    response = np.interp(grid, cx, cy, left=0, right=0) * grid
    interpolation = np.column_stack([np.interp(grid, wave, row) for row in np.eye(len(wave))])
    band = np.trapezoid(interpolation * response[:, None], grid, axis=0)
    line_band = np.interp(wave, cx, cy, left=0, right=0) * wave * 1.25
    require(band.sum() > 0, "BAND_EMPTY")
    return np.vstack((windows.astype(float)[[1, 0, 2]] * 1.25 @ projector,
                      band,
                      (line_band * windows[1]) @ projector,
                      (line_band * windows.any(axis=0)) @ projector))


def sample_cube(np, fits, WCS, path, expected, sky, curve, policy):
    identity, digest = expected
    with path.open("rb") as stream:
        require(file_digest(stream, "sha256").hexdigest() == digest, "CUBE_SHA256")
    with fits.open(path, memmap=True) as hdus:
        data, var = hdus["DATA"], hdus["STAT"]
        h = data.header
        require(hdus[0].header["ARCFILE"] == identity + ".fits" and
                hdus[0].header["INSTRUME"] == "MUSE" and data.shape == var.shape and h["CTYPE3"] == "AWAV"
                and h["CUNIT3"].lower() == "angstrom"
                and h["BUNIT"] == "10**(-20)erg.s**(-1).cm**(-2).angstrom**(-1)", "CUBE_IDENTITY")
        projection = WCS(h).celestial
        step = float(h["CD3_3"])
        require(step == 1.25, "PIXEL_SPECTRAL_STEP")
        wave = float(h["CRVAL3"]) + (np.arange(1, data.shape[0] + 1) - h["CRPIX3"]) * step
        first, last, step_common = policy["commonWavelengthGridAirAngstrom"]
        shared_wave = np.arange(first, last + step_common / 2, step_common)
        require(wave[0] <= shared_wave[0] < shared_wave[-1] <= wave[-1], "SPECTRAL_INTERPOLATION_DOMAIN")
        spectral_resampling = np.column_stack([np.interp(shared_wave, wave, row) for row in np.eye(len(wave))])
        weights = spectral_weights(np, shared_wave, curve, policy) @ spectral_resampling
        px, py = projection.world_to_pixel(sky)
        good = np.isfinite(px) & np.isfinite(py) & (px >= 0) & (py >= 0)
        good &= (px < data.shape[2] - 1) & (py < data.shape[1] - 1)
        ix, iy = np.floor(px[good]).astype(int), np.floor(py[good]).astype(int)
        fx, fy = px[good] - ix, py[good] - iy
        valid = np.ones(ix.size, dtype=bool)
        samples = np.zeros((weights.shape[0], ix.size))
        for dx, dy in product((0, 1), repeat=2):
            patch, variance = data.data[:, iy + dy, ix + dx], var.data[:, iy + dy, ix + dx]
            okay = np.isfinite(patch).all(axis=0) & np.isfinite(variance).all(axis=0) & (variance > 0).all(axis=0)
            valid &= okay
            weight = (fx if dx else 1 - fx) * (fy if dy else 1 - fy)
            samples[:, okay] += (weights @ patch[:, okay]) * weight[okay]
        area = abs(np.linalg.det(projection.pixel_scale_matrix))
        require(area > 0, "CUBE_PIXEL_AREA")
        result = np.full((len(METRICS), len(sky)), np.nan)
        result[:, np.flatnonzero(good)[valid]] = samples[:, valid] / area
        return result, dict(arcfile=identity, sha256=digest, validSamples=int(valid.sum()),
                            wavelengthAngstrom=[float(shared_wave[0]), float(shared_wave[-1])],
                            nativeWavelengthAngstrom=[float(wave[0]), float(wave[-1])],
                            pixelAreaSqDegrees=float(area))


def blocks(np, xy, left, right, phase, policy):
    common = np.isfinite(left).all(axis=0) & np.isfinite(right).all(axis=0)
    x, y = xy
    width = policy["blockWidthArcsec"]
    key = np.floor_divide(np.column_stack((x[common], y[common])) - phase, width)
    groups = {}
    for cell, index in zip(key, np.flatnonzero(common), strict=True):
        groups.setdefault(tuple(map(int, cell)), []).append(index)
    rows = []
    skipped = 0
    for cell, points in sorted(groups.items()):
        if len(points) < policy["minimumCommonSamplesPerBlock"]:
            skipped += 1
            continue
        a, b = left[:, points].mean(axis=1), right[:, points].mean(axis=1)
        ratios = [float(v / u) if u > 0 and v > 0 else None for u, v in zip(a, b, strict=True)]
        rows.append(dict(cell=cell, commonPoints=len(points), left=a.tolist(), right=b.tolist(), rightOverLeft=ratios))
    summaries = {}
    for i, metric in enumerate(METRICS):
        candidates = [row["rightOverLeft"][i] for row in rows if row["rightOverLeft"][i] is not None]
        summaries[metric] = (dict(positivePairs=len(candidates),
                                  quantiles=np.percentile(candidates, [5, 50, 95]).tolist()) if candidates else
                             dict(positivePairs=0, quantiles=None))
    for i, metric in enumerate(METRICS):
        values = [(row["left"][i], row["right"][i]) for row in rows]
        errors = [abs(a - b) / (abs(a) + abs(b)) for a, b in values if abs(a) + abs(b) > 0]
        summaries[metric]["sameSignPairs"] = sum((a > 0 and b > 0) or (a < 0 and b < 0) for a, b in values)
        summaries[metric]["medianSymmetricDifference"] = float(np.median(errors)) if errors else None
    return dict(phaseArcsec=phase, commonPoints=int(common.sum()), insufficientBlocks=skipped, rows=rows,
                summaries=summaries)


def main(runtime, cubes_dir, curve_path, output):
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS

    policy = pinned(Path(__file__).with_name("protocollo.json"), POLICY_SHA)
    curve = np.array(pinned(curve_path, CURVE_SHA)["curves"]["B"]["points"])
    require((np.diff(curve[:, 0]) > 0).all() and abs(np.trapezoid(curve[:, 1], curve[:, 0]) - 103.38) < .03,
            "CURVE")
    origin = SkyCoord(*policy["originIcrsDegrees"], unit="deg")
    extent, step = policy["extentArcsec"], policy["sampleStepArcsec"]
    grid = np.arange(-extent, extent, step)
    x, y = (value.ravel() for value in np.meshgrid(grid, grid))
    sky = SkyCoord(lon=x, lat=y, unit="arcsec", frame=origin.skyoffset_frame()).icrs
    projections = [sample_cube(np, fits, WCS, cubes_dir / f"MUSE-{i}-6500-6650.fits", item, sky, curve, policy)
                   for i, item in enumerate(CUBES, 1)]
    pairs = []
    for (a, a_meta), (b, b_meta) in combinations(projections, 2):
        require(a_meta["wavelengthAngstrom"] == b_meta["wavelengthAngstrom"], "WAVELENGTH_GRID_MISMATCH")
        a_valid, b_valid = np.isfinite(a).all(axis=0), np.isfinite(b).all(axis=0)
        border = (abs(x) >= extent - step) | (abs(y) >= extent - step)
        require(not ((a_valid | b_valid) & border).any(), "GRID_TRUNCATES_CUBE")
        pairs.append(dict(left=a_meta["arcfile"], right=b_meta["arcfile"],
                          grids=[blocks(np, (x, y), a, b, phase, policy)
                                 for phase in policy["blockOriginsArcsec"]]))
    report = dict(schema="BKL046_M8_MUSE_COMMON_SKY_RESULT_V1", protocolSha256=POLICY_SHA,
                  labSegmentBSha256=CURVE_SHA, cubes=[meta for _, meta in projections], pairs=pairs,
                  vphasObservationUsedAsReference=False, absoluteCalibrationAccepted=False,
                  independentFields=1, scientificClosures=0, nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))