"""Compare DQ ancestry and uncalibrated peak geometry for the same exposures."""
import ast
from collections import Counter
from contextlib import contextmanager
import hashlib
import io
import json
from pathlib import Path
import sys
import warnings

root,runtime,parent,attribution,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import astropy
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
import numpy as np


def checked(path, expected, decode=False):
    if decode:
        b=path.read_bytes()
        observed=hashlib.sha256(b).hexdigest()
    else:
        with path.open("rb") as file:
            observed=hashlib.file_digest(file,"sha256").hexdigest()
    if observed!=expected:
        raise ValueError(f"Changed source {path.name}")
    return b if decode else path


def instruments(h,rootname):
    p=h[0].header
    if p["ROOTNAME"]!=rootname or p["PROPOSID"]!=10775 or p["INSTRUME"]!="ACS" or p["DETECTOR"]!="WFC":
        raise ValueError("Product identity differs")
    return {s.header["CCDCHIP"]:s for s in h if s.name=="SCI"}


def offsets(science):
    h=science.header
    if h["LTM1_1"]!=1 or h["LTM2_2"]!=1 or any(h.get(k,0)!=0 for k in ("LTM1_2","LTM2_1")):
        raise ValueError("Unsupported detector mapping")
    values=[h[k] for k in ("LTV1","LTV2")]
    if any(x!=int(x) for x in values):
        raise ValueError("Fractional detector offset")
    return tuple(map(int,values))


def local(h,x,y,r):
    ny,nx=h.shape
    if not (r<=x<nx-r and r<=y<ny-r):
        raise ValueError("Stamp extends outside image")
    a=np.asarray(h.section[y-r:y+r+1,x-r:x+r+1])
    if not np.isfinite(a).all():
        raise ValueError("Nonfinite stamp")
    return a


def analyze(record,rows,files,ops,expected,prior,cfg):
    name=record["shortRoot"]
    cap=cfg["stampRadiusPx"]
    mask=np.hypot(*np.mgrid[-cap:cap+1,-cap:cap+1])<=cap
    flt,raw=(files[(name,key)] for key in ("flt","raw"))
    open_frame,klass=ops
    with (open_frame(rows[name],klass,expected,prior) as (flc,_),
          fits.open(flt["path"],memmap=False) as flth,fits.open(raw["path"],memmap=False) as rawh):
        fs=instruments(flth,name)
        rs=instruments(rawh,name)
        by_chip={}
        for chip,(science,dq,_) in flc.items():
            f,r=fs[chip],rs[chip]
            if offsets(science)!=offsets(f) or science.shape!=f.shape:
                raise ValueError("FLT and FLC do not share the detector grid")
            origin=offsets(r)
            cal=offsets(f)
            delta=[i-j for i,j in zip(origin,cal,strict=True)]
            if any(k in f.header and f.header[k]!=v for k,v in zip(("RAW_LTV1","RAW_LTV2"),origin,strict=True)):
                raise ValueError("Raw detector mapping differs")
            by_chip[chip]=(dq,flth["DQ",f.ver],r,delta)
        results=[]
        for item in record["details"]:
            chip=item["chip"]
            x,y=item["shortXY"]
            a,b,r,(dx,dy)=by_chip[chip]
            da=local(a,x,y,cap)
            db=local(b,x,y,cap)
            uncalibrated=local(r,x+dx,y+dy,cap)
            peak_a,peak_b=int(da[cap,cap]),int(db[cap,cap])
            if peak_a!=item["peakFlag"]:
                raise ValueError("FLC prior peak flag differs")
            top=float(uncalibrated[mask].max())
            center=float(uncalibrated[cap,cap])
            maxima=np.argwhere((uncalibrated==top)&mask)
            distance=float(np.linalg.norm(maxima-[cap,cap],axis=1).min())
            results.append(dict(chip=chip,calibratedXY=[x,y],rawXY=[x+dx,y+dy],projectedRows=item["projectedRows"],
                                flcPeakDQ=peak_a,fltPeakDQ=peak_b,pixelFlagsIdenticalInCore=bool(np.array_equal(da[mask],db[mask])),
                                rawCenterDN=center,rawMaximumDN=top,rawNearestMaximumOffsetPx=distance))
    bit=cfg["cosmicBit"]
    return dict(target=record["field"],short=name,comparePositions=len(results),
                exactFlagAgreementInWholeCore=sum(r["pixelFlagsIdenticalInCore"] for r in results),
                flcPeaksWith4096=sum(bool(r["flcPeakDQ"]&bit) for r in results),
                fltPeaksWith4096=sum(bool(r["fltPeakDQ"]&bit) for r in results),
                flc4096AndRawCenterIsMaximum=sum(bool(r["flcPeakDQ"]&bit) and r["rawNearestMaximumOffsetPx"]==0 for r in results),
                flc4096AndRawMaximumWithin1Px=sum(bool(r["flcPeakDQ"]&bit) and r["rawNearestMaximumOffsetPx"]<=1 for r in results),
                rawOffsetsByChip={int(k):v[3] for k,v in by_chip.items()},results=results)


def main():
    raw=(root/"protocollo.json").read_bytes()
    cfg=json.loads(raw)
    if (astropy.__version__,np.__version__)!=("7.2.0","2.3.5"):
        raise ValueError("Pinned runtime differs")
    meta=json.loads(checked(root/"manifest-full.json",cfg["archiveProductsSha256"],True))
    files={}
    for m in meta:
        if m["kind"] not in ("flt","raw") or Path(m["local"]).name!=m["name"]:
            raise ValueError("Unexpected product")
        p=checked(root/m["local"],m.get("fullSha256",m["sha256"]))
        if p.stat().st_size!=m["bytes"]:
            raise ValueError("Product size differs")
        files[(m["root"],m["kind"])]=dict(m,path=p)
    data={key:checked(parent/key,sha,True) for key,sha in cfg["parentPins"].items()}
    original=json.loads(data["protocollo.json"])
    expected=json.loads(data["range-sha256.json"])
    rows={item["root"]:item for item in json.loads(data["manifest.json"])}
    nd=next(n for n in ast.parse(data["verifica.py"]).body if isinstance(n,ast.FunctionDef) and n.name=="open_frame")
    scope=dict(root=parent,mode="replay",contextmanager=contextmanager,fits=fits,warnings=warnings,
               hashlib=hashlib,WCS=WCS,FITSFixedWarning=FITSFixedWarning)
    exec(compile(ast.Module(body=[nd],type_ignores=[]),"pinned_frame.py","exec"),scope)
    nd=next(n for n in ast.parse(data["pinned-reader.py"]).body if isinstance(n,ast.ClassDef) and n.name=="FitsRanges")
    reader=dict(io=io,hashlib=hashlib)
    exec(compile(ast.Module(body=[nd],type_ignores=[]),"pinned_reader.py","exec"),reader)
    flag=json.loads(checked(attribution,cfg["flagReportSha256"],True))
    ops=scope["open_frame"],reader["FitsRanges"]
    results=[analyze(row,rows,files,ops,expected,original,cfg) for row in flag["results"]]
    if sum(r["comparePositions"] for r in results)!=cfg["expectedPositions"]:
        raise ValueError("Sample size differs")
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema=cfg["schema"],protocolSha256=hashlib.sha256(raw).hexdigest(),
                       results=results,sameExposureProducts=True,independentReferenceQualified=False,
                       scienceEligibilityChanged=False,nativeExecutions=0,scientificClosures=0),
                  f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
