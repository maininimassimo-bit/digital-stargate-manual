"""Astrometrically compare flagged ACS peaks to Gaia using distinct clean anchors."""
from collections import Counter
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import warnings
import xml.etree.ElementTree as ET

root,runtime,parent,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import astropy
from astropy.io import fits,votable
from astropy.time import Time
from astropy.wcs import WCS,FITSFixedWarning
import numpy as np


def pinned(path,expected,raw=True):
    if raw:
        data=path.read_bytes()
        actual=hashlib.sha256(data).hexdigest()
    else:
        with path.open("rb") as f:
            actual=hashlib.file_digest(f,"sha256").hexdigest()
    if actual!=expected:
        raise ValueError(f"Changed input {path.name}")
    return data if raw else path


def gaia_sky(data,epoch,cfg):
    infos=[x.attrib.get("value") for x in ET.fromstring(data).iter()
           if x.tag.rsplit("}",1)[-1]=="INFO" and x.attrib.get("name")=="QUERY_STATUS"]
    if infos!=["OK"]:
        raise ValueError("Gaia catalogue incomplete")
    rows=votable.parse_single_table(io.BytesIO(data)).to_table()
    if len(rows)>cfg["gaiaSourceMax"] or len(set(rows["source_id"]))!=len(rows):
        raise ValueError("Gaia roster invalid")
    vals=[np.asarray(rows[k].filled(np.nan) if hasattr(rows[k],"filled") else rows[k],float)
          for k in ("ra","dec","pmra","pmdec","ref_epoch","phot_g_mean_mag","ruwe")]
    ra,dec,pmra,pmdec,ref,g,quality=vals
    keep=np.all(np.isfinite(vals),axis=0)
    ra=ra+(epoch-ref)*pmra/(3.6e6*np.cos(np.deg2rad(dec)))
    dec=dec+(epoch-ref)*pmdec/3.6e6
    return ra[keep],dec[keep],np.asarray(rows["source_id"])[keep],g[keep],quality[keep]


def design(points):
    return np.column_stack((np.ones(len(points)),points/4096.))


def centroid(sci,err,dq,guess,cfg):
    x,y=map(lambda v:int(round(v)),guess)
    cap=8
    if not (cap<=x<sci.shape[1]-cap and cap<=y<sci.shape[0]-cap):
        return None
    sl=np.s_[y-cap:y+cap+1,x-cap:x+cap+1]
    z,e,q=(np.asarray(p.section[sl]) for p in (sci,err,dq))
    yy,xx=np.mgrid[-cap:cap+1,-cap:cap+1]
    rel=xx*xx+yy*yy
    good=np.isin(q,[0,64])&np.isfinite(z)&np.isfinite(e)&(e>0)
    search=rel<=cfg["maximumAnchorSearchPx"]**2
    sky=(rel>=36)&good
    if not search.any() or sky.sum()<20:
        return None
    a,b=np.unravel_index(np.argmax(np.where(search&np.isfinite(z),z,-np.inf)),z.shape)
    inside=(np.abs(yy-yy[a,b])<=1)&(np.abs(xx-xx[a,b])<=1)
    if not np.all(good[inside]):
        return None
    signal=z[inside]-np.median(z[sky])
    if float(signal.sum())/float(np.linalg.norm(e[inside]))<cfg["minimumAnchorSNR"]:
        return None
    weights=np.maximum(signal,0)
    return np.array((x+np.average(xx[inside],weights=weights),y+np.average(yy[inside],weights=weights)))


def fit_anchors(pos,sci,err,dq,g,ruwe,cfg):
    gmin,gmax=cfg["anchorGmag"]
    fit=(g>=gmin)&(g<=gmax)&(ruwe<=cfg["maximumRuWe"])
    records=[]
    complete=pos[np.isfinite(pos).all(axis=1)]
    for i in np.flatnonzero(fit):
        p=pos[i]
        if not np.isfinite(p).all() or not (8<=p[0]<sci.shape[1]-8 and 8<=p[1]<sci.shape[0]-8):
            continue
        if np.count_nonzero(np.sum((complete-p)**2,axis=1)<cfg["minimumNeighborSeparationPx"]**2)!=1:
            continue
        measured=centroid(sci,err,dq,p,cfg)
        if measured is not None:
            records.append((p,measured))
    if not records:
        return None,dict(status="INSUFFICIENT_ANCHORS",train=0,holdout=0)
    ref,meas=np.asarray(records).transpose(1,0,2)
    tile=(np.floor(ref/cfg["tilePx"]).astype(int).sum(axis=1)%2)==0
    train=tile.copy()
    if train.sum()<cfg["minTraining"] or (~tile).sum()<cfg["minHoldout"]:
        return None,dict(status="INSUFFICIENT_ANCHORS",train=int(train.sum()),holdout=int((~tile).sum()))
    design_all=design(ref)
    diff=meas-ref
    for _ in range(4):
        coef,_,rank,_=np.linalg.lstsq(design_all[train],diff[train],rcond=None)
        if rank!=3:
            raise ValueError("Anchor geometry degenerate")
        lengths=np.linalg.norm(meas-ref-design_all@coef,axis=1)
        typical=np.median(lengths[train])
        retained=train&(lengths<=max(.5,4*typical))
        if retained.sum()<cfg["minTraining"] or np.array_equal(train,retained):
            break
        train=retained
    p90=float(np.quantile(lengths[~tile],.9))
    report=dict(status="PASS" if p90<=cfg["maximumHoldoutP90Px"] else "HOLDOUT_OUTSIDE_THRESHOLD",
                train=int(train.sum()),holdout=int((~tile).sum()),holdoutP90Px=p90,
                affineDeltaCoefficients=coef.tolist())
    return (coef if report["status"]=="PASS" else None),report


