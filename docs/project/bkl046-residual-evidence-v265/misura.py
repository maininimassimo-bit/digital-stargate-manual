from collections import deque
from hashlib import file_digest,sha256
from pathlib import Path
import ast
import io
import json
import math
import sys
import warnings
import xml.etree.ElementTree as ET

sys.path.insert(0,r"O:\BKL046-ACS-WFC-runtime-7.2.0")
import astropy
from astropy.io import fits,votable
from astropy.time import Time
from astropy.wcs import WCS,FITSFixedWarning
import numpy as np

root=Path(__file__).resolve().parent
base=Path("O:/BKL046-NGC288-recupero-carica-v1")


def need(condition,info):
    if not condition:
        raise ValueError(info)


def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def fitting_functions():
    names={"gaia_sky","design","centroid","fit_anchors"}
    defs=[n for n in ast.parse((base/"astrometria.py").read_bytes()).body
          if isinstance(n,ast.FunctionDef) and n.name in names]
    need({n.name for n in defs}==names,"Anchor fit missing functions")
    scope=dict(np=np,math=math,io=io,ET=ET,votable=votable)
    exec(compile(ast.Module(body=defs,type_ignores=[]),"astrometria.py","exec"),scope)
    return scope


def references(cfg):
    r=json.loads((base/"fotometria.json").read_bytes())
    index={}
    for obj in r["comparisons"]:
        rows=[a for a in obj["comparisons"] if a["radius"]==cfg["radius"]]
        if len(rows)==len(cfg["skyAnnuli"]) and all(a["status"]=="MEASURED" and a["withinFivePct"] for a in rows):
            index[obj["gaiaDR3"]]={tuple(a["sky"]):a["netElectronsPerSecond"] for a in rows}
    need(len(index)==8,"Short reference sample differs")
    return index


def component(mask,seeds):
    visited=set()
    queue=deque(seeds)
    while queue:
        y,x=queue.popleft()
        if (y,x) in visited or not (0<=y<mask.shape[0] and 0<=x<mask.shape[1]) or not mask[y,x]:
            continue
        visited.add((y,x))
        queue.extend((y+j,x+i) for i in (-1,0,1) for j in (-1,0,1) if i or j)
    return visited


