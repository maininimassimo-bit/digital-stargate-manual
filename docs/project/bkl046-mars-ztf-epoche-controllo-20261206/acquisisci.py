"""Freeze and verify same-detector ZTF repeat-epoch science and mask products."""
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen
from urllib.error import HTTPError
import time
import warnings

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
from astropy import units as u
import numpy as np


SOURCE="https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/"
REFERENCE={
    "Orion":(408,"20181031393588","e7dc2a372812693bbc36758ead510d7b07b1043143272d2dc8ec65566649a009"),
    "M20":(282,"20180605354387","259513dedeccdbE5e0251be8fa9987d144a304783abc17c7ebbfD69f7f534b70".lower()),
}


def products(row):
    date=row["filefracday"]
    field=int(row["field"])
    assert date.isdecimal() and len(date)==14
    stem=f"ztf_{date}_{field:06d}_zr_c08_o_q1"
    return [(f"{stem}_{suffix}.fits",SOURCE+f"{date[:4]}/{date[4:8]}/{date[8:]}/{stem}_{suffix}.fits")
            for suffix in ("sciimg","mskimg")]


def read_reference(directory,label,field,ref,digest):
    raw=(directory/(label+".csv")).read_bytes()
    assert sha256(raw).hexdigest()==digest
    catalogue=list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
    core,=[row for row in catalogue if row["filefracday"]==ref]
    day=ref[:8]
    eligible=[r for r in catalogue if r["filefracday"][:8]!=day and r["infobits"]=="0"
              and float(r["exptime"])==30 and r["imgtypecode"]=="o"
              and abs(float(r["seeing"])-float(core["seeing"]))<=.45
              and abs(float(r["airmass"])-float(core["airmass"]))<=.15]
    unique={}
    for row in sorted(eligible,key=lambda v:(abs(float(v["obsjd"])-float(core["obsjd"])),v["filefracday"])):
        assert (int(row["field"]),int(row["ccdid"]),int(row["qid"]),row["filtercode"])==(field,8,1,"zr")
        unique.setdefault(row["filefracday"][:8],row)
    previous=[v for date,v in unique.items() if date<day]
    later=[v for date,v in unique.items() if date>day]
    assert previous and len(later)>=2
    return core,[previous[0],*later[:2]],len(catalogue),len(unique)


def fetch(path,url,acquire):
    if acquire and not path.exists():
        for attempt in range(4):
            try:
                with urlopen(url,timeout=45) as f:
                    assert urlsplit(f.geturl()).hostname=="irsa.ipac.caltech.edu"
                    raw=f.read(65*1024**2+1)
                break
            except HTTPError as exc:
                if exc.code not in (429, 500, 502, 503, 504) or attempt==3:
                    raise RuntimeError(f"{path.name}: HTTP {exc.code}") from exc
                time.sleep(2**attempt)
        assert 0<len(raw)<=65*1024**2 and len(raw)%2880==0 and raw.startswith(b"SIMPLE  =")
        with path.open("xb") as f:
            f.write(raw)
    with path.open("rb") as f:
        digest=sha256(f.read()).hexdigest()
    return dict(name=path.name,bytes=path.stat().st_size,sha256=digest,url=url)


def baseline(root,label,ref):
    src=root/"BKL046-MARS-ZTF-coppia-continua-v1-input"/(label+"-sci.fits")
    with fits.open(src) as f:
        h=f[0].header
        assert ref["filefracday"] in h["FILENAME"]
        point=SkyCoord(h["CRVAL1"]*u.deg,h["CRVAL2"]*u.deg)
        return point,dict(file=src.name,fitsInfoBits=h.get("INFOBITS"),catalogueInfoBits=int(ref["infobits"]),
                          fitsSeeing=h.get("SEEING"),catalogueSeeing=float(ref["seeing"]),
                          magZeroPoint=h.get("MAGZP"),magZeroPointRms=h.get("MAGZPRMS"),
                          sourceFitsSha256=sha256(src.read_bytes()).hexdigest())


def project(directory,row,point,size):
    (science,_),(mask,_)=products(row)
    data=directory/science
    with fits.open(data) as f, fits.open(directory/mask) as m:
        h=f[0].header
        assert h["FIELDID"]==int(row["field"]) and h["CCD_ID"]==8 and h["QID"]==1 and h["FILTER"]=="ZTF_r"
        assert abs(h["OBSJD"]-float(row["obsjd"]))<1e-7
        a,b=f[0].data,m[0].data
        assert a.shape==b.shape and min(a.shape)>.9*size
        x,y=WCS(h).celestial.world_to_pixel(point)
        x,y=float(x),float(y)
        assert min(x,y,a.shape[1]-1-x,a.shape[0]-1-y)>.4*size
        return dict(image=science,mask=mask,referenceCenterXY=[x,y],shape=list(a.shape),
                    fractionDqZeroFinite=float(np.count_nonzero((b==0)&np.isfinite(a))/a.size),
                    fitsInfoBits=h.get("INFOBITS"),archiveInfoBits=int(row["infobits"]),
                    magZeroPoint=h.get("MAGZP"),magZeroPointRms=h.get("MAGZPRMS"))


def main(root,directory,output,mode):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    assert mode in ("acquire","replay")
    chosen={label:read_reference(directory,label,*row) for label,row in REFERENCE.items()}
    files=directory/"ritagli"
    if mode=="acquire":
        files.mkdir(exist_ok=True)
    baselines={label:baseline(root,label,core) for label,(core,*_) in chosen.items()}
    sizes={"Orion":2400,"M20":1000}
    jobs=[]
    for label,(_,rows,*_) in chosen.items():
        centre,_=baselines[label]
        req=urlencode(dict(center=f"{centre.ra.deg:.10f},{centre.dec.deg:.10f}",
                           size=f"{sizes[label]}arcsec",gzip="false"),safe=",")
        dest=files if label=="Orion" else directory/"ritagli-m20"
        if mode=="acquire":
            dest.mkdir(exist_ok=True)
        jobs.extend((dest/name,url+"?"+req,mode=="acquire") for row in rows for name,url in products(row))
    assert len(jobs)==12
    with ThreadPoolExecutor(max_workers=2 if mode=="acquire" else 1) as pool:
        report=list(pool.map(lambda item:fetch(*item),jobs))
    fields={}
    for label,(core,rows,n,ndates) in chosen.items():
        centre,meta=baselines[label]
        fields[label]=dict(reference=meta,nCatalogueRows=n,nEligibleNights=ndates,selected=rows,
                           products=[project(files if label=="Orion" else directory/"ritagli-m20",row,centre,sizes[label]) for row in rows])
    out=dict(schema="BKL046_MARS_ZTF_SAME_DETECTOR_CONTROL_20261206_V1",
             cataloguePins={k:r[2] for k,r in REFERENCE.items()},
             controlRule=dict(exptimeSeconds=30,seeingDeltaArcsec=.45,airmassDelta=.15,controlInfoBits=0,
                              priorNights=1,followingNights=2,cutoutSizeArcsec=sizes),
             fields=fields, publicFits=report, pixelSupportMeasured=True,
             photometricRepeatabilityMeasured=False,admissionRequested=False)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(out,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:4]),sys.argv[4])
