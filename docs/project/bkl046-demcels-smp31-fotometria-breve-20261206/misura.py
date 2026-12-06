"""Measure masked native N662 aperture fluxes and calibrate against disjoint Gaia stars."""
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.io.fits.verify import VerifyWarning
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np

DETECTORS = "532194c15c22f6fb48262a9f007b8957b798ec124f6f72f791a784d4d07c6bbd"
ACQUISITION = "b722e14806faf6282ffe1a4a6b764ac1e43f2016be0c71c193befe1436f4b0c9"
RADII = (.75, 1.5, 2.5, 3.5)
OBJECT = SkyCoord(77.3342916667, -67.7903333333, unit="deg")
ANNULUS = (5, 7)


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name}: fingerprint differs")
    return data


def prepare(directory, record):
    image = record["scienceDetector"]
    quality = record["fullMask"]
    mask_index = record["detectorsContainingSource"][0]["actualFitsHduIndex"]
    buf = io.BytesIO(pinned(directory / image["name"], image["sha256"]))
    mask_buf = io.BytesIO(pinned(directory / quality["name"], quality["sha256"]))
    with fits.open(buf, memmap=False) as stack, fits.open(mask_buf, memmap=False) as flags:
        science = stack[1]
        q = flags[mask_index]
        if (q.header["CCDNUM"] != science.header["CCDNUM"] or q.header["EXTNAME"] != science.header["EXTNAME"]
                or flags[0].header["EXPNUM"] != stack[0].header["EXPNUM"]):
            raise ValueError("Mask, science chip or exposure differ")
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=FITSFixedWarning, message=".*datfix.*")
            warnings.filterwarnings("ignore", category=VerifyWarning, message="The following header keyword is invalid.*")
            wcs = WCS(science.header, fobj=stack).celestial
        return np.asarray(science.data, np.float64), np.asarray(q.data), wcs, float(stack[0].header["EXPTIME"])


def measure(frame, source, radii):
    image, dq, wcs, seconds = frame
    x, y = map(float, wcs.world_to_pixel(source))
    xx, yy = np.meshgrid(round(x) + np.arange(-31, 32), round(y) + np.arange(-31, 32))
    if xx.min() < 0 or yy.min() < 0 or xx.max() >= image.shape[1] or yy.max() >= image.shape[0]:
        raise ValueError("Source too close to CCD edge")
    counts, mask = image[yy, xx], dq[yy, xx]
    valid = np.isfinite(counts) & (mask == 0)
    east, north = source.spherical_offsets_to(wcs.pixel_to_world(xx, yy))
    radius = np.hypot(east.arcsec, north.arcsec)
    sky = counts[(radius >= ANNULUS[0]) & (radius <= ANNULUS[1]) & valid]
    if len(sky) < 400:
        raise ValueError("Sky annulus has fewer than 400 clean pixels")
    background = float(np.median(sky))
    sky_sigma = float(1.4826 * np.median(np.abs(sky - background)))
    weights = np.zeros((len(radii), *counts.shape))
    steps = (np.arange(5) + .5) / 5 - .5
    for dx in steps:
        for dy in steps:
            east, north = source.spherical_offsets_to(wcs.pixel_to_world(xx + dx, yy + dy))
            radius = np.hypot(east.arcsec, north.arcsec)
            weights += radius < np.asarray(radii)[:, None, None]
    weights /= len(steps)**2
    measured = []
    for r, aperture in zip(radii, weights, strict=True):
        good = aperture * valid
        support = float(np.sum(good) / np.sum(aperture))
        # Never extrapolate masked source pixels into a flux.
        net = float(np.sum(np.where(valid, counts - background, 0) * good))
        error = float(sky_sigma * np.sqrt(np.sum(good**2)))
        measured.append({
            "radiusArcsec": r, "dqZeroWeightedFraction": support, "netFluxPerSecond": net / seconds,
            "skyScatterPerSecond": error / seconds, "skyMedian": background,
            "eligibleForPhotometricComparison": bool(support >= .995 and net > 10 * error and error > 0),
        })
    return measured


