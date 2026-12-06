"""Audit each circular aperture separately for a DECam target near the CCD edge."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import warnings

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.io.fits.verify import VerifyWarning
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np

FIRST = "91ef1fd9ccb4f83b5c64d1a363eded6c3ed70d64826c164d82b2dffe5d0dd0ad"


def read(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name}: fingerprint differs")
    return data


def main(directory, output):
    initial = json.loads(read(directory / "riscontro.json", FIRST))
    target, = [row for row in initial["reports"] if row["target"] == "LMC-SMP-16"]
    row, = [item for item in target["detectorMeasurements"] if item.get("failed", {}).get("detail") ==
            "Insufficient detector margin for local audit"]
    chip, = row["detectorsContainingSource"]
    mask = row["fullMask"]
    science = row["scienceDetector"]
    for entry in (mask, science):
        read(directory / entry["name"], entry["sha256"])
    index = chip["actualFitsHduIndex"]
    position = SkyCoord(*target["positionDegrees"], unit="deg")
    with fits.open(directory / mask["name"], memmap=False) as stack, \
            fits.open(directory / science["name"], memmap=False) as instrument:
        dq, sci = stack[index], instrument[1]
        if (dq.header["CCDNUM"] != sci.header["CCDNUM"] or sci.header["CCDNUM"] != chip["ccdnum"]
                or stack[0].header["EXPNUM"] != instrument[0].header["EXPNUM"]):
            raise ValueError("CCD or exposure identity differs")
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=FITSFixedWarning, message=".*datfix.*")
            warnings.filterwarnings("ignore", category=VerifyWarning, message="The following header keyword is invalid.*")
            w = WCS(dq.header, fobj=stack).celestial
            sci_w = WCS(sci.header, fobj=instrument).celestial
        x, y = map(float, w.world_to_pixel(position))
        xs, ys = map(float, sci_w.world_to_pixel(position))
        if np.hypot(x-xs, y-ys) > .05:
            raise ValueError("Mask/science WCS disagreement")
        assert np.hypot(x-chip["xy"][0], y-chip["xy"][1]) < 1e-8
        xx, yy = np.meshgrid(round(x) + np.arange(-18, 19), round(y) + np.arange(-18, 19))
        sky = w.pixel_to_world(xx, yy)
        dist = position.separation(sky).arcsec
        nrow, ncol = dq.data.shape
        inside = (xx >= 0) & (xx < ncol) & (yy >= 0) & (yy < nrow)
        summary = []
        for radius in (.5, 1, 1.5, 3.5):
            circle = dist <= radius
            if np.any(circle & ~inside):
                summary.append({"radiusArcsec": radius, "outsidePixelCentres": int(np.count_nonzero(circle & ~inside))})
                continue
            flags = np.asarray(dq.data)[yy[circle], xx[circle]]
            raw = np.asarray(sci.data)[yy[circle], xx[circle]]
            summary.append({"radiusArcsec": radius, "totalPixels": len(flags),
                            "saturatedFlag3": int(np.count_nonzero(flags == 3)),
                            "bleedFlag4": int(np.count_nonzero(flags == 4)),
                            "sciencePeak": float(np.max(raw[np.isfinite(raw)]))})
        center = int(dq.data[round(y), round(x)])
        expnum = int(stack[0].header["EXPNUM"])
    result = {
        "schema": "BKL046_SMP16_N662_EDGE_APERTURE_DQ_RECOVERY_V1",
        "originalReportSha256": FIRST, "source": target["target"], "observation": row["observation"],
        "exposureNumber": expnum, "exposureSeconds": row["exposureSeconds"], "ccdnum": chip["ccdnum"],
        "scienceSha256": science["sha256"], "maskSha256": mask["sha256"],
        "centralFlag": center, "apertures": summary,
        "usedInExactMosaicVerified": False, "scientificClosure": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
