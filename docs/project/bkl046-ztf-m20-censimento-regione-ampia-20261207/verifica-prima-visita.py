from hashlib import sha256
import json
from math import hypot
from pathlib import Path
import sys

sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np
import warnings

warnings.filterwarnings("ignore", category=FITSFixedWarning)

FILES = {
    "riscontro.json": "919c3c30a6390defda76b69f6498f796ae024787dfdee6b41796cc1297fea9b9",
    "prima-visita-sciimg.fits.gz": "ac8910bacebc907e4b1e32ac917a108d78ebb6455afd3d1f59907fb08675fa3b",
    "prima-visita-mskimg.fits.gz": "eed79c4b8e0720e52494d59718f5dcc085c44db9a163b5efb2f17535235ebfba",
}


def main(folder):
    for name, digest in FILES.items():
        if sha256((folder / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Digest mismatch: {name}")
    roster = json.loads((folder / "riscontro.json").read_bytes())["broad"]["isolatedStars"]
    candidates = [s for s in roster if hypot(s["dxArcsec"], s["dyArcsec"]) <= 21 * 60]
    images = []
    for kind in ("sciimg", "mskimg"):
        with fits.open(folder / f"prima-visita-{kind}.fits.gz") as h:
            h.verify("exception")
            header = h[0].header
            if (header["FIELDID"] != 282 or header["CCD_ID"] != 8 or header["FILTER"] != "ZTF_r"
                    or abs(header["OBSJD"] - 2458654.855162) > 2e-7):
                raise ValueError("Unexpected ZTF visit")
            images.append((h[0].data.copy(), header, WCS(header).celestial))
    data, header, dwcs = images[0]
    masks, mh, mwcs = images[1]
    if ((header["CCDID"], header["QID"]) != (8, 1) or abs(header["OBSJD"] - mh["OBSJD"]) > 1e-8
            or header["SATURATE"] <= 0):
        raise ValueError("Mismatched or uncalibrated mask")
    if len(candidates) != 31:
        raise ValueError("Changed candidate circle")
    tests = []
    axis = np.arange(-4, 5)
    for star in candidates:
        xy = dwcs.world_to_pixel_values(star["ra"], star["dec"])
        mxy = mwcs.world_to_pixel_values(star["ra"], star["dec"])
        x, y = np.rint(xy).astype(int)
        mx, my = np.rint(mxy).astype(int)
        rows, cols, mr, mc = y + axis, x + axis, my + axis, mx + axis
        status = "available"
        if not (min(rows[0], cols[0], mr[0], mc[0]) >= 0 and
                rows[-1] < data.shape[0] and cols[-1] < data.shape[1] and
                mr[-1] < masks.shape[0] and mc[-1] < masks.shape[1]):
            status = "outside"
        elif not np.allclose(np.array(xy) - [x, y], np.array(mxy) - [mx, my], atol=.02, rtol=0):
            status = "maskGridMismatch"
        else:
            pixels = data[np.ix_(rows, cols)]
            bits = masks[np.ix_(mr, mc)].astype(np.uint16)
            if np.any(bits & (65535 ^ 2050)) or not np.isfinite(pixels).all():
                status = "maskedOrNonfinite"
            elif pixels.max() >= .8 * header["SATURATE"]:
                status = "nearSaturation"
        tests.append(dict(id=star["id"], status=status))
    return dict(schema="BKL046_M20_WIDE_CUTOUT_FIRST_VISIT_V1", visit="20190620354757",
                candidates=len(candidates), retained=sum(row["status"] == "available" for row in tests),
                shape=data.shape, tests=tests, pins=FILES, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), indent=2, sort_keys=True, allow_nan=False))