"""Test SMP31 aperture recovery by applying measured long-exposure masks to short frames."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np
from scipy.ndimage import map_coordinates

DETECTORS = "532194c15c22f6fb48262a9f007b8957b798ec124f6f72f791a784d4d07c6bbd"
PHOTOMETRY = "5784037834a7fc4d08176d0a069cfe2aa2fde1db09f61f43cc6b9a42ab7ecb6a"
SHORT_REPORT = "28c58bcd1e0bd9e07a1f4de9ed6fec28651d89bee9fe7a4c3ad7c915e07d7135"
SOURCE = SkyCoord(77.3342916667, -67.7903333333, unit="deg")
RADII = (1.5, 2.5, 3.5)


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: fingerprint differs")
    return value


def grid(wcs, matrix_shape):
    x, y = map(float, wcs.world_to_pixel(SOURCE))
    xx, yy = np.meshgrid(round(x) + np.arange(-35, 36), round(y) + np.arange(-35, 36))
    ny, nx = matrix_shape
    if xx.min() < 0 or yy.min() < 0 or xx.max() >= nx or yy.max() >= ny:
        raise ValueError("Source has insufficient native detector margin")
    return xx, yy


def load_short(directory, row, scale, prepare):
    pix, dq, wcs, seconds = prepare(directory, row)
    xx, yy = grid(wcs, pix.shape)
    sky = wcs.pixel_to_world(xx, yy)
    r = SOURCE.separation(sky).arcsec
    raw = pix[yy, xx]
    valid = (dq[yy, xx] == 0) & np.isfinite(raw)
    bg = float(np.median(raw[(r >= 5) & (r <= 7) & valid]))
    if np.count_nonzero((r >= 5) & (r <= 7) & valid) < 400:
        raise ValueError("Short reference lacks sufficient background support")
    intensity = (raw - bg) / (seconds * scale)
    weights = np.zeros((len(RADII), *xx.shape))
    steps = (np.arange(5) + .5) / 5 - .5
    for dx in steps:
        for dy in steps:
            dist = SOURCE.separation(wcs.pixel_to_world(xx + dx, yy + dy)).arcsec
            weights += dist < np.asarray(RADII)[:, None, None]
    weights /= len(steps)**2
    return {
        "obs": row["observation"], "wcs": wcs, "sky": sky, "r": r, "intensity": intensity,
        "valid": valid, "firstPixel": [int(xx.min()), int(yy.min())], "weights": weights,
    }


def load_long_mask(directory, row):
    mask = row["fullMask"]
    # Rehash the archived whole mask before interpreting the selected CCD.
    checked(directory / mask["name"], mask["sha256"])
    index = row["detectorsContainingSource"][0]["actualFitsHduIndex"]
    with fits.open(directory / mask["name"], memmap=False) as stack:
        hdu = stack[index]
        if hdu.header["CCDNUM"] != row["measurement"]["ccdnum"]:
            raise ValueError("Selected detector differs")
        wcs = WCS(hdu.header, fobj=stack).celestial
        xx, yy = grid(wcs, hdu.data.shape)
        return wcs, np.asarray(hdu.data)[yy, xx], (int(xx.min()), int(yy.min()))


def project_mask(sky, packed):
    wcs, dq, (x0, y0) = packed
    x, y = wcs.world_to_pixel(sky)
    method = np.stack((y-y0, x-x0))
    flags = map_coordinates(dq, method, order=0, mode="constant", cval=-1)
    if np.any(~np.isin(flags, np.arange(-1, 9))):
        raise ValueError("Projected flags outside the observed enumeration")
    return flags


def project_template(target, reference):
    x, y = reference["wcs"].world_to_pixel(target["sky"])
    x0, y0 = reference["firstPixel"]
    coords = np.stack((y-y0, x-x0))
    values = map_coordinates(np.where(reference["valid"], reference["intensity"], 0), coords, order=1, mode="constant")
    coverage = map_coordinates(reference["valid"].astype(float), coords, order=1, mode="constant")
    return values, coverage > .999


def assess(target, projected, valid, flags):
    data = target["intensity"]
    radius = target["r"]
    visible = target["valid"] & (flags != 3) & (flags != 4) & (flags >= 0)
    has_template = valid & np.isfinite(projected)
    used = visible & has_template & (radius > 1.5) & (radius <= 3.5)
    if np.count_nonzero(used) < 30:
        raise ValueError("Fewer than 30 unflagged pixels in the fitting annulus")
    y, x = data[used], projected[used]
    gain = float(np.dot(x, y) / np.dot(x, x))
    if not gain > 0:
        raise ValueError("No positive template coefficient from the visible annulus")
    results = []
    for ap, weights in zip(RADII, target["weights"], strict=True):
        keep = (weights > 0) & target["valid"]
        affected = keep & ~visible
        usable = weights[keep].sum() / weights.sum()
        truth = float(weights[keep] @ data[keep])
        known = float(weights[keep & visible] @ data[keep & visible])
        if usable < .995 or np.any(affected & ~has_template) or truth <= 0:
            results.append({"radiusArcsec": ap, "failure": "Incomplete aperture truth or template support"})
            continue
        template_flux = float(weights[affected] @ projected[affected])
        restored = known + gain * template_flux
        fixed = known + template_flux
        results.append({
            "radiusArcsec": ap, "maskedAreaFraction": float(weights[affected].sum() / weights[keep].sum()),
            "trueShortApertureFlux": truth, "maskedOnlyFlux": known, "estimatedFluxFromTemplate": restored,
            "maskedOnlyFractionalError": known / truth - 1, "recoveredFractionalError": restored / truth - 1,
            "estimatedFluxFromFixedStellarScale": fixed, "fixedStellarScaleFractionalError": fixed / truth - 1,
        })
    return {
        "fittedPixels": int(np.count_nonzero(used)), "templateScale": gain, "apertures": results,
    }


def main(detector_dir, detector_report, photometry, photometry_report, output):
    values = json.loads(checked(detector_report, DETECTORS))["observations"]
    calibr = json.loads(checked(photometry_report, SHORT_REPORT))["shortFrames"]
    checked(photometry, PHOTOMETRY)
    prepare = runpy.run_path(str(photometry))["prepare"]
    scale = {row["observation"]: row["relativeScaleFromTrainingStars"] for row in calibr}
    short = [load_short(detector_dir, row, scale[row["observation"]], prepare)
             for row in values if row["exposureSeconds"] == 30]
    long = [(row["observation"], load_long_mask(detector_dir, row)) for row in values if row["exposureSeconds"] == 800]
    assert len(short) == 6 and len(long) == 8
    results = []
    for target in short:
        independent = [ref for ref in short if ref["obs"] != target["obs"]]
        for reference in independent:
            tpl, valid = project_template(target, reference)
            for exposure, packed in long:
                flags = project_mask(target["sky"], packed)
                result = {"observedShort": target["obs"], "independentShortTemplate": reference["obs"],
                          "appliedLongQualityMask": exposure}
                try:
                    result.update(assess(target, tpl, valid, flags))
                except ValueError as exc:
                    result["failure"] = str(exc)
                results.append(result)
    report = {
        "schema": "BKL046_SMP31_REAL_LONG_MASK_SHORT_FLUX_RECOVERY_V1",
        "detectorReportSha256": DETECTORS, "photometryReportSha256": SHORT_REPORT,
        "scienceComparison": "Artificial hiding on measured short exposures; real long data supply saturation and bleed geometry only.",
        "shortPoses": len(short), "actualLongMasks": len(long), "runs": len(results),
        "usesIndependentShortTemplates": True, "psfMatchedAcrossShorts": False,
        "nativeLongRecovered": False, "scientificClosure": False, "results": results,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))

