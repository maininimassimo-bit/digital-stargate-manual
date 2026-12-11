from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import numpy as np
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS

BASE="b12df1694e5b85fddad6de75be9cb16fe57786c756825d2e9d64a43b4e07dcf5"
RUNNER="3431a9f8dc116a88ed04217fb227264d636e68831cecf2d17cf75b3fbf790f33"


def projected(sky, mask_path, policy, source=None):
    raw=fits.getdata(mask_path).astype(np.uint16)
    wcs=WCS(fits.getheader(mask_path),naxis=2)
    if source is not None:
        data=fits.getdata(source)
        assert data.shape==raw.shape
    x,y=wcs.world_to_pixel(sky)
    height,width=raw.shape
    inside=np.isfinite(x)&np.isfinite(y)&(x>=0)&(y>=0)&(x<width-1)&(y<height-1)
    i,j=np.floor(x[inside]).astype(int),np.floor(y[inside]).astype(int)
    offsets=((0,0),(0,1),(1,0),(1,1))
    flags=np.bitwise_or.reduce([raw[j+dy,i+dx] for dy,dx in offsets])
    unflagged=(flags&policy)==0
    if source is not None:
        unflagged&=np.all([np.isfinite(data[j+dy,i+dx]) for dy,dx in offsets],axis=0)
    usable=np.zeros(sky.size,dtype=bool)
    usable[inside]=unflagged
    all_flags=np.zeros(sky.size,dtype=np.uint16)
    all_flags[inside]=flags&policy
    return inside,usable,all_flags


def main(work,old,target,output):
    assert sha256((work/"misura.py").read_bytes()).hexdigest()==RUNNER
    adapter=runpy.run_path(str(work/"misura.py"))
    adapter["checked"](target,adapter["TARGET"])
    base=(work/"riscontro.json").read_bytes()
    assert sha256(base).hexdigest()==BASE
    baseline=json.loads(base)
    downloaded=(work/"acquisizione.json").read_bytes()
    rows=json.loads(downloaded)
    supplemental=(work/"recupero-sciimg.json").read_bytes()
    addition=json.loads(supplemental)
    source_path=work/addition["file"]
    adapter["checked"](source_path,addition["sha256"])
    assert source_path.stat().st_size==addition["bytes"]
    selected=baseline["grids"]["64"]["candidateAdditionalNights"][:3]
    assert [row["rfid"] for row in rows]==[row["rfid"] for row in selected]
    primary=old/"ztf_20250720253229_000282_zr_c08_o_q1_mskimg.fits"
    science=old/"sample-query-retry.fits"
    adapter["checked"](primary,adapter["MASK"])
    adapter["checked"](science,adapter["SCIENCE"])
    prior,header,chosen,entries=adapter["load"](old,target)
    wcs=WCS(header,naxis=2)
    width,height=header["NAXIS1"],header["NAXIS2"]
    mask_bits=adapter["POLICIES"]["instrumentalFlagsAndUnknown"]
    reports={}
    for margin in (0,64):
        x,y=np.meshgrid(np.linspace(-.5-margin,width-.5+margin,257),
                        np.linspace(-.5-margin,height-.5+margin,257))
        sky=wcs.pixel_to_world(x.ravel(),y.ravel()).icrs
        xyz=sky.cartesian.xyz.value.T
        other=np.logical_or.reduce([np.all(xyz@normal.T>=-1.e-13,axis=1)
                                    for meta,normal in entries if meta["rfid"] in chosen-{adapter["MAIN"]}])
        inside,usable,flags=projected(sky,primary,mask_bits,science)
        measured=other|usable
        gaps=~measured
        assert int(gaps.sum())==baseline["grids"][str(margin)]["policies"]["instrumentalFlagsAndUnknown"]["holes"]
        reasons=Counter(str(int(flag)) if flag else "outside_or_nonfinite" for flag in flags[gaps])
        result=[]
        next_measured=measured.copy()
        for row in rows:
            if "sha256" not in row:
                result.append(dict(rfid=row["rfid"],acquired=False))
                continue
            path=work/row["file"]
            adapter["checked"](path,row["sha256"])
            assert path.stat().st_size==row["bytes"]
            stamp,field,_,_=row["rfid"].split("/")
            h=fits.getheader(path)
            stamp_day=f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}"
            exposure=Time(h["OBSMJD"],format="mjd",scale="utc").isot
            assert h["FILTER"]=="ZTF_r" and h["FIELDID"]==int(field) and exposure.startswith(stamp_day)
            assert row["rfid"]==addition["rfid"]
            science_header=fits.getheader(source_path)
            assert science_header["FILTER"]=="ZTF_r" and science_header["INFOBITS"]==0
            assert float(science_header["OBSMJD"])==float(h["OBSMJD"])
            height,width=h["NAXIS2"],h["NAXIS1"]
            xx=np.array([0,width-1,0,width-1,(width-1)/2])
            yy=np.array([0,0,height-1,height-1,(height-1)/2])
            reference_wcs=WCS(h,naxis=2).pixel_to_world(xx,yy)
            actual_wcs=WCS(science_header,naxis=2).pixel_to_world(xx,yy)
            assert np.max(reference_wcs.separation(actual_wcs).arcsec)<.001
            _,potential,_=projected(sky,path,mask_bits,source_path)
            result.append(dict(rfid=row["rfid"],acquired=True,
                               missingPointsRecoveredByFiniteScienceAndMask=int((potential&gaps).sum()),
                               additionalAfterPreceding=int((potential&~next_measured).sum())))
            next_measured|=potential
        reports[str(margin)]=dict(samples=sky.size,previousResidual=int(gaps.sum()),initialReasons=reasons,
                                  candidateResults=result,holesAfterOptimisticUnion=int((~next_measured).sum()),
                                  residualPrimaryFlags=Counter(str(int(flag)) if flag else "outside_or_nonfinite"
                                                               for flag in flags[~next_measured]))
    result=dict(schema="BKL046_M20_ZTF_DQ_GAP_REDUNDANCY_WITH_SCIENCE_V1",acquisitionSha256=sha256(downloaded).hexdigest(),
                baselineSha256=BASE,grids=reports,alternativeSciencePixelsChecked=True,
                supplementalScienceManifestSha256=sha256(supplemental).hexdigest(),
                otherSelectedTilesStillAssumedGeometryOnly=True,absoluteDiffuseBackgroundVerified=False,
                nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
