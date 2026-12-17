from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import astropy.units as u
import numpy as np


def pinned(path, digest):
    with path.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == digest, path.name
    return path


def analyze(science, mask, grid, field, ccd, quadrant):
    with fits.open(science) as sci_hdus, fits.open(mask) as mask_hdus:
        s, m = sci_hdus[0], mask_hdus[0]
        for key in ("FIELDID", "FILTER", "OBSMJD", "EXPTIME"):
            assert s.header[key] == m.header[key], key
        assert (s.header["FIELDID"],s.header["CCDID"],s.header["QID"],s.header["FILTER"],s.header["INFOBITS"]) == (field,ccd,quadrant,"ZTF_r",0)
        assert (m.header["BIT01"],m.header["BIT11"]) == (1,11)
        wcs_s, wcs_m = WCS(s.header), WCS(m.header)
        sx, sy = wcs_s.world_to_pixel(grid)
        mx, my = wcs_m.world_to_pixel(grid)
        offsets=[]
        for sc, ma in ((sx,mx),(sy,my)):
            delta=sc-ma
            offset=round(float(np.median(delta)))
            error=float(np.max(np.abs(delta-offset)))
            assert error<=1e-6 and np.all(np.floor(sc)-np.floor(ma)==offset)
            offsets.append(dict(pixels=offset, maximumErrorPixels=error))
        for x,y,img in ((sx,sy,s),(mx,my,m)):
            h,w=img.shape
            assert np.all((x>=0)&(y>=0)&(x<w-1)&(y<h-1)), img.shape
        def neighbors(data, x, y):
            ix,iy=np.floor(x).astype(int),np.floor(y).astype(int)
            return [data[iy+dy,ix+dx] for dy,dx in ((0,0),(0,1),(1,0),(1,1))]
        finite=np.logical_and.reduce([np.isfinite(v) for v in neighbors(s.data,sx,sy)])
        flags=np.bitwise_or.reduce(neighbors(m.data,mx,my)).astype(np.uint16)&63485
        descriptions={str(bit):str(m.header.comments[f"BIT{bit:02}"]) for bit in range(16)
                      if f"BIT{bit:02}" in m.header}
        return finite & (flags==0), flags, dict(field=field,ccd=ccd,quadrant=quadrant,
               obstimeMjd=s.header["OBSMJD"],exptime=s.header["EXPTIME"],
               nonfinite=int((~finite).sum()),wcsOffsets=offsets,flagDescriptions=descriptions)


def main(work, may, june, dest):
    sources = (
        (may, "1800-20250509-sci-retry.fits", "22f422163394bfe0241401211c9a53d873c148ff92299de1fe5b261db6671d33",
         "1800-ztf_20250509371586_001324_zr_c03_o_q1_mskimg.fits", "41542eb64f1da0d183b3541c3370667b2de8a84a919559f12157c42f027b2099", (1324,3,1)),
        (june, "retry-1200-20250606-sci.fits", "04e1ff223af3519567e1bdbd6ba029c2845c858289b8d21f29681c2a25150f92",
         "1100-ztf_20250606328808_001324_zr_c03_o_q1_mskimg.fits", "a09092b38b4ab1c2d5923c970cccbdd9890c5fc61d16f43179dd0db4d271d992", (1324,3,1)),
    )
    a = next(r for r in json.loads((work/"acquisizione.json").read_bytes()) if r["stamp"]=="20250716273877" and r["kind"]=="sciimg")
    b = json.loads((work/"recupero.json").read_bytes())
    assert b["stamp"]==a["stamp"] and b["kind"]=="mskimg"
    sources += ((work,a["file"],a["sha256"],b["file"],b["sha256"],(282,11,2)),)
    center=SkyCoord(270.675,-22.971666666666668,unit="deg")
    axis=np.linspace(-450,450,129)
    x,y=np.meshgrid(axis,axis)
    grid=center.spherical_offsets_by(x.ravel()*u.arcsec,y.ravel()*u.arcsec)
    data=[]
    for root, sci, sci_sha, mask, mask_sha, ids in sources:
        good, flags, info=analyze(pinned(root/sci,sci_sha),pinned(root/mask,mask_sha),grid,*ids)
        info.update(scienceSha256=sci_sha,maskSha256=mask_sha,usable=int(good.sum()))
        data.append((good,flags,info))
    (v1,f1,p1),(v2,f2,p2),(v3,f3,p3)=data
    assert (v1.sum(), v2.sum(), (v1|v2).sum()) == (16515,16536,16545)
    shared=~(v1|v2)
    counts=Counter(f"{int(a)}:{int(b)}" for a,b in zip(f1[shared],f2[shared]))
    final=shared&~v3
    report=dict(schema="BKL046_M20_ZTF_DQ_DETECTOR_CROSSCHECK_V1",samples=grid.size,
                exposures=[p1,p2,p3],mayJuneBothRejected=int(shared.sum()),
                sharedMasksByFlagPair=dict(counts), julyRecovered=int((shared&v3).sum()),
                allThreeRejected=int(final.sum()), usableAllThree=int((v1&v2&v3).sum()),
                residualMaskTriples=dict(Counter(f"{int(a)}:{int(b)}:{int(c)}" for a,b,c in zip(f1[final],f2[final],f3[final]))),
                nativeExecutions=0,photometricTransferQualified=False,scientificClosures=0)
    with dest.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
