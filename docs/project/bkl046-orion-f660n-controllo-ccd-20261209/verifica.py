"""Measure original ACS data on matched same-CCD Orion apertures."""
from hashlib import file_digest, sha256
from itertools import product
import json
from pathlib import Path
import runpy
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy import units as u
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates


ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "BKL046-ACS-F660N-Controllo-Archivio-20261209"
PROTOCOL = "2ea3402ebe5729e2f26602134703ba9c08d86a0d1ac44d3881fc39f204117659"
EXTENSION = "ed667819d3277a9f7982876a71f0e5bf5416a6df563efd571e5962d89afcff79"
BANDS = {"F658N": (1001, 1078), "F660N": (1501, 1578)}
VISITS = ("02", "06")


def pinned(path, digest):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"Frozen source differs: {path.name}")


def setup_sky():
    path = PRIOR / "verifica.py"
    pinned(path, "856fa9b6cef98aa27bdfb2abea14d39d02e2f5fadd08842985fbb25dcfcf695b")
    previous = runpy.run_path(str(path))
    center, digest = previous["QUERIES"]["Orion"]
    _, rows = previous["visit_rows"](PRIOR / "Orion.xml", digest)
    sky = SkyCoord(*map(float, center.split(",")), unit="deg")
    grid = previous["common_grid"]([previous["polygon"](rows["13419", visit, band], sky)
                                    for visit in VISITS for band in BANDS])
    if len(grid) != 1623:
        raise ValueError("Frozen lattice differs")
    dy, dx = np.mgrid[-6:7, -6:7] * 0.1
    disk = np.hypot(dx, dy) <= 0.6012
    samples = sky.spherical_offsets_by((grid[:, 0, None] + dx[disk])*u.arcsec,
                                       (grid[:, 1, None] + dy[disk])*u.arcsec)
    return grid, samples


def project(wcs, coord):
    return wcs.all_world2pix(coord.ra.deg, coord.dec.deg, 0, quiet=True)


