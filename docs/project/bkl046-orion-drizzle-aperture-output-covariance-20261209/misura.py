"""Compare aperture uncertainty with and without resampled output covariance."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory

transfer,parent,matched,archive,runtime,engine,scipy,output=map(Path,sys.argv[1:])
pins={
    "misura.py":"7d98dd71e8db298df2a77f240ce01ebdefbbe151d9e8d304044ebc7192b73bbc",
    "riscontro.json":"ed865b0db53b9bbc3502d0c11a3c02d6a7e300b108f7aed66230d488de2fea75",
}
N=256
RADII=(.10,.25)
PIXFRACS=(.7,1.)
coefficients={}
results=[]
exclusions=[]


def read(name):
    raw=(transfer/name).read_bytes()
    if sha256(raw).hexdigest()!=pins[name]:
        raise ValueError(f"Pin differs: {name}")
    return raw


def exact(source,token,value):
    if source.count(token)!=1:
        raise ValueError(f"Different aperture instrumentation boundary: {token}")
    return source.replace(token,value)


def area_weights(np,scale,shape):
    if scale not in coefficients:
        yy,xx=np.indices(shape)
        yy=(yy-(shape[0]-1)/2)*scale
        xx=(xx-(shape[1]-1)/2)*scale
        offset=((np.arange(32)+.5)/32-.5)*scale
        dy,dx=np.meshgrid(offset,offset)
        r2=(xx[...,None]+dx.ravel())**2+(yy[...,None]+dy.ravel())**2
        coefficients[scale]={r:scale**2*(r2<=r*r).mean(axis=-1) for r in RADII}
    return coefficients[scale]


def compute(np,source,visit,pair,scale,ring,all_support,design,selected,coadd):
    common=all_support[.7]&all_support[1.]
    background=ring&common
    weights=area_weights(np,scale,common.shape)
    eligible={}
    for radius,weight in weights.items():
        aperture=weight>0
        if not common[aperture].all():
            exclusions.append(dict(source=source,visit=visit,radius=radius,scaleArcsec=scale,
                                   reason="MISSING_SHARED_APERTURE_SUPPORT"))
            continue
        eligible[radius]=weight
    if not eligible:
        return
    support=background|np.logical_or.reduce([w>0 for w in eligible.values()])
    X=design[background]
    if np.linalg.matrix_rank(X)!=3:
        raise ValueError("Shared annulus cannot support a plane")
    projection=np.linalg.pinv(X)
    linear=[]
    for radius,weight in eligible.items():
        row=weight.copy()
        aggregate=weight.ravel()@design.reshape(-1,3)
        row[background]-=aggregate@projection
        selected_weights=row[support]
        terms=design[support]
        tolerance=128*np.finfo(float).eps*(np.abs(selected_weights)@np.abs(terms))
        if np.any(np.abs(selected_weights@terms)>tolerance):
            raise ValueError("Aperture contrast failed the plane-null control")
        linear.append(selected_weights)
    c=np.array(linear)
    seed=int.from_bytes(sha256(("/".join((source,visit))+"/orion-aperture-v1").encode()).digest()[:8],"big")
    rng=np.random.Generator(np.random.PCG64(seed))
    simulated=np.empty((2,N,int(support.sum())))
    for trial in range(N):
        blank=[dict(frame,science=(frame["noiseElectrons"]*rng.standard_normal(frame["science"].shape)).astype("float32"))
               for frame in selected]
        for j,pixfrac in enumerate(PIXFRACS):
            views=[coadd([frame],scale,pixfrac,"gaia",0.) for frame in blank]
            if not all(((weight>0)&np.isfinite(img))[support].all() for img,weight in views):
                raise ValueError("Synthetic supported pixel was lost")
            simulated[j,trial]=views[0][0][support].astype(float)-views[1][0][support].astype(float)
    for j,pixfrac in enumerate(PIXFRACS):
        series=simulated[j]
        for row,radius in zip(c,eligible,strict=True):
            def metric(draws):
                independent=float(np.sqrt((row*row)@np.var(draws,axis=0,ddof=1)))
                full=float(np.std(draws@row,ddof=1))
                if min(independent,full)<=0:
                    raise ValueError("Nonpositive uncertainty")
                return dict(full=full,diagonal=independent,ratio=full/independent)
            results.append(dict(source=source,visit=visit,pair=pair,scaleArcsec=scale,radius=radius,pixfrac=pixfrac,
                supportPixels=int(support.sum()),annulusPixels=int(background.sum()),seed=seed,
                estimates=metric(series),splitRatios=[metric(part)["ratio"] for part in np.split(series,2)]))


previous_code=read("misura.py").decode()
previous_code=exact(previous_code,'science=frame["data"].astype("float32"),exposure=frame["exposure"],',
                    'science=frame["data"].astype("float32"),exposure=frame["exposure"],noiseElectrons=frame["sigma"],')
previous_code=exact(previous_code,'            both={}','            both={}\n            all_support={}')
needle='                common=ring&np.logical_and.reduce([(weight>0)&np.isfinite(img) for img,weight in out])'
previous_code=exact(previous_code,needle,
    '                all_support[pixfrac]=np.logical_and.reduce([(weight>0)&np.isfinite(img) for img,weight in out])\n'
    '                common=ring&all_support[pixfrac]')
needle='            for pixfrac, (available,difference) in both.items():'
previous_code=exact(previous_code,needle,
    '            compute(np,source_id,visit,list(pair),scale,ring,all_support,design,selected,coadd)\n'+needle)
args=sys.argv
with TemporaryDirectory(dir=output.parent) as temp:
    replay=Path(temp)/"replay.json"
    try:
        sys.argv=[str(transfer/"misura.py"),*(str(value) for value in (parent,matched,archive,runtime,engine,scipy,replay))]
        exec(compile(previous_code,str(transfer/"misura.py"),"exec"),
             {"__file__":str(transfer/"misura.py"),"compute":compute})
    finally:
        sys.argv=args
    if replay.read_bytes()!=read("riscontro.json"):
        raise ValueError("Prior Orion comparison did not reproduce byte for byte")
if len(results)+len(exclusions)*2!=176 or len({tuple(row["pair"]) for row in results})!=2:
    raise ValueError("Unexpected Orion photometry roster")
summary={}
for visit in ("150s","509s"):
    for scale in (.025,.05):
        for radius in RADII:
            for pixfrac in PIXFRACS:
                group=[row for row in results if (row["visit"],row["scaleArcsec"],row["radius"],row["pixfrac"])==
                       (visit,scale,radius,pixfrac)]
                ratios=[x["estimates"]["ratio"] for x in group]
                split=[abs(a-b) for x in group for a,b in (x["splitRatios"],)]
                summary[f"{visit}/{scale}/{radius}/{pixfrac}"]=dict(n=len(group),
                    minimum=min(ratios),medianRatio=median(ratios),maximum=max(ratios),
                    maxHalfDifference=max(split),numberAboveOne=sum(x>1. for x in ratios))
report=dict(schema="BKL046_ORION_DRIZZLE_APERTURE_OUTPUT_COVARIANCE_V1",pins=pins,
            priorByteReproduced=True,uniqueExposurePairs=2,simulationsPerContext=N,summary=summary,
            cases=results,excluded=exclusions,zeroPlaneResponseChecked=True,inputErrIndependent=True,
            physicalDetectorCalibrated=False,nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as writer:
    json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")