def measure(sci,dq,area,xy,neighbor,truth,cfg,ignored_bit=0):
    cx,cy=(int(round(v)) for v in xy)
    cap=cfg["stampRadius"]
    if not (cap<=cx<sci.shape[1]-cap and cap<=cy<sci.shape[0]-cap):
        return dict(status="EDGE")
    sl=np.s_[cy-cap:cy+cap+1,cx-cap:cx+cap+1]
    data=sci.section[sl]
    flags=np.asarray(dq.section[sl],dtype=np.uint16)
    if ignored_bit:
        flags=flags & np.uint16(0xffff ^ ignored_bit)
    pam=area[sl]
    need(data.shape==flags.shape==pam.shape and np.isfinite(pam).all() and (pam>0).all(),xy)
    rr=np.hypot(*np.mgrid[-cap:cap+1,-cap:cap+1])
    core=rr<=cfg["coreRadius"]
    aperture=rr<=cfg["radius"]
    saturated=(flags&cfg["fullWellBit"])!=0
    seeds=[tuple(map(int,z)) for z in np.argwhere(saturated&core)]
    islands=[]
    visited=set()
    for p in seeds:
        if p in visited:
            continue
        island=component(saturated,[p])
        islands.append(island)
        visited.update(island)
    diagnostic=dict(centerXY=[cx,cy],projectedXY=list(map(float,xy)),componentsAtCore=len(islands),
                    nearestBrightNeighborPx=neighbor)
    if len(islands)!=1:
        return dict(diagnostic,status="NO_UNIQUE_FULL_WELL_COMPONENT")
    trail=islands[0]
    y,x=(np.array(sorted(trail)).T)
    diagnostic.update(trailPixels=len(trail),trailSpanY=int(np.ptp(y)+1),
                      trailMaxRadius=float(rr[y,x].max()))
    if np.any(rr[y,x]>cfg["radius"]-1):
        return dict(diagnostic,status="TRAIL_NOT_CONTAINED")
    if np.any((flags[aperture]&cfg["ADCBit"])!=0):
        return dict(diagnostic,status="ADC_CLIPPING")
    owned=np.zeros_like(saturated)
    owned[y,x]=True
    if np.any(aperture&saturated&~owned):
        return dict(diagnostic,status="OTHER_SATURATION")
    if neighbor is not None and neighbor<=cfg["radius"]:
        return dict(diagnostic,status="CROWDING")
    clean=np.isin(flags,cfg["allowedDQ"])&np.isfinite(data)
    # The full-well flag is accepted only on the connected target trail.
    target=owned & np.isin(flags,[cfg["fullWellBit"],cfg["fullWellBit"]|64]) & np.isfinite(data)
    good=clean|target
    region=aperture&good
    n=int(region.sum())
    coverage=n/int(aperture.sum())
    diagnostic.update(support=coverage,nominalPixels=int(aperture.sum()),usedPixels=n,
                      badCore=int(np.count_nonzero(core&~good)),
                      badTrail=int(np.count_nonzero(owned&~target)),
                      cr4096InAperture=int(np.count_nonzero(aperture&((flags&4096)!=0))),
                      cr4096InCore=int(np.count_nonzero(core&((flags&4096)!=0))),
                      cr4096InTrail=int(np.count_nonzero(owned&((flags&4096)!=0))))
    if not good[core].all() or not target[y,x].all() or coverage<cfg["minimumSupport"]:
        return dict(diagnostic,status="INSUFFICIENT_SUPPORT")
    flux=data.astype(float)*pam/130
    reports=[]
    for lo,hi in cfg["skyAnnuli"]:
        sky=(rr>=lo)&(rr<=hi)&clean
        if sky.sum()<cfg["minimumSky"]:
            return dict(diagnostic,status="INSUFFICIENT_BACKGROUND")
        background=float(np.median(flux[sky]))
        total=float((flux[region]-background).sum())
        if total<=0:
            return dict(diagnostic,status="NONPOSITIVE_SIGNAL")
        expected=truth[(lo,hi)]
        ratio=[100*(total-t)/t for t in expected]
        reports.append(dict(sky=[lo,hi],rate=total,expected=expected,errorsPct=ratio,
                            bothWithinFivePct=all(abs(v)<=cfg["maxDifferencePct"] for v in ratio)))
    return dict(diagnostic,status="MEASURED",measurements=reports,
                withinFivePctBothBackgrounds=all(r["bothWithinFivePct"] for r in reports))


def exposure(row, refs, fitting, common, cfg, pam):
    path=base/row["name"]
    need(path.stat().st_size==row["size"] and sha(path)==row["sha256"],path.name)
    per_source={oid:[] for oid in refs}
    registrations=[]
    with fits.open(path,memmap=False) as h:
        h.verify("exception")
        p=h[0].header
        need(p["ROOTNAME"].lower()==row["root"] and p["EXPTIME"]==130 and p["PROPOSID"]==10775 and
             p["CCDGAIN"]==2 and "F606W" in (p["FILTER1"],p["FILTER2"]),path.name)
        epoch=float(Time(p["EXPSTART"],format="mjd",scale="utc").tcb.jyear)
        ra,dec,ids,g,ruwe=fitting["gaia_sky"]((base/"gaia.xml").read_bytes(),epoch,common)
        for s in (x for x in h if x.name=="SCI"):
            chip=s.header["CCDCHIP"]
            need(s.shape==(2048,4096) and s.header["BUNIT"]=="ELECTRONS",path.name)
            need(s.header["LTV1"]==s.header["LTV2"]==0,path.name)
            err,dq=h["ERR",s.ver],h["DQ",s.ver]
            w=WCS(s.header,h).celestial
            pos=np.array(w.all_world2pix(ra,dec,0,quiet=True)).T
            # Held-out science targets do not contribute to the astrometric fit.
            without_targets=np.array([str(i) not in refs for i in ids])
            bright_for_fit=np.where(without_targets,g,np.inf)
            coeff,fit=fitting["fit_anchors"](pos,s,err,dq,bright_for_fit,ruwe,common)
            registrations.append(dict(chip=chip,fit=fit))
            if coeff is None:
                continue
            corrected=pos+fitting["design"](pos)@coeff
            height,width=s.shape
            for i,key in enumerate(map(str,ids)):
                if key not in refs:
                    continue
                xy=corrected[i]
                if not (0<=xy[0]<width and 0<=xy[1]<height):
                    continue
                neighbors=(ids!=ids[i])&(g<=g[i]+cfg["maxReferenceMagnitudeDelta"])
                distances=np.linalg.norm(corrected[neighbors]-xy,axis=1)
                distances=distances[np.isfinite(distances)]
                nearest=float(distances.min()) if len(distances) else None
                original=measure(s,dq,pam[chip],xy,nearest,refs[key],cfg)
                alternate = {}
                if original["status"] == "INSUFFICIENT_SUPPORT" and original["cr4096InAperture"]:
                    result=measure(s,dq,pam[chip],xy,nearest,refs[key],cfg,4096)
                    alternate["diagnosticWithout4096"]=result
                per_source[key].append(dict(chip=chip,**original,**alternate))
    return dict(root=row["root"],registrations=registrations,results={
        key:items[0] if len(items)==1 else dict(status="NO_UNIQUE_PROJECTION",projections=len(items))
        for key,items in per_source.items()})


