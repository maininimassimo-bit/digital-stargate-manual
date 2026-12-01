"""Cross FLT/FLC radiometry with each local registration on fixed support."""
import ast
import hashlib
import json
from pathlib import Path
import sys

deps, raw_source, flc_source, geometry, recomposition, common, protocol, out=map(Path,sys.argv[1:])
sys.path.insert(0,str(deps))
import numpy as np
import astropy
from astropy.io import fits

assert (np.__version__,astropy.__version__)==("2.3.5","7.2.0")


def verified(path,pin):
    with path.open("rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest()==pin,path
    return path


def pinned(path,pin):
    return json.loads(verified(path,pin).read_bytes())


def extract(path,pin,wanted):
    nodes=[n for n in ast.parse(verified(path,pin).read_bytes()).body
           if isinstance(n,ast.FunctionDef) and n.name in wanted]
    assert {node.name for node in nodes}==wanted
    scope=dict(np=np,fits=fits,checked=verified,observation=raw_source)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),path.name,"exec"),scope)
    return scope


raw=protocol.read_bytes()
plan=json.loads(raw)
cfg=pinned(recomposition/"protocollo.json",plan["recompositionProtocol"])
geo=pinned(geometry/"wide"/"protocollo.json",plan["subpixelWideProtocol"])
cte=pinned(flc_source/"protocollo.json",plan["cteProtocol"])
photos=extract(recomposition/"verifica.py",plan["recompositionCode"],{"component","edge_stats"})
warp=extract(geometry/"verifica.py",plan["subpixelCode"],{"interpolator","optimize"})
centers=pinned(common/"riscontro.json",cfg["pins"]["common"])["centersXY"]
basis=[pinned(raw_source/f"protocollo-{obs}.json",cfg["pins"][k])
       for k,obs in (("primary","jfdp02vfq"),("replicate","jfdp02vdq"))]
metadata=[basis[0]["inputs"][0],basis[1]["inputs"][0],*basis[0]["inputs"][1:]]
assert [row["exptime"] for row in metadata]==[150,150,40,40]
cap=cfg["sky"][1]
yy,xx=np.mgrid[-cap:cap+1,-cap:cap+1]
radius=np.hypot(xx,yy)
aperture=radius<=cfg["radius"]
pam=fits.getdata(verified(raw_source/"wfc1_newpam.fits",basis[0]["pam"]["1"]))


def stamp(file,pin,center,seconds,obs,product):
    with fits.open(verified(file,pin),memmap=False) as stack:
        h=stack[0].header
        assert (h["ROOTNAME"],h["PROPOSID"],h["CCDGAIN"],h["EXPTIME"])==(obs,17656,2,seconds)
        assert (h["PCTECORR"]=="COMPLETE")== (product=="FLC")
        assert "F606W" in (h["FILTER1"],h["FILTER2"])
        sci,=[r for r in stack if r.name=="SCI" and r.header["CCDCHIP"]==1]
        assert sci.header["BUNIT"]=="ELECTRONS"
        ox,oy=(-int(sci.header[key]) for key in ("LTV1","LTV2"))
        x,y=center
        sl=np.s_[y-cap:y+cap+1,x-cap:x+cap+1]
        area=pam[y+oy-cap:y+oy+cap+1,x+ox-cap:x+ox+cap+1]
        assert area.shape==xx.shape and (area>0).all()
        value=sci.section[sl].astype(float)*area/seconds
        dq=stack["DQ",sci.ver].section[sl].copy()
        detector=(sci.shape,tuple(sci.header[k] for k in ("LTV1","LTV2","LTM1_1","LTM2_2")))
        return value,dq,detector


samples={"FLT":[],"FLC":[]}
by_flc={x["file"]:x["sha256"] for x in cte["flc"]}
for m,center in zip(metadata,centers,strict=True):
    obs=m["file"].split("_")[0]
    name=obs+"_flc.fits"
    a=stamp(raw_source/m["file"],m["sha256"],center,m["exptime"],obs,"FLT")
    b=stamp(flc_source/name,by_flc[name],center,m["exptime"],obs,"FLC")
    assert a[2]==b[2]
    samples["FLT"].append(a[:2])
    samples["FLC"].append(b[:2])
