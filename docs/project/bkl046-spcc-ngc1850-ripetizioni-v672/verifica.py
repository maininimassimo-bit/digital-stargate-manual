"""Find independent archival WFC3 narrowband measurements for the three v667 stars."""
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import types
import warnings

FOLDERS = {"survey": "BKL046-SPCC-WFC3-campi-v666", "baseline": "BKL046-SPCC-WFC3-conteggi-v667",
           "new": "BKL046-SPCC-NGC1850-ripetizioni-v672"}
BANDS = ("F502N", "F656N", "F673N")
FRAME_PRODUCTS = {"id2101020": "drc", "id2101030": "drc", "icco03030": "drc",
                  "iehc26p2q": "flc", "id5d26g7q": "flt"}
FLC_MEMBERS = {"icza01b0q", "icza01b7q", "icza01bbq"}
BASE_REPORT = "2f1d3530cdb745aaea3554b26b4235b2543c02ee6dec77c98626d9fe7c880bcd"
BASE_HELPER = "73037c69449ef84f5084d7b26b4d4f0dbac70f0f37381b8164f3f248ba2864bb"
BASE_PLAN = "b93bfa5587f8d1db3f3b2685d803d9b4f3d8c84d75d67073b97dcefc6b10bbc4"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def inside(positions, header, margin=0):
    dims = np.array([header["NAXIS1"], header["NAXIS2"]])
    return np.all((positions >= margin) & (positions < dims-margin), axis=1)


def sky_at(catalog, mjd):
    dt = Time(mjd, format="mjd", scale="utc").jyear - 2016
    return np.asarray(
        [(ra+pmra*dt/(3_600_000*math.cos(math.radians(dec))), dec+pmdec*dt/3_600_000)
         for _, ra, dec, pmra, pmdec, *_ in catalog])


def footprint(path, root, catalog, band):
    with io.BytesIO(path.read_bytes()) as stream:
        h, sci = fits.Header.fromfile(stream), fits.Header.fromfile(stream)
    labels = {root, f"{root}_drc.fits"}
    if h["ROOTNAME"].strip().lower() not in labels or h["FILTER"] != band or sci["EXTNAME"] != "SCI":
        raise ValueError(f"Mismatched FITS metadata: {path}")
    for keyword in list(sci):
        if keyword.startswith(("D2IM", "CPDIS", "DP1", "DP2")):
            del sci[keyword]
    wcs = WCS(sci, naxis=2)
    if not wcs.has_celestial:
        raise ValueError(f"Missing celestial WCS: {path}")
    p = wcs.all_world2pix(sky_at(catalog, h["EXPSTART"]), 0, quiet=True)
    return dict(boundary="mosaic rectangle" if "-drc" in path.name else "first SCI rectangle",
                dimensions=[sci["NAXIS1"], sci["NAXIS2"]],
                positions=[dict(sourceId=row[0], xy=xy.tolist(), inside=bool(ok))
                           for row, xy, ok in zip(catalog, p, inside(p, sci), strict=True)])


