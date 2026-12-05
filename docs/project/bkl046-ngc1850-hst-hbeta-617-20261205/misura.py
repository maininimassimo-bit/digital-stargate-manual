import hashlib
import json
from pathlib import Path
import sys
import warnings

from astropy.io import fits
from astropy.time import Time
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np


FROZEN = (
    ("F487N", "ibch01tuq_flt.fits", "844952ecad9c9ca5d72ee9307d7de5e154cf4cef5a85b512ce0d53ac1ba3c824"),
    ("FQ492N", "ibch01vcq_flt.fits", "8825a30c7c1eea7fd17bf286ceeddf0715b391fd48615cae41809ce0da410a95"),
)
GAIA = (77.16855186683, -68.76546284541, 1.604, -.735)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def inspect(path, band, expected, offsets):
    assert digest(path)==expected
    with fits.open(path,memmap=False) as ff:
        primary=ff[0].header
        assert primary["FILTER"]==band and primary["ROOTNAME"].lower()==path.name.split("_")[0]
        sci,=[r for r in ff if r.name=="SCI"]
        assert sci.header["BUNIT"].strip()=="ELECTRONS"
        wcs=WCS(sci.header,fobj=ff)
        year=Time((primary["EXPSTART"]+primary["EXPEND"])/2,format="mjd",scale="utc").jyear
        ra,dec,pma,pmd=GAIA
        cos_dec=np.cos(np.deg2rad(dec))
        world=np.array([ra+pma*(year-2016)/(3_600_000*cos_dec),dec+pmd*(year-2016)/3_600_000])
        points=world+np.array(offsets)/np.array([3600*cos_dec,3600])
        predicted=wcs.all_world2pix(points,0)
        data,err,dq=sci.data,ff["ERR",sci.ver].data,ff["DQ",sci.ver].data
        rows=[]
        for i,(x,y) in enumerate(predicted):
            xx,yy=map(round,(x,y))
            stamp=data[yy-8:yy+9,xx-8:xx+9].astype(float)
            noise=err[yy-8:yy+9,xx-8:xx+9].astype(float)
            flags=dq[yy-8:yy+9,xx-8:xx+9]
            if stamp.shape!=(17,17):
                rows.append(dict(index=i,status="OUTSIDE_STAMP",predictedXY=[x,y]))
                continue
            ok=(flags==0)&np.isfinite(stamp)&np.isfinite(noise)&(noise>0)
            gx,gy=np.meshgrid(np.arange(xx-8,xx+9),np.arange(yy-8,yy+9))
            delta=np.hypot(gx-x,gy-y)
            fits_=[]
            for centre in [(x,y), *zip(gx[delta<=2],gy[delta<=2])]:
                cx,cy=centre
                radial=np.hypot(gx-cx,gy-cy)
                core=radial<=1.55
                sky=(radial>=3)&(radial<=5)&ok
                if core.sum()<5 or not np.all(ok[core]) or sky.sum()<20:
                    continue
                background=np.median(stamp[sky])
                net=float(np.sum(stamp[core]-background))
                variance=float(np.sum(noise[core]**2))+(core.sum()*1.253*np.median(noise[sky])/np.sqrt(sky.sum()))**2
                fits_.append(dict(centre=[float(cx),float(cy)],offsetPixel=float(np.hypot(cx-x,cy-y)),
                                  netElectrons=net,snrDiagonal=net/np.sqrt(variance),
                                  forced=(cx,cy)==(x,y)))
            rows.append(dict(index=i,status="MEASURED" if fits_ else "NO_VALID_APERTURE",
                             predictedXY=[x,y],validApertures=len(fits_),
                             nominal=next((r for r in fits_ if r["forced"]),None),
                             maximumSnr=max(fits_,key=lambda r:r["snrDiagonal"]) if fits_ else None))
        raw_photflam=sci.header.get("PHOTFLAM",primary.get("PHOTFLAM"))
        return dict(filter=band,name=path.name,fitsSha256=expected,exposureSeconds=primary["EXPTIME"],
                    epoch=year,detectorChip=sci.header["CCDCHIP"],detectorShape=list(data.shape),
                    photflamHeader=raw_photflam,validPhotflamHeader=raw_photflam is not None and raw_photflam>0,
                    measurements=rows)


def main():
    directory, companions, output=map(Path,sys.argv[1:])
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    prior_sha="eeeff60ce2fe7b378a297e8b7fd3539d4f56ba5df248c9c5f4a26152c92df019"
    assert digest(companions)==prior_sha
    neighbours=json.loads(companions.read_bytes())["frames"][0]["knownHstNeighbours"]
    offsets=[[0,0]]+[x["source"]["eastNorthArcsec"] for x in neighbours]
    assert len(offsets)==4
    exposures=[inspect(directory/name,band,sha,offsets) for band,name,sha in FROZEN]
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema="BKL046_NGC1850_HST_BALMER_APERTURE_V1",offsetsEastNorthArcsec=offsets,
                       companionReportSha256=prior_sha,exposures=exposures,
                       differentialStellarContinuumMeasured=False,betaLineFluxMeasured=False,
                       independentSpectrumQualified=False),f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