clean={
    key:[np.isin(q,[0,64])&np.isfinite(v) for v,q in group] for key,group in samples.items()
}
strict=np.logical_and.reduce([item for group in clean.values() for item in group])
sky=strict&(radius>=cfg["sky"][0])&(radius<=cap)
assert sky.sum()>=400
rates={
    key:[a-np.median(a[sky]) for a,_ in group] for key,group in samples.items()
}
grid=np.arange(geo["gridLow"],geo["gridHigh"]+geo["gridStep"]/2,geo["gridStep"])
deep_results=[]
for deep in (0,1):
    component=[photos["component"](samples[k][deep][1],cap,cfg["expectedComponentPixels"]) for k in samples]
    if not np.array_equal(*component):
        deep_results.append(dict(exposure=metadata[deep]["file"],status="FULL_WELL_MASK_CHANGED"))
        continue
    mask=component[0]
    y,x=np.where(mask)
    distance=np.min(np.hypot(yy[:,:,None]-(y-cap),xx[:,:,None]-(x-cap)),axis=2)
    lo,hi=geo["trainingAnnulus"]
    training=(radius>=lo)&(radius<=hi)&(distance>=geo["guardAroundTrail"])&clean["FLT"][deep]&clean["FLC"][deep]
    fits={}
    for product in samples:
        fitted=[]
        for i in (2,3):
            use=clean["FLT"][i]&clean["FLC"][i]
            (dx,dy,_,_),report=warp["optimize"](rates[product][deep],rates[product][i],use,
                                                   xx,yy,training,grid,geo["minimumTrainingPixels"])
            fitted.append(dict(dx=dx,dy=dy,**report))
        fits[product]=fitted
    supports=(clean["FLT"][deep]|mask)&(clean["FLC"][deep]|mask)&aperture
    aligned={}
    for product in samples:
        candidates={"INTEGER":rates[product][2:]}
        for fit_source,fitted in fits.items():
            arrays=[]
            for i,solution in enumerate(fitted,start=2):
                v,valid=warp["interpolator"](rates[product][i],clean[product][i],xx,yy,solution["dx"],solution["dy"])
                arrays.append(v)
                supports &= valid
            candidates[fit_source]=arrays
        supports &=clean[product][2]&clean[product][3]
        aligned[product]=candidates
    n=int(supports.sum())
    coverage=n/int(aperture.sum())
    assert supports[mask].all() and n>0
    cases=[]
    for product,candidates in aligned.items():
        long=rates[product][deep]
        for fit_kind,shorts in candidates.items():
            for i in range(2):
                guide,held=shorts[i],shorts[1-i]
                truth=float(held[supports].sum())
                assert truth>0
                endpoints=[]
                for width in [None,*cfg["widths"]]:
                    if width is None:
                        restored=long
                    else:
                        w=mask.astype(float) if width==0 else .5*(1+np.cos(np.pi*np.minimum(distance/width,1)))
                        restored=long+(guide-long)*w
                    error=restored-held
                    percent=100*float(error[supports].sum())/truth
                    edge=photos["edge_stats"](error,mask,supports)
                    endpoints.append(dict(width=width,biasPct=percent,edge=edge,
                          meetsBoth=coverage>=geo["minimumApertureCoverage"] and abs(percent)<=geo["maximumAbsoluteFluxErrorPct"]))
                cases.append(dict(product=product,registration=fit_kind,guide=metadata[i+2]["file"],
                                  held=metadata[3-i]["file"],metrics=endpoints))
    deep_results.append(dict(exposure=metadata[deep]["file"],status="MEASURED",matchedPixels=n,coverage=coverage,
                             aperturePixels=int(aperture.sum()),alignment=fits,cases=cases))
out_doc=dict(schema=plan["schema"],protocolSha256=hashlib.sha256(raw).hexdigest(),
             skyPixels=int(sky.sum()),results=deep_results,nativeExecutions=0,scientificClosures=0)
with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(out_doc,f,indent=2,sort_keys=True,allow_nan=False)
    f.write("\n")
