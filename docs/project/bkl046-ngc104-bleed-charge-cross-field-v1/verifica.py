from collections import deque
from contextlib import ExitStack
from hashlib import file_digest,sha256
from pathlib import Path
import ast
import csv
import json
import sys
import warnings

sys.path.insert(0,r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS,FITSFixedWarning
import numpy as np

base=Path(__file__).resolve().parent


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def load_detector(h,meta):
    p=h[0].header
    need(p["PROPOSID"]==17656 and p["TARGNAME"]=="NGC104" and p["CCDGAIN"]==2 and
         p["ROOTNAME"].lower()==meta["file"][:9] and p["EXPTIME"]==meta["exptime"] and
         "F606W" in (p["FILTER1"],p["FILTER2"]),meta["file"])
    sci,=(s for s in h if s.name=="SCI" and s.header["CCDCHIP"]==1)
    need(sci.header["BUNIT"]=="ELECTRONS" and sci.shape==(2048,4096) and
         sci.header["LTV1"]==sci.header["LTV2"]==0,meta["file"])
    return sci,h["DQ",sci.ver],h["ERR",sci.ver]


def catalogue():
    columns=("source_id","ra","dec","ref_epoch","pmra","pmdec","phot_g_mean_mag")
    rows=[]
    with (base/"gaia-dr3.csv").open(encoding="utf-8-sig",newline="") as stream:
        for b in csv.DictReader(stream):
            if not all(b.get(k) for k in columns):
                continue
            vals=[float(b[k]) for k in columns[1:]]
            if np.isfinite(vals).all():
                rows.append((b["source_id"],*vals))
    return np.array([b[0] for b in rows]),np.array([b[1:] for b in rows])


def association(h,sci,center,cat,maximum,delta_mag):
    labels,table=cat
    ra,dec,epoch,mra,mdec,g=table.T
    dt=Time(h[0].header["EXPSTART"],format="mjd",scale="utc").tcb.jyear-epoch
    ra=ra+dt*mra/(3.6e6*np.cos(np.deg2rad(dec)))
    dec=dec+dt*mdec/3.6e6
    w=WCS(sci.header,h).celestial
    xy=np.array(w.all_world2pix(ra,dec,0,quiet=True)).T
    diff=np.linalg.norm(xy-center,axis=1)
    hits=np.flatnonzero(diff<=maximum)
    if len(hits)!=1:
        return dict(matches=len(hits),gaiaDR3=None)
    i=int(hits[0])
    nearby=(g<=g[i]+delta_mag)&(labels!=labels[i])
    distances=diff[nearby&np.isfinite(diff)]
    return dict(matches=1,gaiaDR3=str(labels[i]),distancePx=float(diff[i]),
                nearestBrightNeighbourPx=float(distances.min()) if len(distances) else None)


def short_stamps(frames, centers, pam, cfg):
    cap=cfg["stampRadius"]
    rate,valid=[],[]
    for (sci,dq,err), (x,y) in zip(frames,centers,strict=True):
        sl=np.s_[y-cap:y+cap+1,x-cap:x+cap+1]
        arr=sci.section[sl].astype(float)
        q=dq.section[sl]
        a=pam[sl]
        need(arr.shape==a.shape==(2*cap+1,2*cap+1),(x,y))
        need(np.isfinite(a).all() and (a>0).all(),"PAM values")
        rate.append(arr*a/40)
        valid.append(np.isin(q,cfg["allowedDQ"])&np.isfinite(arr)&np.isfinite(err.section[sl])&(err.section[sl]>0))
    return rate,np.logical_and.reduce(valid)


def short_reference(stamps, good, cfg):
    cap=cfg["stampRadius"]
    r=np.hypot(*np.mgrid[-cap:cap+1,-cap:cap+1])
    aperture=r<=cfg["radius"]
    mask=good&aperture
    fraction=int(mask.sum())/int(aperture.sum())
    detail=dict(support=fraction,coreComplete=bool(good[r<=cfg["coreRadius"]].all()),sky=[])
    if fraction<cfg["minimumSupport"] or not detail["coreComplete"]:
        return None,dict(detail,status="INSUFFICIENT_REFERENCE_SUPPORT")
    truth={}
    for lo,hi in cfg["skyAnnuli"]:
        ring=good&(lo<=r)&(r<=hi)
        if ring.sum()<cfg["minimumSky"]:
            return None,dict(detail,status="INSUFFICIENT_REFERENCE_SKY")
        net=[float((a[mask]-np.median(a[ring])).sum()) for a in stamps]
        if min(net)<=0:
            return None,dict(detail,status="NONPOSITIVE_REFERENCE")
        difference=200*(net[1]-net[0])/sum(net)
        detail["sky"].append(dict(annulus=[lo,hi],rate=net,repeatDifferencePct=difference))
        truth[(lo,hi)]=net
    if any(abs(x["repeatDifferencePct"])>cfg["maxDifferencePct"] for x in detail["sky"]):
        return None,dict(detail,status="REFERENCE_DOES_NOT_REPEAT")
    return truth,dict(detail,status="MEASURED")


def pinned_measure():
    raw=(base/"metodo-originale.py").read_bytes()
    tree=ast.parse(raw)
    defs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in {"component","measure"}]
    need(len(defs)==2,"Pinned method unavailable")
    measure=next(n for n in defs if n.name=="measure")
    need([a.arg for a in measure.args.args]==["sci","dq","area","xy","neighbor","truth","cfg"],"Signature differs")
    measure.args.args.append(ast.arg(arg="exposure_seconds"))
    flux=[n for n in measure.body if isinstance(n,ast.Assign) and len(n.targets)==1 and
          isinstance(n.targets[0],ast.Name) and n.targets[0].id=="flux"]
    need(len(flux)==1 and isinstance(flux[0].value,ast.BinOp) and
         isinstance(flux[0].value.right,ast.Constant) and flux[0].value.right.value==130,"Flux divisor differs")
    flux[0].value.right=ast.Name(id="exposure_seconds",ctx=ast.Load())
    module=ast.fix_missing_locations(ast.Module(body=defs,type_ignores=[]))
    scope=dict(np=np,deque=deque,need=need)
    exec(compile(module,"metodo-originale.py","exec"),scope)
    return scope["measure"]


