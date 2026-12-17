"""Compare projected DeMCELS counts with H-alpha STIS profile candidates."""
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

ACQUISITION = "f9c79e81407ee7b37f48ad9a35169fac00feafd65e65ac8a2a5b194fc59e296e"
PROFILES = "8523f907f4337b613754f0361eab1074c6412cd0e81fdc2362ee890be43eb709"
EDGES = np.linspace(-4, 4, 41)
CENTERS = (EDGES[1:] + EDGES[:-1]) / 2
CORE = np.abs(CENTERS) <= 1.5
WINGS = (np.abs(CENTERS) > 1.5) & (np.abs(CENTERS) <= 3.5)
WIDTHS = np.linspace(.4, 2.4, 41)
SHIFTS = np.linspace(-.75, .75, 31)
CROSS = (2.0, 3.0)


def pinned(path, digest, length=None):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest or (length is not None and len(raw) != length):
        raise ValueError(f"{path.name}: fingerprint differs")
    return raw


def project(data, wcs, source, angle, cross):
    xc, yc = wcs.world_to_pixel(source)
    offsets = np.arange(-24, 25)
    xx, yy = np.meshgrid(round(float(xc)) + offsets, round(float(yc)) + offsets)
    if xx.min() < 0 or yy.min() < 0 or xx.max() >= data.shape[1] or yy.max() >= data.shape[0]:
        raise ValueError("49-pixel background support outside cutout")
    pixels = data[yy, xx]
    east, north = source.spherical_offsets_to(wcs.pixel_to_world(xx, yy))
    radius = np.hypot(east.arcsec, north.arcsec)
    ring = pixels[(radius >= 5) & (radius <= 6) & np.isfinite(pixels)]
    if len(ring) < 70:
        raise ValueError("Background annulus has insufficient finite pixels")
    bkg = np.median(ring)
    theta = np.deg2rad(angle)
    subgrid = (np.arange(7) + .5) / 7 - .5
    support = np.zeros_like(CENTERS)
    valid = np.zeros_like(CENTERS)
    values = np.zeros_like(CENTERS)
    finite = np.isfinite(pixels)
    for dx in subgrid:
        for dy in subgrid:
            east, north = source.spherical_offsets_to(wcs.pixel_to_world(xx + dx, yy + dy))
            along = east.arcsec * np.sin(theta) + north.arcsec * np.cos(theta)
            across = east.arcsec * np.cos(theta) - north.arcsec * np.sin(theta)
            kept = np.abs(across) <= cross
            good = kept & finite
            support += np.histogram(along[kept], bins=EDGES)[0]
            valid += np.histogram(along[good], bins=EDGES)[0]
            values += np.histogram(along[good], bins=EDGES, weights=(pixels[good] - bkg))[0]
    if np.min(support[CORE | WINGS]) <= 0 or np.min(valid[CORE | WINGS] / support[CORE | WINGS]) < .8:
        raise ValueError("Finite subpixel coverage below 80 percent")
    average = np.divide(values, valid, out=np.zeros_like(values), where=valid > 0)
    if not np.max(average[CORE]) > 0:
        raise ValueError("No positive signal in the projection core")
    return average, float(np.min(valid[CORE | WINGS] / support[CORE | WINGS]))


def templates(window):
    offsets = np.asarray(window["spatialOffsetsArcsec"])
    intensity = np.asarray(window["continuumRemovedProfile"])
    quadrature = (np.arange(5) + .5) / 5 * np.diff(EDGES)[0] - np.diff(EDGES)[0] / 2
    distance = (CENTERS[None, :, None, None] + quadrature[None, None, :, None]
                - SHIFTS[:, None, None, None] - offsets[None, None, None, :])
    sigma = WIDTHS[:, None, None, None, None] / np.sqrt(8 * np.log(2))
    basis = np.exp(-.5 * (distance[None, :, :, :, :] / sigma)**2)
    return (basis @ intensity).mean(axis=-1)


