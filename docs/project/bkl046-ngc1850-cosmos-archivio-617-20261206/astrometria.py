"""Register two COSMOS field images using public Gaia DR3 positions."""
import csv
import hashlib
from itertools import product
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
import astropy.units as u
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.spatial import cKDTree

GAIA = "e818c70128bb4642f0c658078ac91bbc1d6dbd0331e5a2171426386a970de568"
FILES = {
    "c4c_210105_032851_ori.fits.fz": "b77d44e2b9aa6193d568eb531190b8f9a33b5dab1350408f8ad81365a657981b",
    "c4c_210105_033156_ori.fits.fz": "967a2680156bc0c3b970db68b49a16a804e314d2722efbe5a43b1852ec165bf5",
}
TARGET = 4661271076597871488
FIELD = SkyCoord(77.08642*u.deg, -68.74222*u.deg)
DETECTOR_CENTER = np.array([1023.5, 1023.5])


def pinned(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Different pin for {path.name}")
    return path


def peaks(frame):
    image = np.hstack([hdu.data[:, :1024].astype(float) for hdu in frame[1:]])
    background = gaussian_filter(image, 12)
    high = gaussian_filter(image - background, 1)
    yy, xx = np.where((maximum_filter(high, size=9) == high) & (high > 10))
    best = np.argsort(high[yy, xx])[::-1]
    result = []
    for i in best:
        x, y = xx[i], yy[i]
        if min(x, y, image.shape[1]-1-x, image.shape[0]-1-y, abs(x-1023.5)) < 12:
            continue
        chunk = image[y-3:y+4, x-3:x+4]
        weight = np.maximum(0, chunk - np.median(chunk))
        if not np.isfinite(weight.sum()) or weight.sum() <= 0:
            continue
        local_y, local_x = np.indices(chunk.shape) - 3
        result.append([x + (local_x*weight).sum()/weight.sum(), y + (local_y*weight).sum()/weight.sum()])
        if len(result) == 360:
            break
    return np.array(result)


def project(sources, time):
    delta = time.jyear - 2016.
    ra = np.array([float(r["ra"]) for r in sources])
    dec = np.array([float(r["dec"]) for r in sources])
    pmra = np.array([float(r["pmra"] or 0) for r in sources])
    pmdec = np.array([float(r["pmdec"] or 0) for r in sources])
    sky = SkyCoord((ra + delta*np.nan_to_num(pmra)/3.6e6/np.cos(np.deg2rad(dec)))*u.deg,
                   (dec + delta*np.nan_to_num(pmdec)/3.6e6)*u.deg)
    offsets = sky.transform_to(FIELD.skyoffset_frame())
    return np.column_stack((offsets.lon.arcsec, offsets.lat.arcsec))


def associate(tree, points, max_error):
    d, j = tree.query(points, distance_upper_bound=max_error)
    ordered = np.argsort(d)
    picked = {}
    for i in ordered[np.isfinite(d[ordered])]:
        picked.setdefault(int(j[i]), int(i))
    indices = np.array(list(picked.values()), dtype=int)
    matches = np.array(list(picked.keys()), dtype=int)
    return indices, matches


def coarse(points, measured, fit, extra_angle):
    coordinates = points[fit][:160]
    candidates = []
    tree = cKDTree(measured[:210])
    for angle, parity in product(range(0, 360, 2), (-1, 1)):
        theta = np.deg2rad(angle + extra_angle)
        c, s = np.cos(theta), np.sin(theta)
        matrix = np.array([[c, s], [-s*parity, c*parity]]) / .29
        predicted = coordinates @ matrix + DETECTOR_CENTER
        delta = (measured[:120, None] - predicted[None]).reshape(-1, 2)
        delta = delta[np.max(abs(delta), axis=1) < 900]
        grid = np.rint(delta/10).astype(int) + 91
        encoded = grid[:, 0]*183 + grid[:, 1]
        frequency = np.bincount(encoded, minlength=183*183)
        for bin_id in np.argpartition(frequency, -2)[-2:]:
            shift = np.median(delta[encoded == bin_id], axis=0)
            a, _ = associate(tree, predicted + shift, 13)
            candidates.append((len(a), matrix, DETECTOR_CENTER + shift))
    return max(candidates, key=lambda x:x[0])[1:]


def terms(offsets, order):
    x, y = (offsets / 300).T
    values = [np.ones_like(x), x, y]
    if order == 2:
        values += [x*x, x*y, y*y]
    return np.column_stack(values)


def solve(offsets, measured, fit, extra_angle):
    tree = cKDTree(measured)
    matrix, shift = coarse(offsets, measured, fit, extra_angle)
    estimated = offsets @ matrix + shift
    for radius, order in ((13, 1), (7, 1), (4.5, 1), (3.4, 2), (2.5, 2)):
        i, j = associate(tree, estimated[fit], radius)
        if len(i) < 30:
            raise ValueError(f"Insufficient training matches at {radius} pixels: {len(i)}")
        selected = fit[i]
        coefficients = np.linalg.lstsq(terms(offsets[selected], order), measured[j], rcond=None)[0]
        estimated = terms(offsets, order) @ coefficients
    return coefficients, estimated, selected


def main(root, output):
    with pinned(root / "gaia-noirlab-box.csv", GAIA).open(newline="", encoding="utf-8") as f:
        sources = list(csv.DictReader(f))
    target_pin = "2cd2592eddda36e990b8255d830d47cf96915212b1ac68d5d2e87b7d5c5b1b44"
    with pinned(root / "gaia-617.csv", target_pin).open(newline="", encoding="utf-8") as f:
        target_row, = csv.DictReader(f)
    if int(target_row["source_id"]) != TARGET:
        raise ValueError("Wrong Gaia target")
    sources.append(target_row)
    ids = np.array([int(r["source_id"]) for r in sources], dtype=np.int64)
    where = np.flatnonzero(ids == TARGET)
    target_idx = int(where[0]) if len(where) else None
    fit = np.flatnonzero(ids % 5 != 0)
    test = np.flatnonzero(ids % 5 == 0)
    if target_idx is not None:
        fit = fit[fit != target_idx]
        test = test[test != target_idx]
    rows = []
    for name, digest in FILES.items():
        with fits.open(pinned(root / name, digest)) as frame:
            coords = project(sources, Time(frame[0].header["DATE-OBS"]))
            measured = peaks(frame)
            c, prediction, selected = solve(coords, measured, fit, float(frame[0].header["GCCROTAT"]))
            ti, tj = associate(cKDTree(measured), prediction[test], 2.5)
            if len(ti) < 12:
                raise ValueError(f"Too few held-out identifications: {len(ti)}")
            distances = np.linalg.norm(prediction[test[ti]]-measured[tj], axis=1)
            if np.median(distances) > 1:
                raise ValueError("Held-out residual too large")
            target = prediction[target_idx].tolist() if target_idx is not None else None
            rows.append(dict(file=name, sha256=digest, detectionCount=len(measured),
                             trainingMatches=len(selected), heldOutMatches=len(ti),
                             heldOutMedianPixel=float(np.median(distances)),
                             heldOutP90Pixel=float(np.percentile(distances, 90)),
                             targetXY=target, plateCoefficients=c.tolist()))
    if any(r["targetXY"] is None for r in rows):
        raise ValueError("Target not present in the input Gaia slice")
    result = dict(schema="BKL046_COSMOS_617_FIELD_ASTROMETRY_V1", catalogSha256=GAIA,
                  catalogRows=len(sources) - 1, targetCatalogSha256=target_pin, targetExcludedFromFit=True, frames=rows,
                  slitRegistered=False, spectrumQualified=False)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
