"""Use stellar covariance to propagate the short N662 image to its long counterpart."""
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import warnings

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np
from scipy.ndimage import shift
from scipy.signal import fftconvolve

ACQUISITION = "b722e14806faf6282ffe1a4a6b764ac1e43f2016be0c71c193befe1436f4b0c9"
STARS = "728d9e6febd710e5785b6b7bbf5a8cc31dbb3ba01953cde13de9a0e40ca37574"


def read(path, digest, length=None):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest or (length is not None and len(raw) != length):
        raise ValueError(f"{path.name}: fingerprint differs")
    return raw


def image(directory, entry):
    raw = read(directory / entry["name"], entry["sha256"], entry["bytes"])
    with fits.open(io.BytesIO(raw), memmap=False) as stack:
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=FITSFixedWarning, message=".*datfix.*")
            wcs = WCS(stack[0].header, fobj=stack).celestial
        return np.asarray(stack[0].data, np.float64), wcs


def pixels(source, a, b):
    short, short_wcs = a
    long, long_wcs = b
    x, y = map(float, long_wcs.world_to_pixel(source))
    xx, yy = np.meshgrid(round(x) + np.arange(-35, 36), round(y) + np.arange(-35, 36))
    if (xx.min() < 0 or yy.min() < 0 or xx.max() >= min(short.shape[1], long.shape[1])
            or yy.max() >= min(short.shape[0], long.shape[0])):
        raise ValueError("No matching image margin")
    check = (slice(0, None, 35), slice(0, None, 35))
    sample = long_wcs.pixel_to_world(xx[check], yy[check])
    x_short, y_short = short_wcs.world_to_pixel(sample)
    agreement = float(np.max(np.hypot(x_short - xx[check], y_short - yy[check])))
    if agreement > .02:
        raise ValueError("Relative WCS exceeds 0.02 detector pixel")
    short_stamp, long_stamp = short[yy, xx], long[yy, xx]
    if not (np.all(np.isfinite(short_stamp)) and np.all(np.isfinite(long_stamp))):
        raise ValueError("Nonfinite pixels in registered test stamps")
    off = source.spherical_offsets_to(long_wcs.pixel_to_world(xx, yy))
    radius = np.hypot(off[0].arcsec, off[1].arcsec)
    core = radius <= 1.5
    wings = (radius > 1.5) & (radius <= 3.5)
    ring = (radius >= 5) & (radius <= 6)
    short_stamp = short_stamp - np.median(short_stamp[ring])
    long_stamp = long_stamp - np.median(long_stamp[ring])
    center = long_wcs.pixel_to_world(x, y)
    ax = center.spherical_offsets_to(long_wcs.pixel_to_world(x + 1, y))
    ay = center.spherical_offsets_to(long_wcs.pixel_to_world(x, y + 1))
    jac = np.array([[ax[0].arcsec, ay[0].arcsec], [ax[1].arcsec, ay[1].arcsec]])
    return short_stamp, long_stamp, core, wings, jac, agreement


def kernel(cov):
    eigen = np.linalg.eigvalsh(cov)
    if eigen[0] <= 0:
        raise ValueError("Stellar covariance difference is not positive definite")
    size = int(np.ceil(5 * np.sqrt(eigen[-1])))
    yy, xx = np.mgrid[-size:size + 1, -size:size + 1]
    sub = (np.arange(5) + .5) / 5 - .5
    output = np.zeros_like(yy, dtype=np.float64)
    inverse = np.linalg.inv(cov)
    for dx in sub:
        for dy in sub:
            points = np.stack((xx + dx, yy + dy), axis=-1)
            q = np.einsum("...i,ij,...j->...", points, inverse, points)
            output += np.exp(-.5 * q)
    return output / output.sum()


def assess(v, truth, core, wings):
    design = np.column_stack((v[core], np.ones(np.count_nonzero(core))))
    gain, offset = np.linalg.lstsq(design, truth[core], rcond=None)[0]
    peak = float(np.max(truth[core]))
    if gain <= 0 or peak <= 0:
        raise ValueError("No positive core estimate for gain or observed peak")
    residual = truth - (gain * v + offset)
    rms = lambda mask: float(np.sqrt(np.mean(residual[mask]**2)) / peak)
    return {"coreRmsRelativeToLongPeak": rms(core), "heldOutWingRmsRelativeToLongPeak": rms(wings),
            "fitScale": float(gain), "fitOffset": float(offset)}


