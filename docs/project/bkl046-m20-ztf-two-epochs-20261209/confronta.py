import json
from hashlib import file_digest
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from astropy.time import Time
import astropy.units as u
import numpy as np


def checked(root, path, digest):
    if Path(path).name != path:
        raise ValueError(path)
    path = root / path
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"Hash mismatch: {path.name}")
    return path


def sample(path, grid, expected_day, kind):
    with fits.open(path) as hdus:
        h, data = hdus[0].header, hdus[0].data
        date = Time(h["OBSMJD"], format="mjd", scale="utc").isot
        assert date.startswith(expected_day) and h["FIELDID"] == 1324 and h["FILTER"] == "ZTF_r"
        if kind == "science":
            assert (h["CCDID"],h["QID"],h["INFOBITS"]) == (3,1,0)
        else:
            assert (h["BIT01"],h["BIT11"]) == (1,11)
        x, y = WCS(h).world_to_pixel(grid)
        height, width = data.shape
        inside = np.isfinite(x) & np.isfinite(y) & (x>=0) & (y>=0) & (x<width-1) & (y<height-1)
        ix, iy = np.floor(x[inside]).astype(int), np.floor(y[inside]).astype(int)
        pixels = [data[iy+dy,ix+dx] for dy,dx in ((0,0),(0,1),(1,0),(1,1))]
        good = np.zeros(inside.shape, dtype=bool)
        if kind == "science":
            good[inside] = np.logical_and.reduce([np.isfinite(pixel) for pixel in pixels])
        else:
            good[inside] = (np.bitwise_or.reduce(pixels).astype(np.uint16) & 63485) == 0
        return inside, good, date, (x, y)


def main(work, base, out):
    first_sci=checked(base,"1800-20250509-sci-retry.fits","22f422163394bfe0241401211c9a53d873c148ff92299de1fe5b261db6671d33")
    first_mask=checked(base,"1800-ztf_20250509371586_001324_zr_c03_o_q1_mskimg.fits","41542eb64f1da0d183b3541c3370667b2de8a84a919559f12157c42f027b2099")
    rows=json.loads((work/"acquisizione.json").read_bytes())
    second=next(row for row in rows if row["stamp"] == "20250606328808" and row["kind"] == "mskimg")
    assert "sha256" in second
    second_mask=checked(work,second["file"],second["sha256"])
    recovery=work/"recupero.json"
    second_sci=None
    retrieved=None
    if recovery.is_file():
        retrieved=json.loads(recovery.read_bytes())
        assert retrieved["stamp"] == second["stamp"] and retrieved["kind"] == "sciimg"
        second_sci=checked(work,retrieved["file"],retrieved["sha256"])
    center=SkyCoord(270.675,-22.971666666666668,unit="deg")
    reports={}
    for half in (60,300,450):
        axis=np.linspace(-half,half,129)
        x,y=np.meshgrid(axis,axis)
        grid=center.spherical_offsets_by(x.ravel()*u.arcsec,y.ravel()*u.arcsec)
        _, af, a_date, _=sample(first_sci,grid,"2025-05-09","science")
        _, am, am_date, _=sample(first_mask,grid,"2025-05-09","mask")
        assert am_date==a_date
        first=am&af
        bm_covered, bm, b_date, mask_xy=sample(second_mask,grid,"2025-06-06","mask")
        row=dict(samples=grid.size,firstVerified=int(first.sum()),secondMaskCovered=int(bm_covered.sum()),
                 secondMaskAccepted=int(bm.sum()),mayInvalidJuneMaskAccepted=int((~first & bm).sum()),
                 mayInvalidJuneMaskRejected=int((~first & bm_covered & ~bm).sum()),
                 mayInvalidJuneOutsideMask=int((~first & ~bm_covered).sum()))
        if second_sci is not None:
            _, bf, bs_date, sci_xy=sample(second_sci,grid,"2025-06-06","science")
            assert bs_date==b_date
            offsets=[]
            for sc, ma in zip(sci_xy, mask_xy):
                delta=sc-ma
                offset=round(float(np.median(delta)))
                error=float(np.max(np.abs(delta-offset)))
                assert error<=1e-6 and np.all(np.floor(sc)-np.floor(ma)==offset)
                offsets.append(dict(offsetPixels=offset,maximumErrorPixels=error))
            row["juneScienceMaskWcsOffsets"]=offsets
            confirmed=bm&bf
            row.update(secondVerified=int(confirmed.sum()),validBoth=int((first&confirmed).sum()),
                       combinedValid=int((first|confirmed).sum()),
                       juneOnly=int((~first&confirmed).sum()))
        reports[str(half)]=row
    report=dict(schema="BKL046_M20_ZTF_EPOCH_SUPPORT_V1",grids=reports, firstObservation=a_date,
                secondObservation=b_date,secondMaskSha256=second["sha256"],
                secondScienceSha256=None if retrieved is None else retrieved["sha256"],
                secondScienceVerified=second_sci is not None, sameField=True, sameDetectorQuadrant=True,
                photometricTransferQualified=False,nativeExecutions=0,scientificClosures=0)
    with out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report,stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