def compare(rows, training, holdout):
    baseline, *others = rows
    lookup = {name: baseline["stars"][name]["netFluxPerSecond"] for name in training | holdout
              if baseline["stars"].get(name, {}).get("eligibleForPhotometricComparison")}
    for row in [baseline, *others]:
        ratios = {name: row["stars"][name]["netFluxPerSecond"] / reference for name, reference in lookup.items()
                  if row["stars"].get(name, {}).get("eligibleForPhotometricComparison")}
        use = [ratios[name] for name in sorted(training & ratios.keys())]
        if len(use) < 3:
            row["relativeComparisonFailure"] = "Fewer than three training stars usable in exposure and reference"
            continue
        scale = float(np.median(use))
        held = {name: ratios[name] / scale - 1 for name in sorted(holdout & ratios.keys())}
        row["relativeScaleFromTrainingStars"] = scale
        row["usableTrainingStars"] = len(use)
        row["heldOutFractionalFluxResidualBySourceId"] = held
        row["normalizedObjectPerSecond"] = [
            {"radiusArcsec": item["radiusArcsec"], "netFluxPerSecondAtReferenceScale":
             item["netFluxPerSecond"] / scale, "eligible": item["eligibleForPhotometricComparison"]}
            for item in row["object"]
        ]


def main(directory, historical, gaia_dir, gaia_driver, helper_digest, output):
    detector = json.loads(pinned(historical, DETECTORS))
    pairlist = json.loads(pinned(gaia_dir / "acquisizione-completa.json", ACQUISITION))
    item, = [f for f in pairlist["fields"] if f["target"] == "LMC-SMP-31"]
    pivot = item["catalog"]
    sample = pinned(gaia_dir / pivot["name"], pivot["sha256"])
    pinned(gaia_driver, helper_digest)
    chooser = runpy.run_path(str(gaia_driver))["select"]
    _, options = chooser(sample, OBJECT)
    stars = sorted((name, point) for name, _, point in options if point.separation(OBJECT).arcsec >= 10)
    training = {row[0] for row in stars[::2]}
    holdout = {row[0] for row in stars[1::2]}
    if len(training) < 3 or len(holdout) < 2:
        raise ValueError("Insufficient segregated stellar references")
    outputs = []
    qualified_inputs = [r for r in detector["observations"] if r["exposureSeconds"] < 800]
    assert len(qualified_inputs) == 7 and all("measurement" in r for r in qualified_inputs)
    for record in qualified_inputs:
        frame = prepare(directory, record)
        if frame[3] != record["exposureSeconds"] and abs(frame[3] - record["exposureSeconds"]) > 1e-4:
            raise ValueError("Exposure duration mismatch")
        object_flux = measure(frame, OBJECT, RADII)
        matched = {}
        for name, point in stars:
            try:
                matched[name], = measure(frame, point, (2.5,))
            except ValueError as exc:
                matched[name] = {"failure": str(exc)}
        outputs.append({"observation": record["observation"], "exposureSeconds": frame[3],
                        "chip": record["measurement"]["chip"], "object": object_flux, "stars": matched})
    short = [row for row in outputs if row["exposureSeconds"] == 30]
    other = [row for row in outputs if row["exposureSeconds"] != 30]
    compare(short + other, training, holdout)
    result = {
        "schema": "BKL046_SMP31_NATIVE_N662_SHORT_RELATIVE_APERTURE_PHOTOMETRY_V1",
        "detectorReportSha256": DETECTORS, "gaiaManifestSha256": ACQUISITION, "gaiaSelectionCodeSha256": helper_digest,
        "outerBackgroundAnnulusArcsec": ANNULUS, "apertureRadiiArcsec": RADII,
        "trainingGaiaIds": sorted(training), "holdoutGaiaIds": sorted(holdout),
        "relativeReferenceObservation": short[0]["observation"], "shortFrames": short, "otherExposure": other,
        "absoluteFluxCalibrated": False, "stackExactInputJoinVerified": False, "scientificClosure": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    root, historical, gaia_dir, helper, helper_digest, output = sys.argv[1:]
    main(Path(root), Path(historical), Path(gaia_dir), Path(helper), helper_digest, Path(output))