def fit(projected, forms):
    shape = forms[..., CORE]
    centered = shape - shape.mean(axis=-1, keepdims=True)
    observed = projected[CORE]
    total = np.sum(centered**2, axis=-1)
    scale = np.divide(centered @ (observed - observed.mean()), total,
                      out=np.zeros_like(total), where=total > 0)
    offset = observed.mean() - scale * shape.mean(axis=-1)
    model = scale[..., None] * forms + offset[..., None]
    error = np.mean((model[..., CORE] - observed)**2, axis=-1)
    error[scale <= 0] = np.inf
    if not np.any(np.isfinite(error)):
        raise ValueError("No positive scale on the fitted core")
    wi, si = np.unravel_index(int(np.argmin(error)), error.shape)
    peak = float(np.max(observed))
    wing = float(np.sqrt(np.mean((model[wi, si, WINGS] - projected[WINGS])**2)) / peak)
    return {
        "widthArcsec": float(WIDTHS[wi]), "shiftArcsec": float(SHIFTS[si]),
        "widthAtBoundary": bool(wi in (0, len(WIDTHS) - 1)),
        "shiftAtBoundary": bool(si in (0, len(SHIFTS) - 1)),
        "coreRmsRelativeToObservedPeak": float(np.sqrt(error[wi, si]) / peak),
        "heldOutWingRmsRelativeToObservedPeak": wing,
    }


def compare_target(item, profile, directory):
    source = SkyCoord(*item["hstTargetJ2000"], unit=("hourangle", "deg"))
    models = {}
    for exposure in profile["profiles"]:
        for window in exposure["windows"]:
            bounds = tuple(window["windowAngstrom"])
            if bounds in {(6557, 6572), (6555, 6577)} and "continuumRemovedProfile" in window:
                models[(exposure["file"], bounds)] = templates(window)
    cases = []
    for tile, products in item["demcelsTiles"].items():
        for product in products:
            path = directory / "fits" / item["target"] / product["file"]
            raw = pinned(path, product["sha256"], product["bytes"])
            with fits.open(io.BytesIO(raw), memmap=False) as stack:
                data = np.asarray(stack[0].data, dtype=np.float64)
                with warnings.catch_warnings():
                    warnings.filterwarnings("ignore", category=FITSFixedWarning, message=".*datfix.*")
                    wcs = WCS(stack[0].header, fobj=stack).celestial
            for cross in CROSS:
                case = {"tile": tile, "product": product["file"], "crossHalfWidthArcsec": cross,
                        "fits": []}
                try:
                    projected, coverage = project(data, wcs, source, profile["directAxisAngle"], cross)
                    case.update(projection=projected.tolist(), minFiniteCoverage=coverage)
                    for (reference, window), model in models.items():
                        row = {"reference": reference, "windowAngstrom": window}
                        try:
                            row.update(fit(projected, model))
                        except ValueError as exc:
                            row["failure"] = str(exc)
                        case["fits"].append(row)
                except ValueError as exc:
                    case["failure"] = str(exc)
                cases.append(case)
    return {"target": item["target"], "axisPositionAngleDegrees": profile["directAxisAngle"], "cases": cases}


def main(directory, acquisition, profiles, output):
    acq = json.loads(pinned(acquisition, ACQUISITION))
    spatial = json.loads(pinned(profiles, PROFILES))
    by_target = {row["target"]: row for row in spatial["controls"]}
    results = [compare_target(item, by_target[item["target"]], directory) for item in acq["report"]]
    report = {
        "schema": "BKL046_DEMCELS_EIGHT_PROJECTED_PROFILE_TRANSFER_V1",
        "acquisitionSha256": ACQUISITION, "profileSha256": PROFILES,
        "projectionEdgesArcsec": EDGES.tolist(), "subpixelsPerAxis": 7,
        "coreHalfWidthArcsec": 1.5, "heldOutWingOuterArcsec": 3.5,
        "widthRangeArcsec": [float(WIDTHS.min()), float(WIDTHS.max())],
        "shiftRangeArcsec": [float(SHIFTS.min()), float(SHIFTS.max())],
        "scientificClosure": False, "absoluteTwoDimensionalPsf": False,
        "targets": results,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
