"""Measure two-dimensional Gaia-selected stellar widths on the same N662 pairs."""
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import warnings

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy import units as u
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np
from scipy.optimize import least_squares

STIS = "41be087c70695309bc5abbb22d06c1325788260b1c5891d21d09a8bf199b1943"
TO_FWHM = float(np.sqrt(8 * np.log(2)))


def pinned(path, digest, length=None):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest or (length is not None and len(raw) != length):
        raise ValueError(f"{path.name}: different bytes")
    return raw


def select(data, target):
    rows = list(csv.DictReader(data.decode("utf-8-sig").splitlines()))
    if len(rows) < 2 or len(rows) >= 14000:
        raise ValueError("Gaia source list absent or truncated")
    sky = SkyCoord([float(row["ra"]) for row in rows], [float(row["dec"]) for row in rows], unit="deg")
    distance = sky.separation(target).arcsec
    _, neighbor, _ = sky.match_to_catalog_sky(sky, nthneighbor=2)
    selected = []
    for i, row in enumerate(rows):
        if not (distance[i] <= 90 and neighbor[i].arcsec >= 4
                and 14 <= float(row["phot_g_mean_mag"]) <= 18):
            continue
        if row["duplicated_source"].strip().lower() not in ("false", "0", "f"):
            continue
        try:
            ra_pm, dec_pm, ruwe = map(float, (row["pmra"], row["pmdec"], row["ruwe"]))
        except ValueError:
            continue
        if not (np.hypot(ra_pm, dec_pm) <= 10 and ruwe <= 1.4):
            continue
        point = sky[i].spherical_offsets_by(ra_pm * .0028 * u.arcsec, dec_pm * .0028 * u.arcsec)
        selected.append((row["source_id"], float(row["phot_g_mean_mag"]), point))
    return len(rows), selected


def frame(directory, item):
    raw = pinned(directory / item["name"], item["sha256"], item["bytes"])
    with fits.open(io.BytesIO(raw), memmap=False) as stack:
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=FITSFixedWarning, message=".*datfix.*")
            wcs = WCS(stack[0].header, fobj=stack).celestial
        return np.asarray(stack[0].data, np.float64), wcs


def width(image, wcs, point, pa):
    x, y = map(float, wcs.world_to_pixel(point))
    if not (15 <= x < image.shape[1] - 15 and 15 <= y < image.shape[0] - 15):
        raise ValueError("Outside image with fit and sky support")
    xi, yi = round(x), round(y)
    grid = np.arange(-14, 15)
    xx, yy = np.meshgrid(grid + xi - x, grid + yi - y)
    radii = np.hypot(xx, yy)
    cut = image[yi-14:yi+15, xi-14:xi+15]
    finite = np.isfinite(cut)
    ring = cut[(radii >= 10) & (radii <= 13) & finite]
    if len(ring) < 120:
        raise ValueError("Insufficient finite sky annulus")
    bg = np.median(ring)
    noise = 1.4826 * np.median(np.abs(ring - bg))
    fit = radii <= 8
    if np.count_nonzero(fit & finite) < .98 * np.count_nonzero(fit) or noise <= 0:
        raise ValueError("Incomplete fit support or flat background")
    peak = np.max(cut[(radii <= 3) & finite]) - bg
    if peak / noise < 20:
        raise ValueError("Peak SNR below 20")
    if np.count_nonzero(cut[(radii <= 3) & finite] == peak + bg) >= 3:
        raise ValueError("Possible flat-topped stellar core")
    take = fit & finite
    xdata, ydata, obs = xx[take], yy[take], (cut[take] - bg) / peak

    def residual(parameters):
        dx, dy, sx, sy, rho, amplitude, level = parameters
        vx, vy = (xdata - dx) / sx, (ydata - dy) / sy
        exponent = (vx**2 - 2*rho*vx*vy + vy**2) / (1 - rho**2)
        return amplitude * np.exp(-.5 * exponent) + level - obs

    optimum = least_squares(
        residual, [0, 0, 2, 2, 0, 1, 0],
        bounds=([-3, -3, .65, .65, -.75, .2, -.3], [3, 3, 5.5, 5.5, .75, 4, .3]),
        loss="soft_l1", f_scale=max(float(noise / peak) * 2, .025), max_nfev=160,
    )
    if not optimum.success or np.any(optimum.active_mask != 0):
        raise ValueError("PSF fit did not converge in the interior")
    dx, dy, sx, sy, rho, _, _ = optimum.x
    if np.hypot(dx, dy) > 2.5:
        raise ValueError("Fitted centroid differs from Gaia by more than 2.5 pixels")
    cov = np.array([[sx*sx, rho*sx*sy], [rho*sx*sy, sy*sy]])
    center = wcs.pixel_to_world(x, y)
    ax = center.spherical_offsets_to(wcs.pixel_to_world(x + 1, y))
    ay = center.spherical_offsets_to(wcs.pixel_to_world(x, y + 1))
    jac = np.array([[ax[0].arcsec, ay[0].arcsec], [ax[1].arcsec, ay[1].arcsec]])
    sky_cov = jac @ cov @ jac.T
    along = np.array([np.sin(pa), np.cos(pa)])
    axes = TO_FWHM * np.sqrt(np.linalg.eigvalsh(sky_cov))
    return dict(minorArcsec=float(axes[0]), majorArcsec=float(axes[1]),
                parallelToStisArcsec=float(TO_FWHM * np.sqrt(along @ sky_cov @ along)),
                centroidOffsetPixels=float(np.hypot(dx, dy)), centroidXY=[x + float(dx), y + float(dy)],
                covarianceSkyArcsec2=sky_cov.tolist(), peakSnr=float(peak / noise),
                coreRmsFraction=float(np.sqrt(np.mean(optimum.fun**2))))


