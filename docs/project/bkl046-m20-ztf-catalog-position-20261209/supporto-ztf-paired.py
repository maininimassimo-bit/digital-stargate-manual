import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import astropy.units as u
import numpy as np

from hashlib import file_digest


def checked(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Unexpected input hash {path.name}")


def main(work, output):
    sci_path = work / "1800-20250509-sci-retry.fits"
    mask_path = work / "1800-ztf_20250509371586_001324_zr_c03_o_q1_mskimg.fits"
    sci_sha = "22f422163394bfe0241401211c9a53d873c148ff92299de1fe5b261db6671d33"
    mask_sha = "41542eb64f1da0d183b3541c3370667b2de8a84a919559f12157c42f027b2099"
    checked(sci_path, sci_sha)
    checked(mask_path, mask_sha)
    catalog = SkyCoord(270.675, -22.971666666666668, unit="deg")
    grids = {"center": SkyCoord([catalog])}
    for half in (60, 300, 450):
        x, y = np.meshgrid(*[np.linspace(-half, half, 129)] * 2)
        grids[str(half)] = catalog.spherical_offsets_by(x.ravel()*u.arcsec, y.ravel()*u.arcsec)
    results = {}
    with fits.open(sci_path) as science, fits.open(mask_path) as mask:
        science, mask = science[0], mask[0]
        for key in ("FIELDID", "FILTER", "OBSMJD", "EXPTIME", "BIT01", "BIT11"):
            assert science.header[key] == mask.header[key], key
        assert science.header["CCDID"] == 3 and science.header["QID"] == 1
        assert science.shape == mask.shape
        sw, mw = WCS(science.header), WCS(mask.header)
        height, width = science.shape
        for label, grid in grids.items():
            sx, sy = sw.world_to_pixel(grid)
            mx, my = mw.world_to_pixel(grid)
            error = float(np.max(np.hypot(sx-mx, sy-my)))
            assert np.isfinite(error) and error <= 1e-6, error
            inside = np.isfinite(sx) & np.isfinite(sy) & (sx >= 0) & (sy >= 0) & (sx < width-1) & (sy < height-1)
            ix, iy = np.floor(sx[inside]).astype(int), np.floor(sy[inside]).astype(int)
            assert np.array_equal(ix, np.floor(mx[inside]).astype(int))
            assert np.array_equal(iy, np.floor(my[inside]).astype(int))
            neighbors = [(iy+dy, ix+dx) for dy, dx in ((0,0), (0,1), (1,0), (1,1))]
            finite = np.logical_and.reduce([np.isfinite(science.data[index]) for index in neighbors])
            flags = np.bitwise_or.reduce([mask.data[index] for index in neighbors]).astype(np.uint16)
            usable = (flags & (65535 ^ 2050)) == 0
            results[label] = dict(samples=grid.size, covered=int(inside.sum()), allFinite=int(finite.sum()),
                                  finiteAndMaskAccepted=int((finite & usable).sum()),
                                  finiteAndZeroFlag=int((finite & (flags == 0)).sum()),
                                  maximumWcsDisagreementPixel=error)
        report = dict(schema="BKL046_TRIFID_ZTF_SCIENCE_MASK_SUPPORT_V1", scienceSha256=sci_sha,
                      maskSha256=mask_sha, exposureSeconds=science.header["EXPTIME"],
                      magzp=science.header["MAGZP"], excludedMask=65535^2050,
                      grids=results, photometricTransferQualified=False, scientificClosures=0,
                      nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