def inspect_flc(path, root, catalog, helper, plan):
    rows = []
    with fits.open(path, memmap=False) as image:
        h = image[0].header
        if (h["ROOTNAME"], h["FILTER"], h["PROPOSID"], h["PCTECORR"]) != (root, "F656N", 14174, "COMPLETE"):
            raise ValueError(f"Unexpected calibrated exposure: {path}")
        sky = sky_at(catalog, h["EXPSTART"])
        by_source = {row[0]: [] for row in catalog}
        for sci in (hdu for hdu in image if hdu.name == "SCI"):
            hdr = sci.header
            wcs = WCS(hdr, fobj=image)
            pos = wcs.all_world2pix(sky, 0, tolerance=1e-6, quiet=True)
            selected = inside(pos, hdr)
            if not selected.any():
                continue
            err = image["ERR", hdr["EXTVER"]].data
            dq = image["DQ", hdr["EXTVER"]].data
            for source, (x, y), visible in zip(catalog, pos, selected, strict=True):
                if not visible:
                    continue
                status, phot, sat = helper.measure(sci.data, err, dq, x, y, h["EXPTIME"], plan)
                flags = {}
                exploratory = None
                radius = plan["annulusPixels"][-1]
                xi, yi = int(round(x)), int(round(y))
                if status != "outside":
                    yi_grid, xi_grid = np.mgrid[yi-radius:yi+radius+1, xi-radius:xi+radius+1]
                    distance2 = (yi_grid-y)**2 + (xi_grid-x)**2
                    window = dq[yi_grid, xi_grid]
                    regions = dict(aperture=distance2 <= plan["aperturePixels"]**2,
                                   outer=(distance2 > plan["aperturePixels"]**2) &
                                         (distance2 <= plan["largerAperturePixels"]**2),
                                   sky=(distance2 >= plan["annulusPixels"][0]**2) &
                                       (distance2 <= radius**2))
                    for region, mask in regions.items():
                        codes, counts = np.unique(window[mask & (window != 0)], return_counts=True)
                        flags[region] = {int(code): int(count) for code, count in zip(codes, counts, strict=True)}
                    aperture = regions["aperture"]
                    clean_sky = regions["sky"] & (window == 0)
                    retained = int(clean_sky.sum())
                    sky_total = int(regions["sky"].sum())
                    image_window = sci.data[yi_grid, xi_grid]
                    error_window = err[yi_grid, xi_grid]
                    used = aperture | clean_sky
                    if (status == "DQ" and not flags["aperture"] and retained >= 0.75 * sky_total
                            and np.isfinite(image_window[used]).all()
                            and np.isfinite(error_window[used]).all()
                            and (error_window[used] > 0).all()):
                        peak = np.unravel_index(np.where(aperture, image_window, -np.inf).argmax(), window.shape)
                        flux = float(np.sum(image_window[aperture] - np.median(image_window[clean_sky])))
                        variance = (np.sum(error_window[aperture]**2) + aperture.sum()**2 * np.pi/2
                                    * np.sum(error_window[clean_sky]**2) / retained**2)
                        snr = float(flux / np.sqrt(variance))
                        if (distance2[peak] <= plan["maxPeakOffsetPixels"]**2 and flux > 0
                                and snr >= plan["minimumDiagonalSnr"]):
                            exploratory = dict(rateElectronsPerSecond=flux/h["EXPTIME"],
                                               diagonalSnr=snr, retainedSkyPixels=retained,
                                               totalSkyPixels=sky_total)
                by_source[source[0]].append(dict(chip=hdr["CCDCHIP"], x=float(x), y=float(y),
                                                status=status, flaggedSaturation=sat, dqNonzeroByRegion=flags,
                                                photometry=phot, maskedSkySensitivity=exploratory))
        rows = [dict(sourceId=source, chips=chips) for source, chips in by_source.items()]
    return dict(dataset=root, exposureSec=h["EXPTIME"], mjd=h["EXPSTART"], records=rows)