def main(directory, acquisition, digest, stis, output):
    geometric = json.loads(pinned(stis, STIS))
    angles = {row["target"]: np.deg2rad(row["directAxisAngle"]) for row in geometric["controls"]}
    assets = json.loads(pinned(acquisition, digest))
    groups = []
    for field in assets["fields"]:
        target = field["target"]
        cat = field["catalog"]
        rows, stars = select(pinned(directory / cat["name"], cat["sha256"], cat["bytes"]),
                             SkyCoord(*field["positionDegrees"], unit="deg"))
        for pair in field["pairs"]:
            images = {key: frame(directory, item) for key, item in pair["images"].items()}
            samples = []
            for source_id, g, star in stars:
                trial = dict(sourceId=source_id, magnitudeG=g)
                for key, (img, wcs) in images.items():
                    try:
                        trial[key] = width(img, wcs, star, angles[target])
                    except ValueError as exc:
                        trial[key] = {"failure": str(exc)}
                samples.append(trial)
            good = [row for row in samples if all("parallelToStisArcsec" in row[key] for key in ("short", "long"))]
            delta = [row["short"]["parallelToStisArcsec"] - row["long"]["parallelToStisArcsec"] for row in good]
            groups.append(dict(target=target, tile=pair["tile"], catalogueRows=rows, selectedGaiaStars=len(stars),
                               pairedStellarFits=len(good), pairedMedianStisAxisDifferenceArcsec=float(np.median(delta)) if delta else None,
                               pairedStisAxisDifferenceRangeArcsec=[min(delta), max(delta)] if delta else None,
                               shortStisAxisMedianArcsec=float(np.median([row["short"]["parallelToStisArcsec"] for row in good])) if good else None,
                               longStisAxisMedianArcsec=float(np.median([row["long"]["parallelToStisArcsec"] for row in good])) if good else None,
                               samples=samples))
    result = {
        "schema": "BKL046_DEMCELS_N662_GAIA_PAIRED_STELLAR_PROFILES_V1",
        "acquisitionSha256": digest, "stisReportSha256": STIS,
        "errorModel": "Descriptive paired Gaussian moments; no independent-coverage claim.",
        "sameTilePairs": len(groups), "groups": groups,
        "scienceClosure": False, "transferToEmissionSourcesQualified": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    directory, acquisition, digest, stis, output = sys.argv[1:]
    main(Path(directory), Path(acquisition), digest, Path(stis), Path(output))


