from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

WEIGHTS="c3d8f666b7f5593c349094309a850f74a4588ea573016bf90e32f36ac83e3f54"
SINGLE="de211142499e165ac354fe0c26bdc96bb0b5bd0a986eb287c18e079d719ab8a7"


def check(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def once(raw,old,new):
    if raw.count(old)!=1:
        raise ValueError("Pinned drizzle boundary changed")
    return raw.replace(old,new)


def projection(product, support, scale, phase, np):
    image,weight,_=product
    gy,gx=np.mgrid[-27:28,-27:28]
    x,y=(gx-phase)*scale,(gy-phase)*scale
    radius=np.hypot(x,y)
    good=support&(weight>0)&np.isfinite(image)
    annulus=(radius>=.30)&(radius<=.50)&good
    basis=np.stack([np.ones_like(x),x,y],axis=-1).reshape(-1,3)
    sky=basis[annulus.ravel()]
    if sky.shape[0]<30:
        raise ValueError("Too few sky pixels")
    finite=np.where(good,image,0).ravel()
    bias=np.linalg.lstsq(sky,finite[annulus.ravel()],rcond=None)[0]
    signal=(finite-basis@bias).reshape(x.shape)
    core=np.where((radius<=.1375)&good,np.maximum(signal,0),0)
    if core.sum()<=0:
        raise ValueError("Nonpositive core")
    center=np.array([(core*x).sum(),(core*y).sum()])/core.sum()
    pos=np.stack([x.ravel(),y.ravel()],axis=-1)
    grid=((np.arange(24)+.5)/24-.5)*scale
    dy,dx=np.meshgrid(grid,grid)
    offsets=np.stack([dx.ravel(),dy.ravel()],axis=-1)
    distance=np.sum((pos[:,None,:]+offsets[None,:,:]-center)**2,axis=-1)
    aperture=np.asarray([(distance<=r*r).mean(axis=-1)*good.ravel() for r in (.10,.25)])
    # Linear aperture sums after subtracting the least-squares sky plane.
    influence=aperture.copy()
    influence[:,annulus.ravel()]-=(aperture@basis)@np.linalg.pinv(sky)
    numerator,denominator=influence@finite
    if denominator<=0:
        raise ValueError("Nonpositive reference aperture")
    fraction=float(numerator/denominator)
    gradient=(influence[0]-fraction*influence[1])/denominator
    return fraction,gradient


def simulate(frames,coadd,product,support,parameters,draws,seed,np):
    _,scale,pixfrac,alignment,phase=parameters
    fraction,gradient=projection(product,support,scale,phase,np)
    rng=np.random.default_rng(seed)
    fluctuations=np.empty((draws,gradient.size),dtype=np.float64)
    for i in range(draws):
        frame=frames[0]
        noise=rng.standard_normal(frame["science"].shape)*frame["inputSigmaCounts"]
        test=dict(frame,science=np.where(frame["weights"]>0,noise,0).astype("float32"))
        image,weight,ctx=coadd([test],scale,pixfrac,alignment,phase,"equal")
        if not np.array_equal(ctx,product[2]):
            raise ValueError("Drizzle noise simulation changed checked context")
        fluctuations[i]=np.where(support,image,0).ravel()
    transformed=fluctuations@gradient
    full_sd=float(np.std(transformed,ddof=1))
    independent_sd=float(np.sqrt((np.var(fluctuations,axis=0,ddof=1)*gradient**2).sum()))
    if min(full_sd,independent_sd)<=0 or not np.isfinite([full_sd,independent_sd]).all():
        raise ValueError("ERR propagation produced an invalid scale")
    return {"fraction":fraction,"drizzledErrSd":full_sd,"diagonalOutputErrSd":independent_sd,
            "ratioFullToDiagonal":full_sd/independent_sd}


def main(root,runtime,engine,scratch,protocol,out):
    sys.path.insert(0,str(runtime))
    import numpy as np
    settings=json.loads(protocol.read_bytes())
    original=root/"BKL046-N11B-ACS-drizzle-copertura-DQ-20261203"
    weights=root/"BKL046-N11B-ACS-drizzle-pesi-registrazione-20261203"/"verifica-v2.py"
    previous=root/"BKL046-N11B-ACS-drizzle-singole-pose-20261203"/"riscontro.json"
    frozen=json.loads(check(previous,SINGLE))["fields"]
    wrapper={"__name__":"fixed_source","__file__":str(weights)}
    exec(compile(check(weights,WEIGHTS),str(weights),"exec"),wrapper)
    raw=wrapper["compose"](original/"verifica.py")
    raw=once(raw,'    for weight_policy in ("equal","backgroundErr","pixelErr"):',
                 '    for weight_policy in ("equal",):')
    raw=once(raw,'backgroundErr=(usable/sky_var).astype("float32"),pixelErr=real_weights.astype("float32"),',
        'inputSigmaCounts=np.where(usable,sigma,0),backgroundErr=(usable/sky_var).astype("float32"),pixelErr=real_weights.astype("float32"),')
    anchor='                        region=np.hypot((output_x-phase)*scale,(output_y-phase)*scale)<=.25'
    raw=once(raw,anchor,'                        estimate_err((band,scale,pixfrac,alignment,phase),selected,coadd,profile)\n'+anchor)
    summaries={}
    with tempfile.TemporaryDirectory(prefix="N11B-err-",dir=scratch) as name:
        for field in settings["fields"]:
            known={tuple(row["parameters"]):row for row in frozen[field]["rows"]}
            results=[]

            def callback(parameters,selected,coadd,profile):
                band,scale,pixfrac,alignment,phase=parameters
                target=settings["configuration"]
                if band not in settings["filters"] or scale!=target["scaleArcsec"] or phase!=target["phasePixels"]:
                    return
                if parameters not in known:
                    raise ValueError("Expected configuration missing")
                frames=list(selected.values())
                products=[[coadd([frame],scale,pixfrac,alignment,phase,"equal") for frame in visit] for visit in frames]
                support=np.logical_and.reduce([item[2]>0 for visit in products for item in visit])
                noise=[[simulate([frame],coadd,product,support,parameters,
                                  settings["draws"],settings["seed"]+4*i+j,np)
                        for j,(frame,product) in enumerate(zip(visit,pp,strict=True))]
                       for i,(visit,pp) in enumerate(zip(frames,products,strict=True))]
                fractions=[[row["fraction"] for row in visit] for visit in noise]
                if not np.allclose(fractions,known[parameters]["singletonFractions"],rtol=0,atol=2e-12):
                    raise ValueError("Frozen singleton aperture did not replay")
                visits=[]
                for a,b in noise:
                    observed=abs(b["fraction"]-a["fraction"])
                    s_full=np.hypot(a["drizzledErrSd"],b["drizzledErrSd"])
                    s_diag=np.hypot(a["diagonalOutputErrSd"],b["diagonalOutputErrSd"])
                    visits.append(dict(observedDifferencePp=100*observed,
                                       propagatedErrPp=100*float(s_full),
                                       independentOutputErrPp=100*float(s_diag),
                                       differenceOverConditionalErr=float(observed/s_full)))
                results.append(dict(parameters=parameters,exposures=noise,visits=visits))

            scope={"__name__":"frozen_drizzle_err","__file__":str(original/"verifica.py"),"estimate_err":callback}
            exec(compile(raw,scope["__file__"],"exec"),scope)
            old=sys.argv
            try:
                sys.argv=[scope["__file__"],name,str(runtime),str(engine),str(root),field]
                scope["main"]()
            finally:
                sys.argv=old
            if len(results)!=4:
                raise ValueError("Not all reference geometries reproduced")
            summaries[field]=results
    result=dict(fields=summaries,draws=settings["draws"],protocolSha256=sha256(protocol.read_bytes()).hexdigest(),
                nativeExecutions=0,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
