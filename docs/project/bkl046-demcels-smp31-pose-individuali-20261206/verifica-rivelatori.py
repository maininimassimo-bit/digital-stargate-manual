"""Locate SMP31 on the true DECam mask CCDs and verify their post-2014 DQ flags."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import md5, sha256
import json
from pathlib import Path
import sys
import time
from urllib.request import urlopen
import warnings

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.io.fits.verify import VerifyWarning
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np

FIRST = "5f0c125fbc5076079a06ea38680afb380200e2ad0f7c7277e6e8586fdce90c9b"
ARCHIVE = "https://astroarchive.noirlab.edu"
TARGET = SkyCoord(77.3342916667, -67.7903333333, unit="deg")
RADII = (.5, 1, 1.5, 3.5)


def data(path, address, digest=None, cap=32_000_000):
    if not path.exists():
        for attempt in range(3):
            try:
                with urlopen(address, timeout=50) as stream:
                    blob = stream.read(cap + 1)
                if len(blob) > cap or not blob.startswith(b"SIMPLE  ="):
                    raise ValueError("Invalid archive FITS payload")
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(attempt + 1)
        if digest and md5(blob).hexdigest() != digest:
            raise ValueError("Archive MD5 differs for full file")
        with path.open("xb") as file:
            file.write(blob)
    blob = path.read_bytes()
    if digest and md5(blob).hexdigest() != digest:
        raise ValueError("Stored archive MD5 differs for full file")
    return sha256(blob).hexdigest()


def wcs(header, container):
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=FITSFixedWarning, message=".*datfix.*")
        return WCS(header, fobj=container).celestial


def locate(path):
    hits = []
    with fits.open(path, memmap=False) as stack:
        for index, hdu in enumerate(stack[1:], 1):
            h = hdu.header
            if "CCDNUM" not in h or "CTYPE1" not in h:
                continue
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", category=VerifyWarning, message="The following header keyword is invalid.*")
                coord = wcs(h, stack)
            x, y = map(float, coord.world_to_pixel(TARGET))
            nx, ny = h["NAXIS1"], h["NAXIS2"]
            if -.5 <= x < nx - .5 and -.5 <= y < ny - .5:
                hits.append((index, h["CCDNUM"], h["EXTNAME"], x, y))
    return hits


def inspect(path, index, science, ccd, x_original, y_original):
    with fits.open(path, memmap=False) as dqm, fits.open(science, memmap=False) as img:
        primary = dqm[0].header
        mask = dqm[index]
        s = img[1]
        header = mask.header
        if not (s.header["CCDNUM"] == header["CCDNUM"] == ccd
                and s.header["EXTNAME"] == header["EXTNAME"]
                and img[0].header["EXPNUM"] == primary["EXPNUM"]):
            raise ValueError("Science/MASK CCD or exposure identity differs")
        wc = wcs(header, dqm)
        x, y = map(float, wcs(s.header, img).world_to_pixel(TARGET))
        if np.hypot(x - x_original, y - y_original) > .05:
            raise ValueError("Mask/science WCS disagreement")
        nx, ny = header["NAXIS1"], header["NAXIS2"]
        cx, cy = round(x), round(y)
        side = 18
        xx, yy = np.meshgrid(cx + np.arange(-side, side+1), cy + np.arange(-side, side+1))
        if xx.min() < 0 or yy.min() < 0 or xx.max() >= nx or yy.max() >= ny:
            raise ValueError("Insufficient detector margin for local audit")
        raw, sci = np.asarray(mask.data)[yy, xx], np.asarray(s.data, dtype=float)[yy, xx]
        if np.any(~np.isin(raw, np.arange(9))):
            raise ValueError("Unexpected DQ enumeration")
        e, n = TARGET.spherical_offsets_to(wc.pixel_to_world(xx, yy))
        distances = np.hypot(e.arcsec, n.arcsec)
        out = []
        for radius in RADII:
            inner = distances <= radius
            values, count = np.unique(raw[inner], return_counts=True)
            out.append({
                "radiusArcsec": radius, "totalPixels": int(inner.sum()),
                "flags": {str(k): int(v) for k, v in zip(values, count, strict=True)},
                "finitePeak": float(np.max(sci[inner & np.isfinite(sci)])),
                "saturatedFlag3": int(np.count_nonzero(inner & (raw == 3))),
                "bleedFlag4": int(np.count_nonzero(inner & (raw == 4))),
            })
        return {
            "detectorXY": [x, y], "chip": header["EXTNAME"], "ccdnum": int(ccd),
            "exposureNumber": int(primary["EXPNUM"]), "pipelineVersion": primary.get("PLVER"),
            "maskAtNearestPixel": int(np.asarray(mask.data)[cy, cx]),
            "scienceHeaderSaturate": s.header.get("SATURATE"), "maskMetrics": out,
        }


def one(work, row):
    basis = {"observation": row["observation"], "exposureSeconds": row["exposureSeconds"],
             "archiveHduIndexReportedBySia": row["archiveHduIndexReportedBySia"]}
    mask, science = row["ood"], row["ooi"]
    mask_md5 = mask["parentFileMd5"]
    base = work / mask["archiveName"]
    mask_url = f"{ARCHIVE}/api/retrieve/{mask_md5}/"
    try:
        verify = data(base, mask_url, mask_md5)
        hits = locate(base)
        basis.update(fullMask=dict(name=base.name, sha256=verify, url=mask_url, md5=mask_md5),
                     detectorsContainingSource=[{"actualFitsHduIndex": index, "ccdnum": ccd,
                                                  "chip": name, "xy": [x, y]} for index, ccd, name, x, y in hits])
        if len(hits) != 1:
            raise ValueError("Source has no unique detector in the full mask")
        index, ccd, _, x, y = hits[0]
        address = f"{ARCHIVE}/api/retrieve/{science['parentFileMd5']}/?hdus=0,{index}"
        name = science["archiveName"].replace(".fits.fz", f"-corrected-hdu{index:02}.fits")
        path = work / name
        sha = data(path, address)
        basis["scienceDetector"] = {"name": name, "url": address, "sha256": sha}
        basis["measurement"] = inspect(base, index, path, ccd, x, y)
    except (OSError, ValueError, KeyError) as exc:
        basis["failed"] = {"type": type(exc).__name__, "detail": str(exc)}
    return basis


def main(work, output):
    raw = (work / "acquisizione.json").read_bytes()
    if sha256(raw).hexdigest() != FIRST:
        raise ValueError("Archive snapshot differs")
    inputs = []
    for item in json.loads(raw)["exposures"]:
        item["archiveHduIndexReportedBySia"] = item["archiveHduIndex"]
        inputs.append(item)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(lambda row: one(work, row), inputs))
    result = {
        "schema": "BKL046_SMP31_N662_INDIVIDUAL_SATURATION_FLAGS_V1",
        "initialAcquisitionSha256": FIRST, "cataloguePosition": [TARGET.ra.deg, TARGET.dec.deg],
        "imageAndMaskExplicitlyMatchedByCcdAndExposure": True,
        "observations": rows, "stackExactContributionListVerified": False, "scientificClosure": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))

