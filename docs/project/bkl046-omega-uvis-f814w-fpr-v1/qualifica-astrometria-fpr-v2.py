"""Measure Omega Centauri FPR held-out astrometry without substituting a RUWE value."""
from collections import defaultdict
import csv
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
source=Path(r"O:\BKL046-UVIS-F814W-replica-archivio-v1")
pipeline=run_path(str(source/"verifica-carica-omega-uvis.py"))
prior=pipeline["prior"]
astro=prior["astro"]
np,fits,WCS,Time=(prior[k] for k in ("np","fits","WCS","Time"))
columns=("ra","dec","pmra","pmdec","ref_epoch","phot_g_mean_mag","ra_error","dec_error",
         "pmra_error","pmdec_error","astrometric_params_solved","visibility_periods_used")

def digest(path):
    with path.open("rb") as f:return file_digest(f,"sha256").hexdigest()

def catalogue(path):
    with path.open(newline="",encoding="utf-8") as f:
        rows=list(csv.DictReader(f))
    ids=[r["source_id"] for r in rows]
    assert len(set(ids))==len(ids)
    values=np.array([[float(row[k]) if row[k] else np.nan for k in columns] for row in rows])
    return values

def grid(points,cell):
    occupied=defaultdict(list)
    for x,y in points:
        if np.isfinite(x) and np.isfinite(y):
            occupied[(int(x//cell),int(y//cell))].append((x,y))
    return occupied

def isolated(occupied,x,y,cell):
    i,j=int(x//cell),int(y//cell)
    return sum((x-a)**2+(y-b)**2<cell**2 for dx in (-1,0,1) for dy in (-1,0,1)
        for a,b in occupied.get((i+dx,j+dy),()))==1

def fit(points, sci,err,dq,eligible, cfg):
    rec=[]
    radius=cfg["minimumNeighborSeparationPx"]
    cells=grid(points,radius)
    inside=0
    alone=0
    for i in np.flatnonzero(eligible):
        x,y=points[i]
        if not (8<=x<sci.shape[1]-8 and 8<=y<sci.shape[0]-8):
            continue
        inside+=1
        if not isolated(cells,x,y,radius):
            continue
        alone+=1
        measured=astro["centroid"](sci,err,dq,(x,y),cfg)
        if measured is not None:
            rec.append(((x,y),measured))
    stats=dict(candidateInside=inside,isolatedInside=alone,centroidCount=len(rec))
    if not rec:
        return dict(stats,status="INSUFFICIENT_ANCHORS",train=0,holdout=0)
    ref,meas=np.asarray(rec).transpose(1,0,2)
    tile=np.floor(ref/cfg["tilePx"]).astype(int).sum(axis=1)%2==0
    train=tile.copy()
    if train.sum()<cfg["minTraining"] or (~tile).sum()<cfg["minHoldout"]:
        return dict(stats,status="INSUFFICIENT_ANCHORS",train=int(train.sum()),holdout=int((~tile).sum()))
    design=astro["design"](ref)
    delta=meas-ref
    for _ in range(4):
        coeff,_,rank,_=np.linalg.lstsq(design[train],delta[train],rcond=None)
        assert rank==3
        lengths=np.linalg.norm(delta-design@coeff,axis=1)
        typical=np.median(lengths[train])
        keep=train&(lengths<=max(.5,4*typical))
        if keep.sum()<cfg["minTraining"] or np.array_equal(keep,train):
            break
        train=keep
    coeff,_,rank,_=np.linalg.lstsq(design[train],delta[train],rcond=None)
    assert rank==3
    lengths=np.linalg.norm(delta-design@coeff,axis=1)
    residual=lengths[~tile]
    p90=float(np.quantile(residual,.9))
    return dict(stats,status="PASS" if p90<=cfg["maximumHoldoutP90Px"] else "HOLDOUT_OUTSIDE_THRESHOLD",
        train=int(train.sum()),holdout=int((~tile).sum()),holdoutP90Px=p90,
        holdoutMedianPx=float(np.median(residual)),coef=coeff.tolist(),
        archiveHoldoutP90Px=float(np.quantile(np.linalg.norm(delta[~tile],axis=1),.9)))

def main():
    assert sys.argv[1:] in ([],["--verify"])
    verify=bool(sys.argv[1:])
    protocol=base/"protocollo-v2.json"
    quality=json.loads(protocol.read_bytes())["quality"]
    subset=base/"omega-gaia-fpr-subset.csv"
    available=json.loads((base/"riscontro-disponibilita-fpr.json").read_bytes())
    assert digest(subset)==available["subsetSha256"]
    prior_report=source/"riscontro-carica-omega-uvis-f814w.json"
    origin=json.loads(prior_report.read_bytes())
    geometry_path=source/"riscontro-impronte-omega12339.json"
    assert digest(geometry_path)==origin["inputFootprintsSha256"]
    geometry=json.loads(geometry_path.read_bytes())
    files={r["root"]:r for r in geometry["frames"]}
    values=catalogue(subset)
    ra,dec,pmra,pmdec,ref,g,sra,sdec,spmra,spmdec,params,periods=values.T
    frames={}
    for name in origin["exposureSeconds"]:
        meta=files[name]
        proof=pipeline["load"](source/"flc"/meta["leaf"],meta["sha256"])
        cfg=origin["effectiveProtocol"]
        if name in pipeline["longs"]:
            cfg=dict(cfg,anchorGmag=origin["longAnchorGmag"])
        with fits.open(proof,memmap=False) as h:
            epoch=float(Time(h[0].header["EXPSTART"],format="mjd",scale="utc").tcb.jyear)
            dt=epoch-ref
            sel=(g>=cfg["anchorGmag"][0])&(g<=cfg["anchorGmag"][1])
            motion=np.isfinite(pmra)&np.isfinite(pmdec)&np.isfinite(dt)
            finite_errors=(sra>0)&(sdec>0)&(spmra>0)&(spmdec>0)
            upper=np.hypot(sra+abs(dt)*spmra,sdec+abs(dt)*spmdec)
            use=sel&motion&finite_errors&(upper<=quality["maxPropagatedConservativePositionUncertaintyMas"])
            use&=np.isin(params,quality["acceptedAstrometricParameterCodes"])&(periods>=quality["minimumVisibilityPeriods"])
            ra_t=ra+dt*pmra/(3.6e6*np.cos(np.deg2rad(dec)))
            dec_t=dec+dt*pmdec/3.6e6
            # Keep measured positions as neighbors even if their motion is unavailable.
            ra_t=np.where(motion,ra_t,ra)
            dec_t=np.where(motion,dec_t,dec)
            chips={}
            for ext in (1,2):
                sci,err,dq=(h[k,ext] for k in ("SCI","ERR","DQ"))
                w=WCS(sci.header,fobj=h)
                points=np.column_stack(w.all_world2pix(ra_t,dec_t,0,quiet=True))
                chip=str(sci.header["CCDCHIP"])
                chips[chip]=fit(points,sci,err,dq,use,cfg)
            frames[name]=dict(qualifiedInField=int(use.sum()),magnitudeAndMotionInField=int((sel&motion).sum()),
                epochTCB=epoch,anchorGmag=cfg["anchorGmag"],chips=chips)
    passes=sum(r["status"]=="PASS" for frame in frames.values() for r in frame["chips"].values())
    result=dict(protocolSha256=digest(protocol),priorReportSha256=digest(prior_report),
                catalogueSha256=digest(subset),chipExposurePasses=passes,total=8,frames=frames,
                photometryMeasured=False,nativePixInsight=False,scientificClosures=0)
    raw=(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"riscontro-astrometria-fpr-v2.json"
    if verify:
        assert out.read_bytes()==raw
    else:
        with out.open("xb") as f:f.write(raw)
    print(json.dumps(result))

if __name__=="__main__":
    main()