def paired_support(all_frames, placements, pam, cfg, results):
    cap=cfg["stampRadius"]
    radius=np.hypot(*np.mgrid[-cap:cap+1,-cap:cap+1])
    aperture=radius<=cfg["radius"]
    cut={}
    for mode,frames in all_frames.items():
        rows=[]
        for i,((s,dq,err),(x,y)) in enumerate(zip(frames,placements,strict=True)):
            sl=np.s_[y-cap:y+cap+1,x-cap:x+cap+1]
            value=s.section[sl].astype(float)*pam[sl]/(150 if i<2 else 40)
            flags=dq.section[sl]
            clean=np.isin(flags,cfg["allowedDQ"])&np.isfinite(value)
            if i>=2:
                errors=err.section[sl]
                clean&=np.isfinite(errors)&(errors>0)
            tolerated=clean.copy()
            if i<2:
                tolerated|=np.isin(flags,[256,320])&np.isfinite(value)
            rows.append((value,clean,tolerated))
        cut[mode]=rows
    details=[]
    for i in (0,1):
        linked=[mode for mode in cut if results[mode]["longMeasurements"][i]["status"]=="MEASURED"]
        if len(linked)!=len(cut):
            details.append(dict(index=i,status="PREVIOUS_SUPPORT_SCREEN_FAILED"))
            continue
        all_rows=[c[j] for c in cut.values() for j in (i,2,3)]
        valid=np.logical_and.reduce([v[2] for v in all_rows])
        sky_good=np.logical_and.reduce([v[1] for v in all_rows])
        support=aperture&valid
        coverage=int(support.sum())/int(aperture.sum())
        if coverage<cfg["minimumSupport"] or not valid[radius<=cfg["coreRadius"]].all():
            details.append(dict(index=i,status="PAIRED_SUPPORT_TOO_SMALL",coverage=coverage))
            continue
        report=[]
        for lo,hi in cfg["skyAnnuli"]:
            sky=sky_good&(lo<=radius)&(radius<=hi)
            need(sky.sum()>=cfg["minimumSky"],"Shared sky support")
            flux={mode:[float((rows[j][0][support]-np.median(rows[j][0][sky])).sum()) for j in (i,2,3)]
                  for mode,rows in cut.items()}
            need(min(v for rates in flux.values() for v in rates)>0,"Positive paired rates")
            errors={mode:[100*(v[0]-z)/z for z in v[1:]] for mode,v in flux.items()}
            report.append(dict(sky=[lo,hi],rates=flux,errorsPct=errors,skyPixels=int(sky.sum()),
                               flcMinusFltErrorPctPoints=[b-a for a,b in zip(errors["flt"],errors["flc"],strict=True)]))
        details.append(dict(index=i,status="MEASURED",commonAperturePixels=int(support.sum()),
                            coverage=coverage,records=report))
    return details