def matches(point,positions,ids,cfg):
    dd=np.sum((positions-point)**2,axis=1)
    best=np.argsort(dd)[:2]
    if len(best)<2:
        return None
    d=math.sqrt(float(dd[best[0]]))
    other=math.sqrt(float(dd[best[1]]))
    if d>cfg["finalAssociationRadiusPx"] or other<cfg["secondNeighborMinimumPx"]:
        return None
    return dict(id=str(ids[best[0]]),distancePx=d,secondDistancePx=other)


def field(record,meta,cfg):
    short=record["short"]
    source=pinned(parent/meta["name"],meta["fullSha256"],False)
    raw=pinned(root/(short+".xml"),cfg["gaiaPins"][short+".xml"])
    out=[]
    with fits.open(source,memmap=False) as h,warnings.catch_warnings():
        warnings.simplefilter("ignore",FITSFixedWarning)
        if h[0].header["ROOTNAME"]!=short:
            raise ValueError("Unexpected FITS root")
        epoch=float(Time(h[0].header["EXPSTART"],format="mjd",scale="utc").tcb.jyear)
        ra,dec,ids,g,ruwe=gaia_sky(raw,epoch,cfg)
        for sci in (x for x in h if x.name=="SCI"):
            chip=sci.header["CCDCHIP"]
            w=WCS(sci.header,h).celestial
            pos=np.array(w.all_world2pix(ra,dec,0,quiet=True)).T
            err,dq=h["ERR",sci.ver],h["DQ",sci.ver]
            coeff,quality=fit_anchors(pos,sci,err,dq,g,ruwe,cfg)
            rows=[r for r in record["results"] if r["chip"]==chip]
            compared=[]
            if coeff is not None:
                keep=np.isfinite(pos).all(axis=1)
                p=pos[keep]
                p=p+design(p)@coeff
                cids=ids[keep]
                offset=cfg["controlOffsetPx"]
                for entry in rows:
                    xy=np.array(entry["calibratedXY"])
                    best=matches(xy,p,cids,cfg)
                    controls=[]
                    for move in ((offset,0),(-offset,0),(0,offset),(0,-offset)):
                        xx,yy=xy+move
                        if 0<=xx<sci.shape[1] and 0<=yy<sci.shape[0]:
                            controls.append(matches(np.array([xx,yy]),p,cids,cfg) is not None)
                    compared.append(dict(xy=xy.tolist(),peakDQ=entry["flcPeakDQ"],source=best,offsetControls=controls))
            out.append(dict(chip=chip,registered=quality,positions=len(rows),comparisons=compared,
                            uniqueGaiaMatches=sum(x["source"] is not None for x in compared),
                            offsetControls=sum(len(x["offsetControls"]) for x in compared),
                            offsetMatches=sum(sum(x["offsetControls"]) for x in compared)))
    return dict(field=record["target"],short=short,gaiaWithProperMotion=len(ra),chips=out)


def main():
    raw=(root/"protocollo.json").read_bytes()
    cfg=json.loads(raw)
    if (astropy.__version__,np.__version__)!=("7.2.0","2.3.5"):
        raise ValueError("Runtime differs")
    lineage=json.loads(pinned(parent/"riscontro.json",cfg["lineageSha"]))["results"]
    meta=json.loads(pinned(parent/"manifest-full.json",cfg["manifestSha"]))
    calibrated={x["root"]:x for x in meta if x["kind"]=="flt"}
    result=[field(r,calibrated[r["short"]],cfg) for r in lineage]
    if sum(c["positions"] for r in result for c in r["chips"])!=cfg["expectedFlaggedPositions"]:
        raise ValueError("Flagged cohort differs")
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema=cfg["schema"],protocolSha256=hashlib.sha256(raw).hexdigest(),results=result,
                       eligibilityChanged=False,independentFluxReference=False,scientificClosures=0,nativeExecutions=0),
                  f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
