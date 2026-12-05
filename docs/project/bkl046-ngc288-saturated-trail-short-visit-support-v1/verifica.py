"""Screen real saturated NGC288 stars and both short exposures by Gaia identity."""
import ast
from collections import Counter,defaultdict
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import warnings
import xml.etree.ElementTree as ET

root,runtime,astro,trail,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import astropy
from astropy.io import fits,votable
from astropy.time import Time
from astropy.wcs import WCS,FITSFixedWarning
import numpy as np


def pinned(path,expected,load=True):
    if load:
        b=path.read_bytes()
        observed=hashlib.sha256(b).hexdigest()
    else:
        with path.open("rb") as f:
            observed=hashlib.file_digest(f,"sha256").hexdigest()
    if observed!=expected:
        raise ValueError(f"Changed {path.name}")
    return b if load else path


def operations(raw,names,scope):
    defs=[x for x in ast.parse(raw).body if isinstance(x,ast.FunctionDef) and x.name in names]
    if {f.name for f in defs}!=names:
        raise ValueError("Implementation contract changed")
    exec(compile(ast.Module(body=defs,type_ignores=[]),"pinned_operations.py","exec"),scope)
    return scope


def short_metrics(sci,err,dq,xy,cfg):
    cap=cfg["radiusShortAperture"]+math.ceil(cfg["maximumPeakOffsetPx"])+1
    x,y=(int(round(t)) for t in xy)
    if not (cap<=x<sci.shape[1]-cap and cap<=y<sci.shape[0]-cap):
        return dict(status="SHORT_EDGE")
    s=np.s_[y-cap:y+cap+1,x-cap:x+cap+1]
    v,e,q=(x.section[s] for x in (sci,err,dq))
    yy,xx=np.mgrid[-cap:cap+1,-cap:cap+1]
    nearest=np.hypot(xx+x-xy[0],yy+y-xy[1])<=cfg["maximumPeakOffsetPx"]
    if not (nearest&np.isfinite(v)).any():
        return dict(status="NO_SHORT_PEAK")
    iy,ix=np.unravel_index(np.argmax(np.where(nearest&np.isfinite(v),v,-np.inf)),v.shape)
    dx,dy=xx[iy,ix],yy[iy,ix]
    radius=np.hypot(xx-dx,yy-dy)
    good=np.isin(q,[0,64])&np.isfinite(v)&np.isfinite(e)&(e>0)
    aperture=radius<=cfg["radiusShortAperture"]
    core=radius<=cfg["radiusShortCore"]
    sky=(radius>=8)&(radius<=10)&good
    count=int((aperture&good).sum())
    total=int(aperture.sum())
    sat=(q&sum(cfg["saturationBits"]))!=0
    report=dict(peakXY=[int(x+dx),int(y+dy)],peakFlag=int(q[iy,ix]),coreGood=int((core&good).sum()),
                corePixels=int(core.sum()),coreSaturated=int((core&sat).sum()),apertureGood=count,aperturePixels=total)
    if not good[core].all() or count/total<cfg["shortMinimumCoverage"] or sky.sum()<10:
        return dict(report,status="SHORT_SUPPORT_REJECTED")
    sn=float((v[core]-np.median(v[sky])).sum()/np.linalg.norm(e[core]))
    return dict(report,status="READY_FOR_FLUX_COMPARISON" if sn>=cfg["minimumShortPeakSNR"] else "LOW_SNR",
                coreSNR=sn)