def main():
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    need((astropy.__version__,np.__version__)==("7.2.0","2.3.5"),"Runtime changed")
    frozen=(root/"protocollo.json").read_bytes()
    opts=json.loads(frozen)
    assert opts["counterfactualBit"]==4096
    for leaf,pin in (("verifica.py","sourceProgramSha256"),("protocollo.json","sourceProtocolSha256"),
                     ("manifest.json","sourceManifestSha256"),("riscontro.json","sourceReportSha256")):
        need(sha(base/leaf)==opts[pin],leaf)
    baseline=json.loads((base/"riscontro.json").read_bytes())
    protocol=(base/"protocollo.json").read_bytes()
    cfg=json.loads(protocol)
    for name,digest in cfg["pins"].items():
        need(sha(base/name)==digest,name)
    refs=references(cfg)
    fitting=fitting_functions()
    common=json.loads((base/"astrometria.json").read_bytes())
    common["anchorGmag"]=cfg["anchorGmag"]
    pam={chip:fits.getdata(base/f"wfc{chip}_newpam.fits") for chip in (1,2)}
    manifest=json.loads((base/"manifest.json").read_bytes())
    need(len(manifest)==8,"Long exposure roster differs")
    results=[exposure(row,refs,fitting,common,cfg,pam) for row in manifest]
    summary={key:dict(attempts=len(results),
                      measured=sum(r["results"][key]["status"]=="MEASURED" for r in results),
                      withinFivePct=sum(bool(r["results"][key].get("withinFivePctBothBackgrounds")) for r in results))
             for key in refs}
    cases=[]
    for obs in results:
        for uid,record in obs["results"].items():
            alternate=record.pop("diagnosticWithout4096",None)
            if alternate is not None:
                cases.append(dict(root=obs["root"],source=uid,original=record,
                                  recomputed=alternate,remainsHistoricallyExcluded=True))
    assert results==baseline["exposures"] and summary==baseline["sourceSummary"]
    assert len(cases)==14
    recovered=[x for x in cases if x["recomputed"]["status"]=="MEASURED"]
    passes=[x for x in recovered if x["recomputed"]["withinFivePctBothBackgrounds"]]
    failures=[x for x in recovered if not x["recomputed"]["withinFivePctBothBackgrounds"]]
    absolute=[abs(e) for x in recovered for stage in x["recomputed"]["measurements"] for e in stage["errorsPct"]]
    out=dict(protocolSha256=sha256(frozen).hexdigest(),originalCases=64,originalMeasured=41,
             originalExcluded=23,excludedWith4096=len(cases),excludedWithout4096=23-len(cases),
             candidateSupportChanges=len(recovered),candidateWithinTolerance=len(passes),
             candidateOutsideTolerance=len(failures),maximumCounterfactualAbsoluteErrorPct=max(absolute,default=None),
             originalReportReproduced=True,scientificClosures=0,nativeRuns=0,cases=cases)
    print(json.dumps(out,sort_keys=True,indent=2,allow_nan=False))

if __name__=="__main__":
    main()
