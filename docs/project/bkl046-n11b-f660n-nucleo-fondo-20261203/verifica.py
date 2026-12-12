from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

CURRENT_WEIGHTS="c3d8f666b7f5593c349094309a850f74a4588ea573016bf90e32f36ac83e3f54"
SINGLE="de211142499e165ac354fe0c26bdc96bb0b5bd0a986eb287c18e079d719ab8a7"


def check(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def once(raw,a,b):
    if raw.count(a)!=1:
        raise ValueError("Pinned drizzle boundary changed")
    return raw.replace(a,b)


def measure(pair,common,scale,phase,models,np):
    image,weights,_=pair
    py,px=np.mgrid[-27:28,-27:28]
    x,y=(px-phase)*scale,(py-phase)*scale
    radius=np.hypot(x,y)
    good=common&(weights>0)&np.isfinite(image)
    data=np.where(good,image,0)
    linear=np.stack([np.ones_like(x),x,y],axis=-1)
    bases={0:linear[:,:,:1],1:linear,2:np.stack([np.ones_like(x),x,y,x*x,x*y,y*y],axis=-1)}

    def fit_sky(model):
        lo,hi=model["annulusArcsec"]
        use=(lo<=radius)&(radius<=hi)&good
        if use.sum()<30:
            return None
        basis=bases[model["degree"]]
        coefficient,_,rank,_=np.linalg.lstsq(basis[use],data[use],rcond=None)
        if rank!=basis.shape[-1]:
            return None
        return basis@coefficient

    nominal=fit_sky(models[1])
    if nominal is None:
        raise ValueError("Archived sky model lost support")
    first=data-nominal
    core=np.where((radius<=.1375)&good,np.maximum(first,0),0)
    if core.sum()<=0:
        raise ValueError("Nonpositive core")
    center=np.asarray([(core*x).sum(),(core*y).sum()])/core.sum()
    trace=float((core*((x-center[0])**2+(y-center[1])**2)).sum()/core.sum())
    points=np.stack([x.ravel(),y.ravel()],axis=-1)
    grid=((np.arange(24)+.5)/24-.5)*scale
    dy,dx=np.meshgrid(grid,grid)
    offsets=np.stack([dx.ravel(),dy.ravel()],axis=-1)
    d2=np.sum((points[:,None,:]+offsets[None,:,:]-center)**2,axis=-1)
    apertures=np.asarray([(d2<=rr*rr).mean(axis=-1)*good.ravel() for rr in (.10,.25)])
    outcomes=[]
    for spec in models:
        sky=fit_sky(spec)
        if sky is None:
            outcomes.append({"state":"INSUFFICIENT_ANNULUS"})
            continue
        num,den=apertures@(data-sky).ravel()
        if min(num,den)<=0:
            outcomes.append({"state":"NONPOSITIVE_FLUX"})
            continue
        outcomes.append({"state":"MEASURED","coreRate":float(num),"referenceRate":float(den),
                         "fraction":float(num/den),"skyAtPatchOrigin":float(sky[27,27])})
    return {"coreSecondMomentTraceArcsec2":trace,"centerArcsec":center.tolist(),"fits":outcomes}


def compare(first,second,np):
    if first["state"]!="MEASURED" or second["state"]!="MEASURED":
        return {"state":"UNMEASURED"}
    dn=float(np.log(second["coreRate"]/first["coreRate"]))
    dd=float(np.log(second["referenceRate"]/first["referenceRate"]))
    df=float(np.log(second["fraction"]/first["fraction"]))
    if not np.isclose(dn-dd,df,atol=2e-15,rtol=0):
        raise ValueError("Ratio decomposition failed")
    return dict(state="MEASURED",fractionDifferencePp=100*(second["fraction"]-first["fraction"]),
                coreRateLogDifference=dn,referenceRateLogDifference=dd,fractionLogDifference=df)


def main(root,runtime,engine,scratch,protocol,out):
    sys.path.insert(0,str(runtime))
    import numpy as np
    settings=json.loads(protocol.read_bytes())
    original=root/"BKL046-N11B-ACS-drizzle-copertura-DQ-20261203"
    weights=root/"BKL046-N11B-ACS-drizzle-pesi-registrazione-20261203"/"verifica-v2.py"
    previous=root/"BKL046-N11B-ACS-drizzle-singole-pose-20261203"/"riscontro.json"
    frozen=json.loads(check(previous,SINGLE))["fields"]
    wrapper={"__name__":"fixed_source","__file__":str(weights)}
    exec(compile(check(weights,CURRENT_WEIGHTS),str(weights),"exec"),wrapper)
    raw=wrapper["compose"](original/"verifica.py")
    raw=once(raw,'    for weight_policy in ("equal","backgroundErr","pixelErr"):',
                 '    for weight_policy in ("equal",):')
    anchor='                        region=np.hypot((output_x-phase)*scale,(output_y-phase)*scale)<=.25'
    raw=once(raw,anchor,'                        profile_components((band,scale,pixfrac,alignment,phase),selected,coadd)\n'+anchor)
    summaries={}
    with tempfile.TemporaryDirectory(prefix="N11B-sky-sensitivity-",dir=scratch) as name:
        for field in settings["fields"]:
            known={tuple(row["parameters"]):row for row in frozen[field]["rows"]}
            results=[]

            def callback(parameters,selected,coadd):
                band,scale,pixfrac,alignment,phase=parameters
                target=settings["configuration"]
                if band not in settings["filters"] or scale!=target["scaleArcsec"] or phase!=target["phasePixels"]:
                    return
                if parameters not in known:
                    raise ValueError("Expected configuration missing")
                products=[[coadd([frame],scale,pixfrac,alignment,phase,"equal") for frame in visit]
                           for visit in selected.values()]
                support=np.logical_and.reduce([item[2]>0 for visit in products for item in visit])
                values=[[measure(item,support,scale,phase,settings["skyModels"],np) for item in visit]
                        for visit in products]
                nominal=[[row["fits"][1]["fraction"] for row in visit] for visit in values]
                if not np.allclose(nominal,known[parameters]["singletonFractions"],rtol=0,atol=2e-12):
                    raise ValueError("Frozen singleton aperture did not replay")
                visits=[[compare(a,b,np) for a,b in zip(visit[0]["fits"],visit[1]["fits"],strict=True)]
                        for visit in values]
                results.append(dict(parameters=parameters,exposures=values,withinVisit=visits))

            scope={"__name__":"frozen_drizzle_sky","__file__":str(original/"verifica.py"),"profile_components":callback}
            exec(compile(raw,scope["__file__"],"exec"),scope)
            old=sys.argv
            try:
                sys.argv=[scope["__file__"],name,str(runtime),str(engine),str(root),field]
                scope["main"]()
            finally:
                sys.argv=old
            if len(results)!=4:
                raise ValueError("Reference geometry mismatch")
            summaries[field]=results
    report=dict(fields=summaries,protocolSha256=sha256(protocol.read_bytes()).hexdigest(),
                scientificClosures=0,nativeExecutions=0)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