def fit_transfer(short, long, core, wings, jac, differences, shifts):
    cov = np.median(differences, axis=0)
    inv = np.linalg.inv(jac)
    cov_pixel = inv @ cov @ inv.T
    dx, dy = np.median(shifts, axis=0)
    aligned = shift(short, shift=(dy, dx), order=3, mode="nearest")
    base = assess(aligned, long, core, wings)
    response = kernel(cov_pixel)
    yy, xx = np.where(core | wings)
    margin = min(xx.min(), yy.min(), short.shape[1] - 1 - xx.max(), short.shape[0] - 1 - yy.max())
    required = max(response.shape) // 2 + 2 + int(np.ceil(max(abs(dx), abs(dy))))
    if margin < required:
        raise ValueError("Kernel and interpolation support exceeds image margin")
    broadened = fftconvolve(aligned, response, mode="same")
    transfer = assess(broadened, long, core, wings)
    return {
        "covarianceSkyArcsec2": cov.tolist(), "eigenvaluesSkyArcsec2": np.linalg.eigvalsh(cov).tolist(),
        "stellarTranslationPixelsXY": [float(dx), float(dy)], "availableMarginPixels": int(margin),
        "requiredMarginPixels": required, "alignedUnbroadened": base,
        "stellarBroadening": transfer,
        "wingRmsChange": transfer["heldOutWingRmsRelativeToLongPeak"] - base["heldOutWingRmsRelativeToLongPeak"],
    }


def compare(directory, field, pair, group):
    a = image(directory, pair["images"]["short"])
    b = image(directory, pair["images"]["long"])
    source = SkyCoord(*field["positionDegrees"], unit="deg")
    short, long, core, wings, jac, agreement = pixels(source, a, b)
    stars = [row for row in group["samples"] if all("covarianceSkyArcsec2" in row[key] for key in ("short", "long"))]
    differences = np.array([np.array(row["long"]["covarianceSkyArcsec2"]) -
                            np.array(row["short"]["covarianceSkyArcsec2"]) for row in stars])
    offsets = np.array([np.array(row["long"]["centroidXY"]) - np.array(row["short"]["centroidXY"]) for row in stars])
    row = {
        "target": field["target"], "tile": pair["tile"], "stellarPairs": len(stars),
        "individualDifferencesPositiveDefinite": int(np.count_nonzero(np.linalg.eigvalsh(differences)[:, 0] > 0)),
        "maxWcsMismatchPixels": agreement, "corePixels": int(core.sum()), "heldOutWingPixels": int(wings.sum()),
    }
    try:
        row["allStars"] = fit_transfer(short, long, core, wings, jac, differences, offsets)
    except ValueError as exc:
        row["failure"] = str(exc)
    omitted = []
    for i, star in enumerate(stars):
        keep = np.arange(len(stars)) != i
        entry = {"omittedGaiaSourceId": star["sourceId"]}
        try:
            entry.update(fit_transfer(short, long, core, wings, jac, differences[keep], offsets[keep]))
        except ValueError as exc:
            entry["failure"] = str(exc)
        omitted.append(entry)
    return row | {"leaveOneStarOut": omitted}


def main(directory, acquisition, stars, output):
    fields = json.loads(read(acquisition, ACQUISITION))["fields"]
    stellar = json.loads(read(stars, STARS))
    matching = {(row["target"], row["tile"]): row for row in stellar["groups"]}
    groups = []
    for field in fields:
        for pair in field["pairs"]:
            try:
                groups.append(compare(directory, field, pair, matching[(field["target"], pair["tile"])]))
            except ValueError as exc:
                groups.append({"target": field["target"], "tile": pair["tile"], "failure": str(exc)})
    result = {
        "schema": "BKL046_DEMCELS_N662_STELLAR_COVARIANCE_2D_TRANSFER_V1",
        "acquisitionSha256": ACQUISITION, "stellarCovarianceReportSha256": STARS, "groups": groups,
        "usesOnlyStarsForWarpAndKernel": True, "coreFitRadiusArcsec": 1.5,
        "heldOutWingsArcsec": [1.5, 3.5],
        "astrophysicalCauseIdentified": False, "scientificClosure": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))

