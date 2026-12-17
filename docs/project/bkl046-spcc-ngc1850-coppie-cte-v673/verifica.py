"""Measure paired archived FLT/FLC on identical unflagged sample pixels."""
import hashlib
import json
from pathlib import Path
import sys
import types
import warnings

REPEATS = "BKL046-SPCC-NGC1850-ripetizioni-v672"
BASELINE = "BKL046-SPCC-WFC3-conteggi-v667"
PAIR_REPORT_SHA = "6fbb154a316bc20a04e0ead419afd56483bb0bf868b057e6927e3182111d5142"
PAIR_INPUT_SHA = "8aa7347d14cff0913de0b62a7800f89a640450169e050bc2c5fffa86879552f0"
BASE_HELPER_SHA = "73037c69449ef84f5084d7b26b4d4f0dbac70f0f37381b8164f3f248ba2864bb"
BASE_PLAN_SHA = "b93bfa5587f8d1db3f3b2685d803d9b4f3d8c84d75d67073b97dcefc6b10bbc4"
ROOTS = ("icza01b0q", "icza01b7q", "icza01bbq")


def small(path, sha):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def check_image(path, sha):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != sha:
            raise ValueError(f"Hash mismatch: {path.name}")


def measurement(data, err, core, sky):
    value = float(np.sum(data[core] - np.median(data[sky]), dtype=np.float64))
    independent_variance = (np.sum(err[core]**2, dtype=np.float64)
                            + core.sum()**2*np.pi*np.sum(err[sky]**2, dtype=np.float64)/(2*sky.sum()**2))
    peak = np.unravel_index(np.where(core, data, -np.inf).argmax(), data.shape)
    return value, value/np.sqrt(independent_variance), peak


def compare_pixels(flt, flc, x, y, plan):
    radius = plan["annulusPixels"][-1]
    xi, yi = int(round(x)), int(round(y))
    yr, xr = np.mgrid[yi-radius:yi+radius+1, xi-radius:xi+radius+1]
    d2 = (xr-x)**2 + (yr-y)**2
    flt_sci, flt_err, flt_dq = (hdu[yr, xr] for hdu in flt)
    flc_sci, flc_err, flc_dq = (hdu[yr, xr] for hdu in flc)
    both = (flt_dq == 0) & (flc_dq == 0)
    sky_region = (d2 >= plan["annulusPixels"][0]**2) & (d2 <= radius**2)
    sky = sky_region & both
    result = []
    for ap in (plan["aperturePixels"], plan["largerAperturePixels"]):
        core = d2 <= ap**2
        status = "apertureDQ" if not both[core].all() else "measured"
        if status == "measured" and sky.sum() < 0.75 * sky_region.sum():
            status = "insufficientSky"
        used = core | sky
        if status == "measured" and not all(
                np.isfinite(a[used]).all() for a in (flt_sci, flc_sci, flt_err, flc_err)):
            status = "invalidScienceOrError"
        if status == "measured" and not all((a[used] > 0).all() for a in (flt_err, flc_err)):
            status = "invalidScienceOrError"
        row = dict(radiusPixels=ap, status=status, aperturePixels=int(core.sum()),
                   skyPixels=int(sky.sum()), fullSkyPixels=int(sky_region.sum()))
        if status == "measured":
            a, snr_a, peak_a = measurement(flt_sci, flt_err, core, sky)
            b, snr_b, peak_b = measurement(flc_sci, flc_err, core, sky)
            distances = [float(np.sqrt(d2[p])) for p in (peak_a, peak_b)]
            row.update(fltElectrons=a, flcElectrons=b, diagonalSnr=[float(snr_a), float(snr_b)],
                       peakOffsets=distances)
            if min(a, b) <= 0 or min(snr_a, snr_b) < plan["minimumDiagonalSnr"]:
                row["status"] = "insufficientSignal"
            elif max(distances) > plan["maxPeakOffsetPixels"]:
                row["status"] = "peakOffset"
            else:
                row["flcMinusFltFraction"] = b/a - 1
        result.append(row)
    return result


