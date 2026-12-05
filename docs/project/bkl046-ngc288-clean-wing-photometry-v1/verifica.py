"""Evaluate only the unflagged wings in two independently acquired NGC288 FLCs."""
from contextlib import ExitStack
import hashlib
import json
import math
from pathlib import Path
import sys

root,runtime,source,pam_dir,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import astropy
from astropy.io import fits
import numpy as np


def pinned(path,expected,content=False):
    with path.open("rb") as f:
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    if digest!=expected:
        raise ValueError(f"Source differs {path.name}")
    return path.read_bytes() if content else path


def stamp(h,item,pam,cap,flags):
    chip=item["chip"]
    sci,=(s for s in h if s.name=="SCI" and s.header["CCDCHIP"]==chip)
    dq,err=h["DQ",sci.ver],h["ERR",sci.ver]
    x,y=item["peakXY"]
    if not (cap<=x<sci.shape[1]-cap and cap<=y<sci.shape[0]-cap):
        return None
    if sci.header["BUNIT"]!="ELECTRONS":
        raise ValueError("Unexpected SCI unit")
    oy,ox=(-sci.header[k] for k in ("LTV2","LTV1"))
    if int(oy)!=oy or int(ox)!=ox:
        raise ValueError("Nonintegral detector offsets")
    ox,oy=int(ox),int(oy)
    s=np.s_[y-cap:y+cap+1,x-cap:x+cap+1]
    area=pam[chip][y+oy-cap:y+oy+cap+1,x+ox-cap:x+ox+cap+1]
    v,e,q=sci.section[s],err.section[s],dq.section[s]
    if area.shape!=v.shape or not np.isfinite(area).all() or np.any(area<=0) or q[cap,cap]!=item["peakFlag"]:
        raise ValueError("PAM or source geometry mismatch")
    good=np.isin(q,flags)&np.isfinite(v)&np.isfinite(e)&(e>0)
    return v.astype(float)*area/10,e.astype(float)*area/10,good


def measure(a,b,rr,cfg):
    common=a[2]&b[2]
    result=[]
    for sky_lo,sky_hi in cfg["skyAnnuli"]:
        sky=common&(rr>=sky_lo)&(rr<=sky_hi)
        for ann_lo,ann_hi in cfg["annuli"]:
            ann=(rr>ann_lo)&(rr<=ann_hi)
            use=ann&common
            fraction=int(use.sum())/int(ann.sum())
            result_row=dict(sky=[sky_lo,sky_hi],ring=[ann_lo,ann_hi],usedPixels=int(use.sum()),
                            nominalPixels=int(ann.sum()),unflaggedFraction=fraction,skyPixels=int(sky.sum()))
            if fraction<cfg["minimumCommonSupport"] or sky.sum()<cfg["minimumSkyPixels"]:
                result.append(dict(result_row,status="INSUFFICIENT_SUPPORT"))
                continue
            rate=[float((x[0][use]-np.median(x[0][sky])).sum()) for x in (a,b)]
            if min(rate)<=0:
                result.append(dict(result_row,status="NONPOSITIVE_WINGS",netRates=rate))
                continue
            diff=200*(rate[1]-rate[0])/sum(rate)
            result.append(dict(result_row,status="MEASURED",netRates=rate,symmetricDifferencePct=diff,
                               repeatableAtFivePct=abs(diff)<=cfg["maximumRepeatDifferencePct"]))
    return result


def main():
    raw=(root/"protocollo.json").read_bytes()
    cfg=json.loads(raw)
    if (astropy.__version__,np.__version__)!=("7.2.0","2.3.5"):
        raise ValueError("Runtime changed")
    dossier=json.loads(pinned(source/"riscontro.json",cfg["parentSha"],True))
    meta=json.loads(pinned(source/"manifest-full.json",cfg["manifestSha"],True))
    selected={f["root"]:f for f in meta if f["seconds"]==10}
    subjects=dossier["controls"]
    if len(subjects)!=cfg["expectedSources"] or dossier["bothShortPixelsClear"]!=0 or len(selected)!=2:
        raise ValueError("Source roster changed")
    pam={int(chip):fits.getdata(pinned(pam_dir/f"wfc{chip}_newpam.fits",digest))
         for chip,digest in cfg["pam"].items()}
    cap=max(r[-1] for r in cfg["skyAnnuli"])
    grid=np.mgrid[-cap:cap+1,-cap:cap+1]
    rr=np.hypot(*grid)
    results=[]
    with ExitStack() as stack:
        readers={}
        for k,f in selected.items():
            h=stack.enter_context(fits.open(pinned(source/f["file"],f["fullSha256"]),memmap=False))
            p=h[0].header
            if p["ROOTNAME"]!=k or p["EXPTIME"]!=10 or p["PROPOSID"]!=10775 or p["CCDGAIN"]!=2 or "F606W" not in (p["FILTER1"],p["FILTER2"]):
                raise ValueError("Exposure identity differs")
            readers[k]=h
        for subject in subjects:
            short=subject["short"]
            if len(short)!=2 or {row["root"] for row in short}!=set(selected):
                raise ValueError("Wrong short pair")
            stamps=[stamp(readers[row["root"]],row,pam,cap,cfg["allowedDQ"]) for row in short]
            result=dict(gaiaDR3=subject["gaiaDR3"],shortRoots=[row["root"] for row in short])
            if any(x is None for x in stamps):
                result.update(status="EDGE",comparisons=[])
            else:
                result.update(status="COMPARED",comparisons=measure(*stamps,rr,cfg))
            results.append(result)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema=cfg["schema"],protocolSha256=hashlib.sha256(raw).hexdigest(),results=results,
                       flaggedCoreUsed=False,fluxRecoveryQualified=False,nativeExecutions=0,scientificClosures=0),
                  f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