def main(root):
    paths = {key: root / name for key, name in FOLDERS.items()}
    new, base, survey = (paths[key] for key in ("new", "baseline", "survey"))
    pins = json.loads((new / "ingressi.json").read_text(encoding="utf-8"))
    for name, sha in pins["myFiles"].items():
        if digest(new / name) != sha:
            raise ValueError(f"Input mismatch: {name}")
    plan = json.loads(read(base / "protocollo.json", BASE_PLAN))
    prior = json.loads(read(base / "riscontro.json", BASE_REPORT))
    helper = types.ModuleType("frozen_measurement")
    exec(compile(read(base / "verifica.py", BASE_HELPER), "v667", "exec"), helper.__dict__)
    helper.np, helper.SkyCoord, helper.u, helper.cKDTree = np, SkyCoord, u, cKDTree
    config = plan["gaia"]["ngc1850"]
    cat, *_ = helper.parse_catalog(read(base / "ngc1850-gaia-asu.tsv", config["catalogSha256"]), config)
    stars = next(x["measurements"] for x in prior["fields"] if x["field"] == "ngc1850")
    selected = [s for s in cat if s[0] in stars]
    if len(selected) != 3:
        raise ValueError("Unexpected NGC 1850 selection")
    center = SkyCoord(*config["center"], unit="deg")
    candidates = []
    archive_rows = {}
    for band in BANDS:
        archive = json.loads(read(survey / f"{band}-response.json", pins["survey"][band]))
        data = archive["results"]
        if archive["totalResults"] != len(data):
            raise ValueError("Truncated input archive")
        archive_rows[band] = len(data)
        for row in data:
            ra, dec = row["sci_ra"], row["sci_dec"]
            if ra is None or dec is None or abs(dec-center.dec.deg) > 0.15:
                continue
            separation = float(center.separation(SkyCoord(ra, dec, unit="deg")).deg)
            if separation <= 0.15:
                candidates.append(dict(dataset=row["sci_data_set_name"].lower(), filter=band,
                                       program=row["sci_pep_id"], separationArcmin=60*separation))
    candidate_roots = {x["dataset"] for x in candidates}
    if candidate_roots != set(FRAME_PRODUCTS) | {"icza01060", "ibch01ttq", "ibch01tvq", "ibch01u9q"}:
        raise ValueError("Archive candidate IDs differ from products inspected")
    for item in candidates:
        dataset = item["dataset"]
        if dataset in FRAME_PRODUCTS:
            product = FRAME_PRODUCTS[dataset]
            item["geometry"] = footprint(new / f"{dataset}-{product}.fits", dataset, selected, item["filter"])
    with fits.open(new / "iehc26p2q-full-flc.fits") as image:
        h = image[0].header
        if (h["ROOTNAME"], h["FILTER"], h["PROPOSID"]) != ("iehc26p2q", "F656N", 16359):
            raise ValueError("Unexpected second-chip check")
        both_chips = []
        for sci in (hdu for hdu in image if hdu.name == "SCI"):
            hdr = sci.header
            wcs = WCS(hdr, fobj=image)
            pos = wcs.all_world2pix(sky_at(selected, h["EXPSTART"]), 0, quiet=True)
            both_chips.append(dict(chip=hdr["CCDCHIP"], positions=[
                dict(sourceId=star[0], xy=xy.tolist(), inside=bool(ok))
                for star, xy, ok in zip(selected, pos, inside(pos, hdr), strict=True)]))
        if {c["chip"] for c in both_chips} != {1, 2}:
            raise ValueError("Unexpected chip coverage")
        next(x for x in candidates if x["dataset"] == "iehc26p2q")["bothChipWcs"] = both_chips
    with fits.open(new / "icza01060-asn.fits") as image:
        members = {row["MEMNAME"].strip().lower() for row in image[1].data
                   if row["MEMTYPE"] == "EXP-DTH" and row["MEMPRSNT"]}
    if members != FLC_MEMBERS:
        raise ValueError("Association members differ")
    repeated_f656n = [inspect_flc(new / f"{dataset}-flc.fits", dataset, selected, helper, plan)
                     for dataset in sorted(members)]
    for exposure in repeated_f656n:
        for record in exposure["records"]:
            for chip in record["chips"]:
                trial = chip["maskedSkySensitivity"]
                if trial is not None:
                    old_rate = stars[record["sourceId"]]["F656N"]["rateElectronsPerSecond"]
                    trial["rawRateRelativeTo2010"] = trial["rateElectronsPerSecond"] / old_rate - 1
    print(json.dumps(dict(schema="BKL046-NGC1850-repeat-screen-v672",
                          coneRadiusDegrees=0.15, archiveRows=archive_rows, candidates=candidates,
                          repeatedF656N=repeated_f656n, scientificClosures=0),
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    sys.path.insert(0, sys.argv[2])
    import numpy as np
    from astropy import units as u
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning, WCS
    from scipy.spatial import cKDTree

    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    main(Path(sys.argv[1]))
