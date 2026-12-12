"""Compare paired stellar PSF cores in two observed DeMCELS N662 tiles."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

import astropy
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_area
import numpy as np
import scipy
from scipy.optimize import least_squares


CENTER = SkyCoord(76.978750000, -66.962805556, unit="deg")
CATALOG_SHA = "7bcebbbd2f094a35d7d0159d0204a2bcc3c1b1e9adb5fc5ecd1e872f1309738c"
FITSES = {
    "T16": ("SMP27-LMC_c35_T16.N662.t030.dr01.fits", "850a1a2341f4d6dad54e2e959454fe25f75c10a13ca70a46596cc47201e57ec0"),
    "T05": ("SMP27-LMC_c37_T05.N662.t030.dr01.fits", "254bb5e82e9626302accd510f88d1ed9ecd399ffdfdf4f4ff6ba91dab9a74e9e"),
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def fit_core(data, x, y, half, scale, rules):
    ix, iy = round(float(x)), round(float(y))
    if not (half <= ix < data.shape[1] - half and half <= iy < data.shape[0] - half):
        return {"result": "EDGE"}
    stamp = data[iy-half:iy+half+1, ix-half:ix+half+1]
    if not np.isfinite(stamp).all():
        return {"result": "NONFINITE"}
    if np.count_nonzero(stamp == stamp.max()) > 1:
        return {"result": "REPEATED_PEAK"}
    yy, xx = np.mgrid[iy-half:iy+half+1, ix-half:ix+half+1]
    xx, yy = xx - x, yy - y
    radial = np.hypot(xx, yy)
    b = np.median(stamp[radial > half - 2])
    peak = float(np.max(stamp[radial < 2]) - b)
    if peak <= 0:
        return {"result": "NONPOSITIVE_CORE"}

    def residual(parameters):
        dx, dy, sx, sy, angle, amplitude, background = parameters
        c, s = np.cos(angle), np.sin(angle)
        xr = c * (xx - dx) + s * (yy - dy)
        yr = -s * (xx - dx) + c * (yy - dy)
        model = background + amplitude * np.exp(-0.5 * ((xr / sx)**2 + (yr / sy)**2))
        return (model - stamp).ravel()

    low, high = rules["minSigmaPixels"], rules["maxSigmaPixels"]
    offset = rules["maxOffsetPixels"]
    fit = least_squares(residual, [0, 0, 2, 1.8, 0, peak, b],
                        bounds=([-offset, -offset, low, low, -np.pi, 0, -np.inf],
                                [offset, offset, high, high, np.pi, np.inf, np.inf]),
                        max_nfev=250)
    dx, dy, sx, sy, angle, amplitude, _ = fit.x
    noise = 1.4826 * np.median(np.abs(fit.fun - np.median(fit.fun)))
    snr = float(amplitude / noise) if noise > 0 else None
    if not fit.success:
        result = "FIT_NOT_CONVERGED"
    elif np.hypot(dx, dy) >= offset - 1e-4:
        result = "CENTER_OUTSIDE_TOLERANCE"
    elif min(sx, sy) <= low + 1e-3 or max(sx, sy) >= high - 1e-3:
        result = "WIDTH_AT_LIMIT"
    elif snr is None or snr < rules["minPeakToResidualMAD"]:
        result = "LOW_PEAK_TO_RESIDUAL"
    else:
        result = "MEASURED"
    factor = 2 * np.sqrt(2 * np.log(2)) * scale
    return {"result": result, "centerOffsetPixels": [float(dx), float(dy)],
            "widthMinorArcsec": float(min(sx, sy) * factor),
            "widthMajorArcsec": float(max(sx, sy) * factor),
            "widthCircularizedArcsec": float(np.sqrt(sx*sy) * factor),
            "axisAngleImageDegrees": float((np.degrees(angle) + (90 if sy > sx else 0)) % 180),
            "peakToResidualMAD": snr}


def select_sources(catalog, criteria):
    with catalog.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    coords = SkyCoord([float(r["ra"]) for r in rows], [float(r["dec"]) for r in rows], unit="deg")
    if len({r["source_id"] for r in rows}) != len(rows) or np.any(coords.separation(CENTER).deg > .01700001):
        raise ValueError("Catalogue contains duplicated IDs or points outside the query cone")
    mags = np.array([float(r["phot_g_mean_mag"]) for r in rows])
    yield len(rows)
    for i, row in enumerate(rows):
        g, ruwe = mags[i], float(row["ruwe"])
        pm = np.hypot(float(row["pmra"]), float(row["pmdec"]))
        separation = coords[i].separation(coords).arcsec
        other = (np.arange(len(rows)) != i) & (mags <= criteria["neighborMagnitudeLimit"])
        neighbor = float(separation[other].min()) if np.any(other) else None
        reasons = []
        if not criteria["gMinimum"] <= g <= criteria["gMaximum"]:
            reasons.append("GAIA_MAGNITUDE")
        if not ruwe <= criteria["ruweMax"]:
            reasons.append("RUWE")
        if row["duplicated_source"] not in ("0", "false", "False"):
            reasons.append("DUPLICATE")
        if not pm <= criteria["maxProperMotionMasYr"]:
            reasons.append("PROPER_MOTION")
        if neighbor is not None and neighbor < criteria["minimumNeighborSeparationArcsec"]:
            reasons.append("NEIGHBOR")
        if float(coords[i].separation(CENTER).arcsec) < criteria["minimumDistanceSmp27Arcsec"]:
            reasons.append("SMP27")
        yield row, coords[i], neighbor, reasons


def main():
    directory, images, catalog, acquisition, output = map(Path, sys.argv[1:])
    plan_path = directory / "piano.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    provenance = json.loads(acquisition.read_text(encoding="utf-8-sig"))["targets"][0]
    if digest(catalog) != CATALOG_SHA:
        raise ValueError("Unexpected Gaia catalogue")
    frames, inputs = {}, {}
    for tile, (name, fixed_digest) in FITSES.items():
        pin, = [r for key, group in provenance["matchedTiles"].items() if key.endswith(tile)
                for r in group if r["file"] == name]
        data_path = images / name
        if digest(data_path) != pin["sha256"] or fixed_digest and pin["sha256"] != fixed_digest:
            raise ValueError(f"{tile}: FITS digest mismatch")
        with fits.open(data_path) as hdus:
            wcs = WCS(hdus[0].header).celestial
            data = hdus[0].data.astype(float)
        inputs[tile] = {"file": name, "sha256": pin["sha256"], "url": pin["url"]}
        frames[tile] = data, wcs, float(np.sqrt(proj_plane_pixel_area(wcs)) * 3600)

    source_iter = select_sources(catalog, plan["candidate"])
    n = next(source_iter)
    exclusions, measured = [], []
    for row, coord, neighbor, reasons in source_iter:
        sid = row["source_id"]
        if reasons:
            exclusions.append({"gaiaId": sid, "reasons": reasons})
            continue
        fits_by_tile = {}
        for tile, (data, wcs, scale) in frames.items():
            x, y = wcs.world_to_pixel(coord)
            fits_by_tile[tile] = {str(half): fit_core(data, x, y, half, scale, plan["fit"])
                                 for half in plan["fit"]["halfSizesPixels"]}
        measured.append({"gaiaId": sid, "gaiaG": float(row["phot_g_mean_mag"]),
                         "nearestGaiaNeighborArcsec": neighbor, "fits": fits_by_tile})
    pairs = []
    for star in measured:
        fits_for_star = star["fits"]
        if all(r["result"] == "MEASURED" for tile in fits_for_star.values() for r in tile.values()):
            pairs.append({"gaiaId": star["gaiaId"], "differenceT16MinusT05Arcsec": {
                half: fits_for_star["T16"][half]["widthCircularizedArcsec"]
                - fits_for_star["T05"][half]["widthCircularizedArcsec"]
                for half in fits_for_star["T16"]}})
    report = {"schema": "BKL046_SMP27_EMPIRICAL_STELLAR_PSF_V1",
              "planSha256": digest(plan_path), "catalogSha256": digest(catalog),
              "catalogQuery": (directory / "query-noirlab-queryclient.txt").read_text().strip(),
              "fits": inputs, "dependencies": {"numpy": np.__version__, "astropy": astropy.__version__,
                                              "scipy": scipy.__version__},
              "catalogStars": n, "excluded": exclusions, "fitted": measured, "pairedBothWindows": pairs,
              "limitations": plan["limitations"], "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2, allow_nan=False)
        handle.write("\n")


if __name__ == "__main__":
    main()
