"""Astrometric translation of an ESO MUSE cutout, tested on held-out Gaia stars."""

import hashlib
import json
from pathlib import Path
import sys
import warnings

FIELD_PIN = "ff1a148739eef51616fe384212324f483de7be24e233746c1e1ad1c05a1b8101"
GAIA_PIN = "83d15dbde6f4db54b5a32072503022eac270dd9856606e9d0ac4b4e2ea6cc3a8"
EPOCH = 2020.067434630267
TARGETS = {"4661271072268077952", "4661271076597871488", "4661271076629345152"}
MATCH_PIXELS = 1.3
MAX_SHIFT_PIXELS = 18


def checked(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Hash mismatch: {path.name}")
    return path


def catalog(path, wcs, shape):
    stars = []
    for line in path.read_text(encoding="utf-8").splitlines():
        terms = line.split("\t")
        sid = terms[0].strip()
        if not sid.isdecimal():
            continue
        try:
            ra, dec, pmra, pmdec, mag = map(float, terms[1:6])
        except ValueError:
            continue
        if not np.all(np.isfinite([ra, dec, pmra, pmdec, mag])):
            continue
        if mag > 19 and sid not in TARGETS:
            continue
        ra += pmra * (EPOCH - 2016) / (3_600_000 * np.cos(np.deg2rad(dec)))
        dec += pmdec * (EPOCH - 2016) / 3_600_000
        x, y = wcs.all_world2pix([[ra, dec]], 0)[0]
        if 5 < x < shape[1] - 6 and 5 < y < shape[0] - 6:
            stars.append((mag, sid, float(x), float(y)))
    return sorted(stars)


def peaks(image):
    valid = np.isfinite(image)
    signal = np.where(valid, image, 0)
    full_patch = minimum_filter(valid, size=7, mode="constant")
    background = median_filter(signal, size=9)
    contrast = signal - background
    candidates = (signal == maximum_filter(signal, size=5)) & full_patch
    candidates &= contrast > 0
    detections = []
    for y, x in np.argwhere(candidates):
        patch = signal[y-2:y+3, x-2:x+3]
        weight = np.maximum(0, patch - np.median(patch))
        if weight.sum() <= 0:
            continue
        j, i = np.mgrid[y-2:y+3, x-2:x+3]
        detections.append((float(contrast[y, x]),
                           float((weight*i).sum()/weight.sum()),
                           float((weight*j).sum()/weight.sum())))
    return np.array(sorted(detections, reverse=True))


def matches(stars, observed, shift):
    offsets = observed[None, :, :] - (stars + shift)[:, None, :]
    distance = np.linalg.norm(offsets, axis=2)
    nearest_peak = distance.argmin(axis=1)
    nearest_star = distance.argmin(axis=0)
    rows = np.arange(len(stars))
    matched = (nearest_star[nearest_peak] == rows) & (distance[rows, nearest_peak] <= MATCH_PIXELS)
    return rows[matched], nearest_peak[matched], offsets[rows[matched], nearest_peak[matched]]


def translation(train, observed):
    candidates = (observed[None, :, :] - train[:, None, :]).reshape(-1, 2)
    scored = []
    for trial in candidates:
        if np.linalg.norm(trial) > MAX_SHIFT_PIXELS:
            continue
        rows, _, residual = matches(train, observed, trial)
        if len(rows) < 3:
            continue
        shift = trial + np.median(residual, axis=0)
        rows, _, residual = matches(train, observed, shift)
        if len(rows) >= 3:
            rms = float(np.sqrt(np.mean(np.sum(residual**2, axis=1))))
            scored.append((len(rows), -rms, float(shift[0]), float(shift[1])))
    best = max(scored)
    shift = np.array(best[2:])
    alternatives = [s for s in scored if np.linalg.norm(np.array(s[2:]) - shift) > 2*MATCH_PIXELS]
    return shift, best[0], max((s[0] for s in alternatives), default=0)


def evidence(stars, points, detections, shift, scale):
    rows, indices, vectors = matches(points, detections, shift)
    return [
        dict(sourceId=stars[row][1], predictedXY=(points[row]+shift).tolist(),
             measuredXY=detections[idx].tolist(),
             residualArcsec=float(np.linalg.norm(vec)*scale))
        for row, idx, vec in zip(rows, indices, vectors, strict=True)
    ]


def main(work, original):
    with fits.open(checked(work/"campo.fits", FIELD_PIN), memmap=False) as hdus:
        data = hdus["DATA"].data
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",message="All-NaN slice encountered",category=RuntimeWarning)
            image = np.nanmedian(data, axis=0)
        wcs = WCS(hdus["DATA"].header, naxis=2)
    scale = float(3600*np.sqrt(abs(np.linalg.det(wcs.pixel_scale_matrix))))
    stars = catalog(checked(original, GAIA_PIN), wcs, image.shape)
    field = [s for s in stars if s[1] not in TARGETS]
    train, holdout = field[::2], field[1::2]
    targets = [s for s in stars if s[1] in TARGETS]
    detections = peaks(image)
    # Restrict the search to continuum peaks at least as prominent as the
    # n-th peak, with a surplus to accommodate non-Gaia neighbors.
    observed = detections[:max(40, 4*len(field)), 1:]
    train_xy, holdout_xy, targets_xy = [np.array([s[2:] for s in group]) for group in (train,holdout,targets)]
    shift, train_count, alternative = translation(train_xy, observed)
    train_pairs = evidence(train, train_xy, observed, shift, scale)
    base_pairs = evidence(holdout, holdout_xy, observed, np.zeros(2), scale)
    held_pairs = evidence(holdout, holdout_xy, observed, shift, scale)
    target_info = []
    for star, point in zip(targets, targets_xy, strict=True):
        base = np.linalg.norm(observed-point,axis=1)*scale
        dist = np.linalg.norm(observed-point-shift,axis=1)*scale
        order = np.argsort(dist)[:2]
        x, y = np.rint(point+shift).astype(int)
        finite = int(np.isfinite(image[y-2:y+3, x-2:x+3]).sum())
        target_info.append(dict(sourceId=star[1], predictedXY=(point+shift).tolist(),
                                cutoutCenterWorld=wcs.all_pix2world([point+shift],0)[0].tolist(),
                                finitePixelsInCentralFiveByFive=finite,
                                nearestPeakBeforeArcsec=float(base.min()),
                                peakDistancesAfterArcsec=dist[order].tolist()))
    print(json.dumps(dict(schema="BKL046-NGC1850-MUSE-astrometry-v683",
                          imageShape=list(image.shape), inputGaia=len(stars),
                          fitReferences=len(train), holdoutReferences=len(holdout),
                          measuredPeaks=len(detections), peaksUsed=len(observed),
                          fitOffsetPixels=shift.tolist(), fitOffsetArcsec=(shift*scale).tolist(),
                          fitMatches=train_count, strongestAlternativeFitMatches=alternative,
                          fitPairs=train_pairs, holdoutUncorrected=base_pairs, holdoutCorrected=held_pairs,
                          targetDiagnostic=target_info, scientificClosures=0),indent=2,allow_nan=False))


if __name__ == "__main__":
    sys.path.insert(0, sys.argv[3])
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning, WCS
    from scipy.ndimage import maximum_filter, median_filter, minimum_filter
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
