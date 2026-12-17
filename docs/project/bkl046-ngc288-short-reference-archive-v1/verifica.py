from collections import defaultdict
from hashlib import file_digest, sha256
from pathlib import Path
import ast
import io
import json
import math
import sys
import warnings
import xml.etree.ElementTree as ET

sys.path.insert(0, r"O:\BKL046-ACS-WFC-runtime-7.2.0")
import astropy
from astropy.io import fits, votable
from astropy.time import Time
from astropy.wcs import WCS, FITSFixedWarning
import numpy as np

base=Path(__file__).resolve().parent
pins=json.loads((base/"pins.json").read_bytes())


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def verified(name):
    content=(base/name).read_bytes()
    require(sha256(content).hexdigest()==pins[name],name)
    return content


def functions(source, names, scope):
    selected=[x for x in ast.parse(verified(source)).body if isinstance(x,ast.FunctionDef) and x.name in names]
    require({x.name for x in selected}==names, source)
    exec(compile(ast.Module(body=selected,type_ignores=[]),source,"exec"),scope)
    return scope


def anchor_diagnostic(pos, sci, dq, g, ruwe, cfg):
    valid=pos[np.isfinite(pos).all(axis=1)]
    gmin,gmax=cfg["anchorGmag"]
    indices=np.flatnonzero((g>=gmin)&(g<=gmax)&(ruwe<=cfg["maximumRuWe"]))
    yy,xx=np.mgrid[-8:9,-8:9]
    search=xx*xx+yy*yy<=cfg["maximumAnchorSearchPx"]**2
    eligible=flagged=0
    for i in indices:
        x,y=pos[i]
        if not (8<=x<sci.shape[1]-8 and 8<=y<sci.shape[0]-8):
            continue
        if np.count_nonzero(np.sum((valid-pos[i])**2,axis=1)<cfg["minimumNeighborSeparationPx"]**2)!=1:
            continue
        ix,iy=int(round(x)),int(round(y))
        data=sci.section[iy-8:iy+9,ix-8:ix+9]
        if data.shape!=search.shape or not np.any(search&np.isfinite(data)):
            continue
        row,col=np.unravel_index(np.argmax(np.where(search&np.isfinite(data),data,-np.inf)),data.shape)
        flag=int(dq.section[iy+row-8:iy+row-7,ix+col-8:ix+col-7][0,0])
        eligible+=1
        flagged+=bool(flag&4096)
    return dict(geometricallyEligible=eligible,localMaximumWith4096=flagged)


def evaluate(fl, targets, catalogue, astro, metrics, common, cfg):
    path=base/fl["file"]
    with path.open("rb") as f:
        require(path.stat().st_size==fl["bytes"] and file_digest(f,"sha256").hexdigest()==fl["sha256"],path.name)
        f.seek(0)
        card=f.read(65536)
    require(sha256(card).hexdigest()==fl["headerSha256"] and card==(base/fl["header"]).read_bytes(),path.name)
    with fits.open(path,memmap=False) as h:
        p=h[0].header
        require(p["ROOTNAME"].lower()==fl["root"] and p["CCDGAIN"]==2 and
                "F606W" in (p["FILTER1"],p["FILTER2"]) and p["DETECTOR"]=="WFC",path.name)
        epoch=float(Time(p["EXPSTART"],format="mjd",scale="utc").tcb.jyear)
        ra,dec,ids,g,ruwe=astro["gaia_sky"](catalogue,epoch,common)
        candidates=defaultdict(list)
        fits_rows=[]
        for s in (x for x in h if x.name=="SCI"):
            chip=s.header["CCDCHIP"]
            w=WCS(s.header,h).celestial
            pos=np.array(w.all_world2pix(ra,dec,0,quiet=True)).T
            err,dq=h["ERR",s.ver],h["DQ",s.ver]
            coeff,fit=astro["fit_anchors"](pos,s,err,dq,g,ruwe,common)
            inside=(pos[:,0]>=0)&(pos[:,0]<s.shape[1])&(pos[:,1]>=0)&(pos[:,1]<s.shape[0])
            geometric=[str(oid) for oid,keep in zip(ids,inside,strict=True) if keep and str(oid) in targets]
            dq_values=dq.data
            alternates={}
            if fl["root"]=="j9l929dwq":
                for key in ("A","B"):
                    wa=WCS(s.header,h,key=key).celestial
                    pa=np.array(wa.all_world2pix(ra,dec,0,quiet=True)).T
                    _, check=astro["fit_anchors"](pa,s,err,dq,g,ruwe,common)
                    alternates[key]=dict(wcsName=s.header[f"WCSNAME{key}"],registration=check)
            fits_rows.append(dict(chip=chip,registration=fit, wcsName=s.header.get("WCSNAME"),
                                  alternateWCS=alternates, anchorDiagnostic=anchor_diagnostic(pos,s,dq,g,ruwe,common), geometricTargets=sorted(geometric),
                                  gaiaFootprintRows=int(inside.sum()),dq4096Pixels=int(((dq_values&4096)!=0).sum())))
            if coeff is None:
                continue
            for oid,xy in zip(ids,pos,strict=True):
                key=str(oid)
                if key not in targets or not np.isfinite(xy).all():
                    continue
                x,y=xy+astro["design"](np.array([xy]))@coeff
                if 0<=x<s.shape[1] and 0<=y<s.shape[0]:
                    candidates[key].append(dict(chip=chip,**metrics["short_metrics"](s,err,dq,(x,y),cfg)))
        samples={}
        for oid in sorted(targets):
            rows=candidates[oid]
            samples[oid]=rows[0] if len(rows)==1 else dict(status="NO_UNIQUE_SHORT_PROJECTION", projections=len(rows))
        return dict(root=fl["root"],seconds=p["EXPTIME"],date=p["DATE-OBS"],proposal=p["PROPOSID"],
                    registrations=fits_rows,controls=samples)


def main():
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    require((astropy.__version__, np.__version__)==("7.2.0","2.3.5"),"Runtime version mismatch")
    targets={x["gaiaDR3"] for x in json.loads(verified("posizioni.json"))}
    require(len(targets)==12,"Control count")
    catalogue=verified("gaia.xml")
    common=json.loads(verified("astrometria.json"))
    cfg=json.loads(verified("criteri.json"))
    scope=dict(ET=ET,votable=votable,np=np,math=math,io=io)
    astro=functions("astrometria.py",{"gaia_sky","design","centroid","fit_anchors"},scope)
    metrics=functions("selezione.py",{"short_metrics"},dict(np=np,math=math))
    results=[evaluate(fl,targets,catalogue,astro,metrics,common,cfg)
             for fl in json.loads((base/"manifest-full.json").read_bytes())]
    require(len(results)==2,"Expected 2 new short exposures")
    passed=[oid for oid in sorted(targets)
            if all(r["controls"][oid]["status"]=="READY_FOR_FLUX_COMPARISON" for r in results)]
    print(json.dumps(dict(exposures=results,bothNewShortCoresPass=passed,
                          measuredFlux=False,shortPhotometryQualified=False),
                     sort_keys=True,indent=2,allow_nan=False))

if __name__=="__main__":
    main()