def analyze(meta,raw_catalog,astro,trail,cfg,common):
    source=pinned(root/meta["file"],meta["fullSha256"],False)
    if source.stat().st_size!=meta["size"]:
        raise ValueError("FLC size differs")
    is_long=meta["seconds"]>10
    setting=dict(common,anchorGmag=cfg["anchorLongGmag"]) if is_long else dict(common)
    setting["finalAssociationRadiusPx"]=cfg["maximumDeepMatchPx"]
    with fits.open(source,memmap=False) as h,warnings.catch_warnings():
        p=h[0].header
        if p["ROOTNAME"]!=meta["root"] or p["PROPOSID"]!=10775 or p["EXPTIME"]!=meta["seconds"] or p["CCDGAIN"]!=2:
            raise ValueError("Pinned NGC288 observation differs")
        warnings.simplefilter("ignore",FITSFixedWarning)
        epoch=float(Time(p["EXPSTART"],format="mjd",scale="utc").tcb.jyear)
        ra,dec,ids,g,ruwe=astro["gaia_sky"](raw_catalog,epoch,setting)
        components=[]
        shortest=defaultdict(list)
        chips=[]
        for sci in (x for x in h if x.name=="SCI"):
            chip=sci.header["CCDCHIP"]
            w=WCS(sci.header,h).celestial
            pos=np.array(w.all_world2pix(ra,dec,0,quiet=True)).T
            err,dq=h["ERR",sci.ver],h["DQ",sci.ver]
            coeff,fit=astro["fit_anchors"](pos,sci,err,dq,g,ruwe,setting)
            chips.append(dict(chip=chip,registration=fit))
            if coeff is None:
                continue
            keep=np.isfinite(pos).all(axis=1)
            valid=pos[keep].copy()
            valid+=astro["design"](valid)@coeff
            valid_ids=ids[keep]
            if is_long:
                quality=dq.data
                for yy,xx in trail["components"](quality):
                    span=int(yy.max()-yy.min()+1)
                    if span<cfg["minimumTrailSpan"]:
                        continue
                    flag=quality[yy,xx]
                    point=[float(np.median(xx)),float(np.median(yy))]
                    mixed=not np.isin(flag,[256,320]).all()
                    hit=astro["matches"](point,valid,valid_ids,setting)
                    status="MIXED_DQ" if mixed else ("GAIA_MATCHED" if hit else "GAIA_UNMATCHED")
                    components.append(dict(chip=chip,medianXY=point,verticalSpan=span,pixels=len(flag),status=status,gaia=hit))
            else:
                for oid,xy in zip(valid_ids,valid,strict=True):
                    x,y=xy
                    if 0<=x<sci.shape[1] and 0<=y<sci.shape[0]:
                        shortest[str(oid)].append((chip,xy.copy()))
        return dict(root=meta["root"],seconds=meta["seconds"],chips=chips,components=components),shortest


def main():
    raw=(root/"protocollo.json").read_bytes()
    cfg=json.loads(raw)
    if (astropy.__version__,np.__version__)!=("7.2.0","2.3.5"):
        raise ValueError("Runtime differs")
    meta=json.loads(pinned(root/"manifest-full.json",cfg["manifest"]))
    if [x["seconds"] for x in meta]!=[10,130,10,130]:
        raise ValueError("Incorrect pairing")
    catalogue=pinned(root/"gaia.xml",cfg["gaia"])
    astro_ops=operations(pinned(astro/"verifica.py",cfg["astrometryCode"]),
                         {"gaia_sky","centroid","fit_anchors","design","matches"},
                         dict(ET=ET,votable=votable,np=np,math=math,io=io))
    dq_ops=operations(pinned(trail/"verifica.py",cfg["componentCode"]),{"components"},dict(np=np))
    common=json.loads(pinned(astro/"protocollo.json",cfg["astrometrySpec"]))
    summaries=[]
    positions={}
    for m in meta:
        summary,shortest=analyze(m,catalogue,astro_ops,dq_ops,cfg,common)
        summaries.append(summary)
        positions[m["root"]]=shortest
        print(m["root"],[(c["chip"],c["registration"]["status"]) for c in summary["chips"]],
              len(summary["components"]),flush=True)
    deep=[r for r in summaries if r["seconds"]==130]
    short=[m for m in meta if m["seconds"]==10]
    gids=[Counter(c["gaia"]["id"] for c in r["components"] if c["gaia"] and c["status"]=="GAIA_MATCHED") for r in deep]
    trials={key:[] for key in sorted(set(gids[0])&set(gids[1])) if gids[0][key]==gids[1][key]==1}
    for exposure in short:
        with fits.open(root/exposure["file"],memmap=False) as h:
            frames={s.header["CCDCHIP"]:(s,h["ERR",s.ver],h["DQ",s.ver]) for s in h if s.name=="SCI"}
            for key,rows in trials.items():
                found=positions[exposure["root"]].get(key,[])
                if len(found)==1:
                    chip,xy=found[0]
                    result=short_metrics(*frames[chip],xy,cfg)
                    rows.append(dict(root=exposure["root"],chip=chip,**result))
                else:
                    rows.append(dict(root=exposure["root"],status="NO_UNIQUE_SHORT_PROJECTION"))
    controls=[dict(gaiaDR3=key,short=rows,bothShortPixelsClear=all(r["status"]=="READY_FOR_FLUX_COMPARISON" for r in rows))
              for key,rows in trials.items()]
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema=cfg["schema"],protocolSha256=hashlib.sha256(raw).hexdigest(),
                       exposures=summaries,repeatedCleanDeepCandidates=len(controls),controls=controls,
                       bothShortPixelsClear=sum(v["bothShortPixelsClear"] for v in controls),measuredFlux=False,
                       scientificClosures=0,nativeExecutions=0),f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
