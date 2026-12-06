"""Check SMP31's registered raw detector values against amplifier header thresholds."""
from hashlib import md5, sha256
import json
from pathlib import Path
import re
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np

SCIENCE_REPORT = "532194c15c22f6fb48262a9f007b8957b798ec124f6f72f791a784d4d07c6bbd"
SOURCE = SkyCoord(77.3342916667, -67.7903333333, unit="deg")
RADII = (.5, 1, 1.5, 3.5)


def verify(path, expected, length=None, catalog_md5=None):
    m, s = md5(usedforsecurity=False), sha256()
    if length is not None and path.stat().st_size != length:
        raise ValueError(f"{path.name}: unexpected length")
    with path.open("rb") as f:
        while chunk := f.read(2**20):
            s.update(chunk)
            if catalog_md5 is not None:
                m.update(chunk)
    if s.hexdigest() != expected or (catalog_md5 is not None and m.hexdigest() != catalog_md5):
        raise ValueError(f"{path.name}: unverified archive bytes")


def section(value):
    match = re.fullmatch(r"\[\s*(\d+):(\d+)\s*,\s*(\d+):(\d+)\s*\]", value)
    if not match:
        raise ValueError(f"Unknown FITS section {value!r}")
    a, b, c, d = map(int, match.groups())
    return ((a, b), (c, d))


def map_section(coords, here, there):
    output = []
    for pos, (start, end), (dest_start, dest_end) in zip(coords, here, there, strict=True):
        if abs(end-start) != abs(dest_end-dest_start):
            raise ValueError("Detector and raw sections have different spans")
        output.append(dest_start + np.sign(end-start)*np.sign(dest_end-dest_start)*(pos-start))
    return np.array(output, dtype=np.int64)


def inside(coords, rect):
    valid = np.ones_like(coords[0], dtype=bool)
    for pos, ends in zip(coords, rect, strict=True):
        valid &= (pos >= min(ends)) & (pos <= max(ends))
    return valid