def geometry(row, coords, folder):
    path = folder / row["file"]
    pinned(path, row["sha256"])
    if path.stat().st_size != row["bytes"]:
        raise ValueError("Unexpected FLC size")
    with fits.open(path, memmap=True, do_not_scale_image_data=True) as hdus:
        primary = hdus[0].header
        if (primary["PROPOSID"] != 13419 or primary["EXPTIME"] != row["exposureSeconds"]
                or row["filter"] not in (primary["FILTER1"], primary["FILTER2"])):
            raise ValueError("Unexpected FLC acquisition")
        center = coords[:, coords.shape[1]//2]
        chip = np.zeros(len(center), dtype=int)
        loc = np.full((len(center), 2), np.nan)
        references = {}
        for extver in (1, 2):
            science = hdus["SCI", extver]
            head = science.header
            wcs = WCS(head, hdus).celestial
            x, y = project(wcs, center)
            keep = (x >= 50) & (y >= 50) & (x < head["NAXIS1"] - 50) & (y < head["NAXIS2"] - 50)
            if np.any(keep & (chip != 0)):
                raise ValueError("Detector overlaps on eligible samples")
            chip[keep] = head["CCDCHIP"]
            loc[keep] = np.column_stack((x, y))[keep]
            references[head["CCDCHIP"]] = extver
        return chip, loc, references


def science_samples(row, coords, chip, references, folder):
    readings = np.full((2, *coords.shape), np.nan)
    with fits.open(folder / row["file"], memmap=True, do_not_scale_image_data=True) as hdus:
        for detector in np.unique(chip):
            rows = np.flatnonzero(chip == detector)
            extension = references[detector]
            science, err, dq = (hdus[key, extension] for key in ("SCI", "ERR", "DQ"))
            head = science.header
            if head["BUNIT"].strip().upper() != "ELECTRONS":
                raise ValueError("Unexpected SCI units")
            wcs = WCS(head, hdus).celestial
            x, y = project(wcs, coords[rows])
            if not np.isfinite(x).all() or not np.isfinite(y).all():
                raise ValueError("Invalid local WCS solution")
            sig = 1/(2.354820045 * np.mean(proj_plane_pixel_scales(wcs)) * 3600)
            pad = int(np.ceil(4*sig)) + 2
            xlo, ylo = max(0, int(np.floor(x.min())) - pad), max(0, int(np.floor(y.min())) - pad)
            xhi = min(head["NAXIS1"], int(np.ceil(x.max())) + pad)
            yhi = min(head["NAXIS2"], int(np.ceil(y.max())) + pad)
            cut = np.s_[ylo:yhi, xlo:xhi]

            def scaled(hdu):
                return np.asarray(hdu.section[cut], dtype=float)*hdu.header.get("BSCALE", 1) + hdu.header.get("BZERO", 0)

            signal, variance_proxy, flags = map(scaled, (science, err, dq))
            good = np.isfinite(signal) & np.isfinite(variance_proxy) & (variance_proxy > 0) & (flags == 0)
            local = [y - ylo, x - xlo]
            valid = gaussian_filter(good.astype(float), sig, mode="constant", cval=0)
            total = gaussian_filter(np.where(good, signal, 0), sig, mode="constant", cval=0)
            softened = np.divide(total, valid, out=np.zeros_like(total), where=valid >= 0.8)
            scale = head["PHOTFLAM"]/(row["exposureSeconds"] * 0.0025)
            for index, (field, mask) in enumerate(((np.where(good, signal, 0), good), (softened, good & (valid >= 0.8)))):
                coverage = map_coordinates(mask.astype(float), local, order=1, mode="constant", cval=0)
                sample = map_coordinates(field, local, order=1, mode="constant", cval=0)
                readings[index, rows] = np.where(coverage >= 1 - 1e-8, scale*sample, np.nan)
    return readings


def summarize(v1, v2):
    valid = (v1 > 0) & (v2 > 0)
    if not valid.any():
        return {"positivePairs": 0, "ratioP05MedianP95": None, "ratioMinMax": None,
                "ratioAboveN11BMinimum": 0}
    ratios = v2[valid]/v1[valid]
    return {"positivePairs": int(valid.sum()), "ratioP05MedianP95": np.quantile(ratios, [0.05, 0.5, 0.95]).tolist(),
            "ratioMinMax": [float(ratios.min()), float(ratios.max())],
            "ratioAboveN11BMinimum": int((ratios >= 1.2793027491945943).sum())}


def paired_support(images):
    common = np.isfinite(images).all(axis=0)
    fraction = common.mean(axis=1)
    kept = fraction >= 0.8
    means = np.where(common[None, :, :], images, 0).sum(axis=2)[:, kept] / common[kept].sum(axis=1)
    return fraction, kept, means


def supplemental(order, images):
    cases = {}
    detail = {}
    for band, durations in BANDS.items():
        for duration in durations:
            ids = [order.index((band, duration, visit)) for visit in VISITS]
            cases[band, duration] = ids
            fraction, kept, means = paired_support(images[ids])
            detail[f"{band}-{duration}"] = {"retained": int(kept.sum()), "maximumCoverage": float(fraction.max()),
                                           "apertureIndices": np.flatnonzero(kept).tolist(),
                                           "visitMeans": means.tolist(), "summary": summarize(*means)}
    matched = []
    for first, second in product(BANDS["F658N"], BANDS["F660N"]):
        ids = cases["F658N", first] + cases["F660N", second]
        fraction, kept, means = paired_support(images[ids])
        matched.append({"F658nSeconds": first, "F660nSeconds": second, "retained": int(kept.sum()),
                        "maximumCoverage": float(fraction.max()), "apertureIndices": np.flatnonzero(kept).tolist(),
                        "visitMeans": means.tolist(), "F658n": summarize(*means[:2]), "F660n": summarize(*means[2:])})
    return {"byBandExposurePair": detail, "matchedBandsFourExposures": matched}


def main(output, folder=ROOT):
    pinned(ROOT / "PROTOCOLLO.md", PROTOCOL)
    pinned(ROOT / "ESTENSIONE.md", EXTENSION)
    records = json.loads((ROOT / "acquisizione.json").read_bytes())
    order = [(r["filter"], int(r["exposureSeconds"]), r["visit"]) for r in records]
    if sorted(order) != sorted((band, seconds, visit) for band, durations in BANDS.items()
                               for seconds in durations for visit in VISITS):
        raise ValueError("Input exposure pairs differ")
    grid, coords = setup_sky()
    positions = [geometry(row, coords, folder) for row in records]
    chips = np.array([item[0] for item in positions])
    x = np.array([item[1][:, 0] for item in positions])
    a = [i for i, record in enumerate(records) if record["visit"] == "02"]
    b = [i for i, record in enumerate(records) if record["visit"] == "06"]
    dx = np.abs(x[a].mean(axis=0) - x[b].mean(axis=0))
    selection = (chips[0] != 0) & np.all(chips == chips[:1], axis=0) & (dx >= 2000)
    arrays = np.array([science_samples(row, coords[selection], chips[0, selection], item[2], folder)
                       for row, item in zip(records, positions, strict=True)])
    modes = []
    for mode in (0, 1):
        images = arrays[:, mode]
        fraction, kept, means = paired_support(images)
        result = {key: values for key, values in zip(order, means, strict=True)}
        by_band = {}
        for band, durations in BANDS.items():
            prior = [result[band, t, "02"] for t in durations]
            later = [result[band, t, "06"] for t in durations]
            by_band[band] = {"exposurePairs": {str(t): summarize(p, q) for t, p, q in zip(durations, prior, later, strict=True)},
                             "average": summarize(np.mean(prior, axis=0), np.mean(later, axis=0))}
        modes.append({"extraBlurFwhmArcsec": mode, "retained": int(kept.sum()),
                      "maxCommonCoverage": float(fraction.max()),
                      "retainedByExposureBeforeIntersection": (np.isfinite(images).mean(axis=2) >= 0.8).sum(axis=1).tolist(),
                      "commonCoverageForGeometry": fraction.tolist(),
                      "allMeasuredApertures": means.tolist(), "bands": by_band,
                      "supplemental": supplemental(order, images)})
    report = {"protocol": "BKL046_ORION_ACS_SAME_CCD_F660N_PHOTOMETRIC_CONTROL_V1", "protocolSha256": PROTOCOL,
              "extensionSha256": EXTENSION,
              "acquisitionSha256": sha256((ROOT / "acquisizione.json").read_bytes()).hexdigest(),
              "inputPixelAreaArcsec2": 0.0025, "samplesPerAperture": coords.shape[1],
              "geometryQualifiedApertures": int(selection.sum()), "nominalHlaApertures": len(grid),
              "geometryOffsetsEastNorthArcsec": grid[selection].tolist(), "xDisplacementPx": dx[selection].tolist(),
              "physicalChip": chips[0, selection].tolist(), "exposureOrder": [row["file"] for row in records],
              "evaluatedModes": modes, "completeWcsUsed": True, "localPassbandCalibrated": False,
              "nativeExecutions": 0, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