def compare_pair(old, new, exposure, stars, plan):
    with fits.open(old, memmap=False) as flt, fits.open(new, memmap=False) as flc:
        h1, h2 = flt[0].header, flc[0].header
        fields = ("ROOTNAME", "FILTER", "PROPOSID", "EXPSTART", "EXPTIME", "PHTRATIO", "CAL_VER",
                  "PFLTFILE", "IMPHTTAB", "FLUXCORR", "FLASHDUR")
        if any(h1.get(k) != h2.get(k) for k in fields):
            raise ValueError(f"Pair calibration or identity mismatch: {old.name}")
        if (h1["ROOTNAME"], h1["FILTER"], h1["PROPOSID"]) != (exposure["dataset"], "F656N", 14174):
            raise ValueError(f"Wrong observation: {old.name}")
        if h1["PCTECORR"] != "PERFORM" or h2["PCTECORR"] != "COMPLETE" or h2["PCTETAB"].strip() == "N/A":
            raise ValueError(f"Unexpected CTE states: {old.name}")
        arrays = []
        transforms = []
        for image in (flt, flc):
            science, = (h for h in image if h.name == "SCI" and h.header["CCDCHIP"] == 2)
            v = science.header["EXTVER"]
            arrays.append((science.data, image["ERR", v].data, image["DQ", v].data))
            transforms.append(WCS(science.header, fobj=image))
        if arrays[0][0].shape != arrays[1][0].shape:
            raise ValueError("Detector shapes differ")
        records = []
        for star in exposure["records"]:
            chip, = star["chips"]
            if chip["chip"] != 2:
                raise ValueError("Unexpected detector chip")
            x, y = chip["x"], chip["y"]
            dt = Time(h1["EXPSTART"], format="mjd", scale="utc").jyear - 2016
            _, ra, dec, pmra, pmdec, *_ = stars[star["sourceId"]]
            sky = [[ra + pmra*dt/(3_600_000*np.cos(np.deg2rad(dec))), dec + pmdec*dt/3_600_000]]
            p1, p2 = (w.all_world2pix(sky, 0, tolerance=1e-6, quiet=True)[0] for w in transforms)
            separation = float(np.linalg.norm(p1-p2))
            if np.linalg.norm(p2-[x,y]) > 1e-6 or separation > 0.1:
                raise ValueError(f"WCS positions differ: {star['sourceId']}")
            trial = compare_pixels(*arrays, x, y, plan)
            prior = chip["maskedSkySensitivity"]
            if prior is not None and trial[0]["status"] == "measured":
                trial[0]["flcVersusV672Fraction"] = trial[0]["flcElectrons"]/(
                    prior["rateElectronsPerSecond"]*h2["EXPTIME"]) - 1
            records.append(dict(sourceId=star["sourceId"], x=x, y=y, fltFlcWcsSeparationPx=separation,
                                apertures=trial))
        return dict(dataset=exposure["dataset"], metadata={k: h1[k] for k in fields},
                    pctecorr=[h1["PCTECORR"], h2["PCTECORR"]], pctetable=h2["PCTETAB"], fltDark=h1.get("DARKFILE"), flcDark=h2.get("DRKCFILE"),
                    records=records)


def main(root, work):
    pins = json.loads((work / "ingressi.json").read_text(encoding="utf-8"))
    baseline, repeats = root / BASELINE, root / REPEATS
    prior_pins = json.loads(small(repeats / "ingressi.json", PAIR_INPUT_SHA))
    prior = json.loads(small(repeats / "riscontro.json", PAIR_REPORT_SHA))
    plan = json.loads(small(baseline / "protocollo.json", BASE_PLAN_SHA))
    catalog_config = plan["gaia"]["ngc1850"]
    helper = types.ModuleType("frozen_measurement")
    exec(compile(small(baseline / "verifica.py", BASE_HELPER_SHA), "v667", "exec"), helper.__dict__)
    helper.np, helper.SkyCoord, helper.u, helper.cKDTree = np, SkyCoord, u, cKDTree
    stars, *_ = helper.parse_catalog(small(baseline / "ngc1850-gaia-asu.tsv",
                                          catalog_config["catalogSha256"]), catalog_config)
    exposures = {e["dataset"]: e for e in prior["repeatedF656N"]}
    result = []
    for name in ROOTS:
        files = [work / f"{name}-flt.fits", repeats / f"{name}-flc.fits"]
        check_image(files[0], pins["flt"][files[0].name])
        check_image(files[1], prior_pins["myFiles"][files[1].name])
        result.append(compare_pair(*files, exposures[name], {row[0]:row for row in stars}, plan))
    print(json.dumps(dict(schema="BKL046-NGC1850-F656N-paired-cte-v673", repeatReportSha=PAIR_REPORT_SHA,
                          samePixelApertureAndIntersectionSkyMask=True, pairs=result, scientificClosures=0),
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    sys.path.insert(0, sys.argv[3])
    import numpy as np
    from astropy import units as u
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning, WCS
    from scipy.spatial import cKDTree

    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
