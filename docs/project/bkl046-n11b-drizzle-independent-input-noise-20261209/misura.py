"""Compare real residual correlation with a frozen independent-input drizzle model."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory

previous, matched, baseline, plan, runtime, engine, archive, output = map(Path,sys.argv[1:])
pins={
    "driver": "2a7ba61afd147680de5fa279e8913d45914510f6fde8d3b95de62d0fab61ca9b",
    "fullReplay": "0afc0e2ecad48a2d6d843ba3c5e61644f33d56d572cd803b331088bac78f38d2",
    "matched": "1361925d1318dd2f4645333e2803f383a819355f37aef61a8a93a1fd50edd36d",
}
REPS=128
PIXFRACS=(.7,1.)
LAGS=(.05,.10)


def read(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pins[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw


target=json.loads(read(matched/"riscontro.json","matched"))
observed={(r["source"],r["filter"],r["visit"],r["scaleArcsec"]):r for r in target["rows"]}
results=[]


def compare(np, source_id, band, selected, scale, xx, yy, ring, design, coadd):
    for visit, frames in selected.items():
        control=observed[(source_id,band,visit,scale)]
        pair=[frame["meta"]["name"] for frame in frames]
        if control["pair"]!=pair:
            raise ValueError("Frozen exposure pair differs")
        mask=[]
        for pixfrac in PIXFRACS:
            products=[coadd([frame],scale,pixfrac,"gaia",0.) for frame in frames]
            mask.extend((ctx==1)&np.isfinite(img) for img,_,ctx in products)
        support=ring&np.logical_and.reduce(mask)
        if (int(support.sum())!=control["sharedPixels"]
                or sha256(np.packbits(support).tobytes()).hexdigest()!=control["sharedSupportSha256"]):
            raise ValueError("Frozen support differs")
        design_matrix=design[support]
        pinv=np.linalg.pinv(design_matrix)
        neighbor={}
        roi=np.full(support.shape,-1,dtype=int)
        roi[support]=np.arange(support.sum())
        for lag in LAGS:
            stride=round(lag/scale)
            x=(np.s_[:,:-stride],np.s_[:,stride:])
            y=(np.s_[:-stride,:],np.s_[stride:,:])
            for axis,(left,right) in (("x",x),("y",y)):
                valid=support[left]&support[right]
                name=f"{lag}/{axis}"
                if int(valid.sum())!=control["lags"][name]["count"]:
                    raise ValueError("Frozen pair support differs")
                neighbor[name]=(roi[left][valid],roi[right][valid])
        seed=int.from_bytes(sha256(("/".join((source_id,band,visit))+"/N11B-white-v1").encode()).digest()[:8],"big")
        rng=np.random.Generator(np.random.PCG64(seed))
        simulated={key:np.empty((2,REPS)) for key in neighbor}
        for rep in range(REPS):
            blank=[]
            for frame in frames:
                unit_rate=rng.standard_normal(frame["science"].shape)
                counts=(frame["exposure"]*unit_rate).astype("float32")
                blank.append(dict(frame,science=counts))
            for idx,pixfrac in enumerate(PIXFRACS):
                proj=[coadd([frame],scale,pixfrac,"gaia",0.) for frame in blank]
                if not all(((ctx==1)&np.isfinite(img))[support].all() for img,_,ctx in proj):
                    raise ValueError("Simulated support was lost")
                diff=proj[0][0][support].astype(float)-proj[1][0][support].astype(float)
                diff-=design_matrix@(pinv@diff)
                for key,(a,b) in neighbor.items():
                    simulated[key][idx,rep]=np.corrcoef(diff[a],diff[b])[0,1]
        lags={}
        for key, values in simulated.items():
            delta=values[1]-values[0]
            actual=control["lags"][key]["pearsonDelta"]
            lo,mid,hi=(float(x) for x in np.quantile(delta,[.05,.50,.95]))
            lags[key]=dict(observedDelta=actual,p05=lo,median=mid,p95=hi,
                           observedWithin=lo<=actual<=hi,
                           drawDeltas=[float(x) for x in delta])
        results.append(dict(source=source_id,filter=band,visit=visit,pair=pair,scaleArcsec=scale,
                            seed=seed,sharedPixels=int(support.sum()),lags=lags))


source=read(previous/"misura.py","driver").decode()
needle='    design=np.stack([np.ones_like(xx),xx,yy],axis=-1)'
if source.count(needle)!=1:
    raise ValueError("Frozen annulus boundary differs")
hook='\n    if pixfrac==.7:\n        compare(np,source_id,band,selected,scale,xx,yy,ring,design,coadd)'
args=sys.argv
with TemporaryDirectory(dir=output.parent) as temp:
    replay=Path(temp)/"replay.json"
    try:
        sys.argv=[str(previous/"misura.py"),*(str(value) for value in (baseline,plan,runtime,engine,archive,replay))]
        exec(compile(source.replace(needle,needle+hook),str(previous/"misura.py"),"exec"),
             {"__file__":str(previous/"misura.py"),"compare":compare})
    finally:
        sys.argv=args
    if replay.read_bytes()!=read(previous/"riscontro.json","fullReplay"):
        raise ValueError("Earlier report failed byte replay")
if len(results)!=len(observed) or len(results)!=24:
    raise ValueError("Frozen roster differs")

summary={}
for scale in (.025,.05):
    for name in sorted(results[0]["lags"]):
        items=[row["lags"][name] for row in results if row["scaleArcsec"]==scale]
        summary[f"{scale}/{name}"]=dict(n=len(items),
            observedWithin=sum(x["observedWithin"] for x in items),
            observedMedian=median(x["observedDelta"] for x in items),
            simulatedMedianOfMedians=median(x["median"] for x in items))
report=dict(schema="BKL046_N11B_DRIZZLE_INDEPENDENT_INPUT_NOISE_V1",pins=pins,
            simulationsPerContext=REPS,uniqueExposurePairs=4,cases=results,summary=summary,
            inputNoiseModel="independent unit Gaussian in rate before drizzle, constant variance",
            matchesObservedMask=True,priorByteReproduced=True,physicalDetectorModel=False,
            nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as writer:
    json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")