def main():
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    words=(base/"protocollo.json").read_bytes()
    protocol=json.loads(words)
    cfg=json.loads((base/"protocollo-ngc288.json").read_bytes())
    for k,digest in protocol["pins"].items():
        need(sha(base/k)==digest,k)
    need(cfg["radius"]==protocol["aperture"] and cfg["minimumSupport"]==protocol["minSupport"]
         and cfg["maxDifferencePct"]==protocol["maximumLongShortErrorPct"]==protocol["maximumShortRepeatPct"],
         "NGC288 thresholds changed")
    placements=json.loads((base/"centri.json").read_bytes())["centersXY"]
    pam=fits.getdata(base/"wfc1_newpam.fits")
    cat=catalogue()
    measure=pinned_measure()
    result={}
    file_names={}
    for mode in ("flt","flc"):
        frames=[p for p in protocol["inputs"] if p["mode"]==mode]
        file_names[mode]=frames
        need([r["exptime"] for r in frames]==[150,150,40,40],mode)
        with ExitStack() as st:
            hdus=[]
            pix=[]
            for r in frames:
                path=base/r["file"]
                need(sha(path)==r["sha256"],path)
                h=st.enter_context(fits.open(path,memmap=False))
                hdus.append(h)
                pix.append(load_detector(h,r))
            links=[association(h,ext[0],xy,cat,protocol["maximumGaiaDistancePx"],cfg["maxReferenceMagnitudeDelta"])
                   for h,ext,xy in zip(hdus,pix,placements,strict=True)]
            linked=[x["gaiaDR3"] for x in links]
            truth,ref=short_reference(*short_stamps(pix[2:],placements[2:],pam,cfg),cfg)
            rows=[]
            for i in (0,1):
                if None in linked or len(set(linked))!=1:
                    rows.append(dict(file=frames[i]["file"],status="ASTROMETRIC_ID_NOT_VERIFIED"))
                elif truth is None:
                    rows.append(dict(file=frames[i]["file"],status="SHORT_REFERENCE_INELIGIBLE"))
                else:
                    v=measure(*pix[i][:2],pam,placements[i],links[i]["nearestBrightNeighbourPx"],
                              truth,cfg,frames[i]["exptime"])
                    rows.append(dict(file=frames[i]["file"],**v))
            result[mode]=dict(astrometricLinks=links,shortReference=ref,longMeasurements=rows)
    with ExitStack() as stack:
        paired={mode:[load_detector(stack.enter_context(fits.open(base/r["file"],memmap=False)),r)
                      for r in frames] for mode,frames in file_names.items()}
        comparison=paired_support(paired,placements,pam,cfg,result)
    print(json.dumps(dict(pairedFLTAndFLC=comparison,protocolSha256=sha256(words).hexdigest(),field="NGC104",program=17656,
                          scienceSample=1,passesAcrossInstruments=False,scientificClosures=0,results=result),
                     indent=2,sort_keys=True,allow_nan=False))

if __name__=="__main__":
    main()
