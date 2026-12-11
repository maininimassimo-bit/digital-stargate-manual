"""Check whether a non-identical IRSA cutout corroborates the exact stored pixels."""
from hashlib import sha256
from io import BytesIO
import gzip
import json
from pathlib import Path
import runpy
import subprocess
import warnings

from astropy.io.fits import open as open_fits
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np


HERE = Path(__file__).resolve().parent


def main():
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    prior = runpy.run_path(str(HERE / "provenienza.py"))
    row = json.loads((HERE / "provenienza.json").read_bytes())["attempts"][0]
    if row["url"] != prior["BASE"] + "?center=270.675,-22.9716666667&size=18arcmin&gzip=true":
        raise ValueError("Unexpected archive URL")
    request = subprocess.run(["curl.exe", "--silent", "--show-error", "--fail", "--max-time", "22",
                              "--max-filesize", str(prior["CAP"]), row["url"]], capture_output=True, check=True)
    raw = request.stdout
    if raw.startswith(b"\x1f\x8b"):
        with gzip.GzipFile(fileobj=BytesIO(raw)) as stream:
            raw = stream.read(prior["CAP"] + 1)
    if sha256(raw).hexdigest() != row["sha256"] or len(raw) != row["bytes"]:
        raise ValueError("Public-response bytes changed")
    leaf = prior["BASE"].rsplit("/", 1)[1]
    local = (prior["ACQUISITION"] / "fits" / leaf).read_bytes()
    if sha256(local).hexdigest() != prior["PIN"]:
        raise ValueError("Stored-response bytes changed")
    with open_fits(BytesIO(local)) as stored, open_fits(BytesIO(raw)) as public:
        a, b = stored[0], public[0]
        keys = ("FILENAME", "OBSJD", "FIELDID", "CCD_ID", "QID", "FILTER", "EXPTIME", "INFOBITS")
        if any(a.header[k] != b.header[k] for k in keys):
            raise ValueError("Exposure header identity differs")
        aw, bw = WCS(a.header).celestial, WCS(b.header).celestial
        height, width = b.data.shape
        ys, xs = np.indices((height, width))
        dx, dy = aw.world_to_pixel(bw.pixel_to_world(xs, ys))
        sx = int(np.rint(np.median(dx - xs)))
        sy = int(np.rint(np.median(dy - ys)))
        wcs_error = float(max(np.max(np.abs(dx - xs - sx)), np.max(np.abs(dy - ys - sy))))
        if wcs_error > 1e-4:
            raise ValueError("WCS grids are not aligned by an integer shift")
        x0, x1 = max(0, -sx), min(width, a.data.shape[1] - sx)
        y0, y1 = max(0, -sy), min(height, a.data.shape[0] - sy)
        if x1 <= x0 or y1 <= y0:
            raise ValueError("No geometric overlap")
        stored_overlap = a.data[y0+sy:y1+sy, x0+sx:x1+sx]
        public_overlap = b.data[y0:y1, x0:x1]
        if stored_overlap.dtype != public_overlap.dtype or not np.array_equal(
                stored_overlap.view(">u4"), public_overlap.view(">u4")):
            raise ValueError("Overlapping pixels differ")
    return {"schema": "BKL046_ZTF_FITS_PUBLIC_PIXEL_CORROBORATION_V1", "url": row["url"],
            "publicSha256": row["sha256"], "storedSha256": prior["PIN"], "headerKeysMatched": len(keys),
            "equalBitPatterns": (x1-x0)*(y1-y0), "gridShift": [sx, sy], "maxWcsResidualPixels": wcs_error,
            "originalUrlProven": False, "localFitsReplaced": False}


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, allow_nan=False))