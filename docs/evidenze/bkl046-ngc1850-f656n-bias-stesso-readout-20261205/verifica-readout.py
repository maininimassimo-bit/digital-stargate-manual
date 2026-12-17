"""Estimate the early NGC 1850 local background with same-program subarray biases."""
import hashlib
import json
from pathlib import Path
import sys
import warnings

HERE=Path(__file__).parent
ROOT=HERE.parent
ENGINE=ROOT/"BKL046-NGC1850-F656N-flussi-ripetuti-v699"/"misura-flussi.py"
RAW=ROOT/"BKL046-F656N-NGC1850-RAW-overscan-20261205"/"ibch01ttq_raw.fits"
PINS={
    "ingressi.json":"d10ae9bf10f9ff992d0b1f93c0a5af4d3705e15f5fdf523bd987bcbc8a8c2ca8",
    "target":"c0c3ca92f058a0f1a2bd3dd8df6a0a92eb95a66066e5b26a78548ee0d9472e76",
    "method":"bd7d62f868ae30fe90f17fa3df8c9595c8a013958a25c49dd3370d6a8abaad50",
    "pam":"a5738b6cad94ac6fa69aa38c8f610808454464762be9a84d9bac795a3f974b14",
}


def pinned(path,wanted):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=wanted:
            raise ValueError(f"Pin differs: {path.name}")
    return path


def main():
    sys.path.insert(0,sys.argv[1])
    import numpy as np
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning,WCS
    warnings.filterwarnings("ignore",category=FITSFixedWarning)

    def geometry(image):
        sic,=(h for h in image if h.name=="SCI" and h.header["CCDCHIP"]==2)
        return sic,(-int(sic.header["LTV1"]),-int(sic.header["LTV2"]))

    def measure(values):
        return dict(minimum=float(np.min(values)),median=float(np.median(values)),maximum=float(np.max(values)))

    scope=dict(__name__="ngc1850_reference",np=np,fits=fits,Time=Time,WCS=WCS)
    exec(compile(pinned(ENGINE,PINS["method"]).read_bytes(),str(ENGINE),"exec"),scope)
    catalogue=ROOT/"BKL046-SPCC-WFC3-conteggi-v667/ngc1850-gaia-asu.tsv"
    ids,stars=scope["catalogue"](catalogue)
    pam=fits.getdata(pinned(ROOT/"BKL046-SPCC-NGC1850-fotometria-v669/UVIS2wfc3_map.fits",PINS["pam"]))
    earlier=scope["load"](ROOT,"2010",ids,stars,pam)[1]
    later=scope["load"](ROOT,"2015-c",ids,stars,pam)[1]
    shared=sorted(sid for sid in earlier.keys()&later.keys() if 3 in earlier[sid] and 3 in later[sid])
    if len(shared)!=23:
        raise ValueError("Archived paired support differs")
    leaf,pin=scope["FITS"]["2010"]

    with fits.open(pinned(RAW,PINS["target"]),memmap=False) as target, \
         fits.open(pinned(ROOT/leaf,pin),memmap=True) as calibrated:
        p0=target[0].header
        science,origin=geometry(target)
        f,flt_origin=geometry(calibrated)
        if origin!=flt_origin or science.shape!=f.shape or p0["FLASHDUR"]!=0:
            raise ValueError("RAW and FLT correspondence differs")
        raw=np.array(science.data,dtype=np.float32)
        quality=np.array(calibrated["DQ",f.ver].data)
        gain=calibrated[0].header["ATODGNC"]
        comparisons=("CCDAMP","CCDGAIN","SUBARRAY","DETECTOR","OSCNTAB","CCDTAB")
        target_settings={key:p0[key] for key in comparisons}
        target_date=p0["EXPSTART"]

    frames=[]
    ingress=json.loads(pinned(HERE/"ingressi.json",PINS["ingressi.json"]).read_bytes())
    for item in ingress:
        with fits.open(pinned(HERE/item["filename"],item["sha256"]),memmap=False) as bias:
            p=bias[0].header
            science,b_origin=geometry(bias)
            if any(p[k]!=target_settings[k] for k in comparisons) or p["EXPTIME"]!=0 or science.shape!=raw.shape:
                raise ValueError(f"Bias configuration differs: {item['root']}")
            frames.append((p["EXPSTART"],item["root"],b_origin,np.array(science.data,dtype=np.float32)))
    frames.sort(key=lambda t:(t[0],t[1]))
    origins={t[2] for t in frames}
    if len(frames)!=34 or len(origins)!=1:
        raise ValueError("Bias scope differs")
    bx,by=origins.pop()
    dx,dy=origin[0]-bx,origin[1]-by
    if (dx,dy)!=(22,3):
        raise ValueError("Bias-to-target offset differs")
    height,width=raw.shape
    common_dy,common_dx=height-dy,width-dx
    first=np.median(np.stack([v[3][dy:,dx:] for v in frames[::2]]),axis=0)
    second=np.median(np.stack([v[3][dy:,dx:] for v in frames[1::2]]),axis=0)
    image=raw[:common_dy,:common_dx]
    rows=[]
    for sid in shared:
        x,y=earlier[sid][3]["xy"]
        yy,xx=np.mgrid[int(round(y))-11:int(round(y))+12,int(round(x))-11:int(round(x))+12]
        dist=np.hypot(xx-x,yy-y)
        ring=(dist>=7)&(dist<=10)
        keep=ring&(xx>=0)&(yy>=0)&(xx<common_dx)&(yy<common_dy)
        sel_y,sel_x=yy[keep],xx[keep]
        q=quality[sel_y,sel_x]==0
        if q.sum()<.8*ring.sum():
            continue
        a,b=sel_y[q],sel_x[q]
        k1=float(np.median((image[a,b]-first[a,b])*gain))
        k2=float(np.median((image[a,b]-second[a,b])*gain))
        rows.append(dict(firstFoldElectronsPerPixel=k1,secondFoldElectronsPerPixel=k2,
                         absoluteFoldDifference=abs(k1-k2)))
    if not rows:
        raise ValueError("No matching background annuli")
    report=dict(schema="BKL046_NGC1850_SAME_READOUT_SCIENCE_SKY_DIAGNOSTIC_V1",pins=PINS,
                biasExposureCount=len(frames),foldCounts=[17,17],targetToBiasTranslationXY=[dx,dy],
                overlapWidthHeight=[common_dx,common_dy],biasDatesBeforeScienceDays=[target_date-frames[-1][0],target_date-frames[0][0]],
                calibratedSkyBackgroundAvailable=False,scope="pre-flat RAW minus archival bias template including dark signal",
                priorPairedSources=len(shared),matchedAnnuli=len(rows),gainElectronsPerDn=gain,
                firstFold=measure([r["firstFoldElectronsPerPixel"] for r in rows]),
                secondFold=measure([r["secondFoldElectronsPerPixel"] for r in rows]),
                foldDifference=measure([r["absoluteFoldDifference"] for r in rows]),
                rows=rows,cteCorrectionApplied=False,scientificClosures=0)
    with Path(sys.argv[2]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"}),flush=True)


if __name__=="__main__":
    main()