def inspect(directory, reduced_dir, item, row):
    raw_path = directory / item.get("name", item.get("file"))
    verify(raw_path, item["sha256"], item["bytes"], item.get("md5"))
    inst = row["scienceDetector"]
    dq = row["fullMask"]
    inst_path, dq_path = reduced_dir / inst["name"], reduced_dir / dq["name"]
    verify(inst_path, inst["sha256"])
    verify(dq_path, dq["sha256"])
    with fits.open(raw_path, memmap=False) as raw, fits.open(inst_path, memmap=False) as science, fits.open(dq_path, memmap=False) as flags:
        exp = item["exposure"]
        if any(f[0].header["EXPNUM"] != exp for f in (raw, science, flags)):
            raise ValueError("Exposure identifiers disagree")
        h = science[1]
        q = flags[row["detectorsContainingSource"][0]["actualFitsHduIndex"]]
        index, = [i for i, unit in enumerate(raw) if unit.header.get("CCDNUM") == 25
                  and unit.header.get("EXTNAME") == "S1"]
        r = raw[index]
        if (h.header["CCDNUM"], q.header["CCDNUM"], q.header["EXTNAME"], h.header["EXTNAME"]) != (25,25,"S1","S1"):
            raise ValueError("Reduced masks and detector do not match raw S1")
        wcs = WCS(h.header, fobj=science).celestial
        x, y = map(float, wcs.world_to_pixel(SOURCE))
        xx, yy = np.meshgrid(round(x)+np.arange(-30, 31), round(y)+np.arange(-30, 31))
        if (xx.min() < 0 or yy.min() < 0 or xx.max() >= h.data.shape[1] or yy.max() >= h.data.shape[0]):
            raise ValueError("Reference stamp exceeds detector")
        rd = section(h.header["DETSEC"])
        rr = section(r.header["DETSEC"])
        ccd = section(science[0].header["CCDSEC"])
        translation = (h.header["LTV1"], h.header["LTV2"])
        if (h.header["LTM1_1"], h.header["LTM2_2"], *translation) != (1, 1, -1, -1):
            raise ValueError("Unexpected reduced physical pixel transform")
        if tuple(abs(a-b)-1 for a,b in ccd) != h.data.shape[::-1]:
            raise ValueError("Reduced array is inconsistent with its CCD section and LTV")
        physical = map_section([xx+2, yy+2], ccd, rr)
        if not np.all(inside(physical, rd)):
            raise ValueError("Target falls outside reduced useful DETSEC")
        if not np.all(inside(physical, rr)):
            raise ValueError("Observed target lies outside raw physical detector")
        rawcoords = map_section(physical, rr, section(r.header["DATASEC"]))
        if (rawcoords.min() < 1 or rawcoords[0].max() > r.data.shape[1] or rawcoords[1].max() > r.data.shape[0]):
            raise ValueError("Raw coordinate projection exceeds detector")
        ax, ay = rawcoords - 1
        raw_data = np.asarray(r.data[ay, ax], dtype=float)
        calibrated = np.asarray(h.data[yy, xx], dtype=float)
        quality = q.data[yy, xx]
        radial = SOURCE.separation(wcs.pixel_to_world(xx, yy)).arcsec
        clean_wings = (quality == 0) & (radial > 1.5) & (radial <= 6)
        if clean_wings.sum() < 100:
            raise ValueError("Insufficient observed wing support to verify registration")
        cs = calibrated[clean_wings]
        observed_corr = float(np.corrcoef(raw_data[clean_wings], cs)[0,1])
        offsets = {}
        for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
            remote = r.data[ay+dy, ax+dx]
            offsets[f"{dx},{dy}"] = float(np.corrcoef(remote[clean_wings], cs)[0,1])
        if not (observed_corr >= .9 and observed_corr > max(offsets.values())):
            raise ValueError(f"Physical registration failed empirical check {observed_corr} {offsets}")

        amp = {}
        membership = np.zeros_like(quality)
        for label in "AB":
            key = "DATASEC"+label
            complete = inside(rawcoords, section(r.header[key]))
            membership += complete
            threshold = float(r.header["SATURAT"+label])
            if not np.isfinite(threshold) or threshold <= 0:
                raise ValueError("Invalid raw amplifier saturation threshold")
            count = []
            for radius in RADII:
                inside_radius = (radial <= radius) & complete
                subset = raw_data[inside_radius]
                if not subset.size:
                    continue
                count.append({"radiusArcsec": radius, "pixels": len(subset), "rawPeak": float(subset.max()),
                              "rawPeakFractionOfHeaderThreshold": float(subset.max()/threshold),
                              "atOrAboveRawThreshold": int(np.count_nonzero(subset >= threshold)),
                              "rawAtOrAboveAndDq3or4": int(np.count_nonzero(
                                  inside_radius & (raw_data >= threshold) & np.isin(quality, [3, 4]))),
                              "calibratedPeak": float(calibrated[inside_radius].max()),
                              "dq3": int(np.count_nonzero(quality[inside_radius] == 3)),
                              "dq4": int(np.count_nonzero(quality[inside_radius] == 4))})
            if count:
                amp[label] = {"threshold": threshold, "gainElectronsPerAdu": r.header["GAIN"+label], "apertures": count}
        if np.any(membership[radial <= 3.5] != 1):
            raise ValueError("Ambiguous raw amplifier assignment")
        return {"exp": exp, "exposureSeconds": float(raw[0].header["EXPTIME"]), "rawS1Hdu": index,
                "rawUnit": r.header["BUNIT"], "registrationCorrelation": observed_corr, "offsetCorrelations": offsets,
                "rawTrimMapping": {k:r.header.get(k) for k in ("DATASEC","DATASECA","DATASECB","DETSEC")},
                "reducedDetsec": h.header["DETSEC"], "reducedSaturate": h.header["SATURATE"],
                "rawAmplifiers": amp, "rawId": item, "reducedId": inst, "qualityId": dq}


def main(directory, reduced, control, output):
    verify(reduced / "riscontro.json", SCIENCE_REPORT)
    rows = {r["measurement"]["exposureNumber"]: r for r in
            json.loads((reduced / "riscontro.json").read_bytes())["observations"]}
    manifest = json.loads(control.read_bytes())
    checked = [inspect(directory, reduced, entry, rows[entry["exposure"]]) for entry in manifest.get("files", manifest.get("exposures", []))]
    result = {"schema": "BKL046_SMP31_RAW_SIGNAL_AND_DQ_V1", "rawManifestSha256": sha256(control.read_bytes()).hexdigest(),
              "reducedReportSha256": SCIENCE_REPORT, "observed": checked, "absoluteLinearityQualified": False,
              "nativeSaturatedCoreRecovered": False, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))