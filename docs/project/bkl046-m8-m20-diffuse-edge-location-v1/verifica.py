from hashlib import sha256
from math import cos, sin, radians
from pathlib import Path
from runpy import run_path
import json
import sys

base=Path(__file__).resolve().parent
source=Path(r"O:\BKL046-M8-M20-fondo-riferimento-v1\replica-da-H")
joint=Path(r"O:\BKL046-M8-M20-fondo-scala-e-bordi-v1\tutti-gli-esiti.json")
central=Path(r"O:\BKL046-M8-M20-fondo-scala-e-bordi-iniezioni-v1\tutti-gli-esiti.json")

def digest(raw):
    return sha256(raw).hexdigest()

def pinned(path,pin):
    data=path.read_bytes()
    assert digest(data)==pin,path
    return data

def main():
    assert sys.argv[1:] in ([],["--verify"])
    verify=bool(sys.argv[1:])
    p_raw=pinned(base/"protocollo.json",(base/"protocollo.sha256").read_text().strip())
    p=json.loads(p_raw.decode("utf-8-sig"))
    original=json.loads(pinned(source/"riscontro.json",p["referenceSha256"]))
    previous=json.loads(pinned(joint,p["jointSha256"]))
    archived=json.loads(pinned(central,p["centralControlsSha256"]))
    control={(r["reference"],r["target"],r["profile"]):r for r in archived["results"] if r["cohort"]=="unitControl"}
    helper=run_path(r"O:\BKL046-ACS17979-visite-riuscite-v1\verifica-carica-17979.py")
    np=helper["np"]
    deps=Path(np.__file__).parent.parent
    module=source/"riferimenti.py"
    boot,marker,_=pinned(module,original["programSha256"]).decode().partition("\ncomparisons = []\n")
    assert marker
    namespace={"__file__":str(module)}
    argv=sys.argv
    try:
        sys.argv=[str(module),str(source),str(source/"capture"),str(source/"stellar/riscontro.json"),str(deps),str(base)]
        exec(compile(boot,str(module),"exec"),namespace)
    finally:
        sys.argv=argv
    images,common,groups,design,basis,x,y,train,scores,cell=(
        namespace[key] for key in ("images","common","groups","design","basis","x","y","train","scores","cell"))
    assert len(groups)==192 and len(previous["cases"])==27
    support=[common[s] for s in groups]
    folds={"parity0":train,"parity1":~train}
    cells=np.array([(s[1].start//cell,s[0].start//cell) for s in groups])
    for name,axis,lower in (("left",0,0),("right",0,14),("top",1,0),("bottom",1,10)):
        selected=(cells[:,axis]>=lower)&(cells[:,axis]<lower+2)
        assert int(selected.sum())==(24 if axis==0 else 32)
        folds[name]=~selected

    def medians(bins):
        return np.array([np.median(v) for v in bins])

    def diagnostics(data):
        output={}
        for name,train_mask in folds.items():
            offset,plane=(scores(design,data,train_mask,count) for count in (1,3))
            passed=(plane["medianAbsoluteADU"]<=0.9*offset["medianAbsoluteADU"]
                    and plane["p90AbsoluteADU"]<=offset["p90AbsoluteADU"])
            output[name]=dict(pass_=passed,offset=offset,plane=plane)
        return output

    def fit(data,terms):
        coefficients,_,rank,_=np.linalg.lstsq(design[:,:terms],data,rcond=None)
        assert rank==terms
        return coefficients

    templates={}
    for profile in p["profiles"]:
        dx,dy=x-profile["x"],y-profile["y"]
        angle=radians(profile["degrees"])
        u=cos(angle)*dx+sin(angle)*dy
        v=-sin(angle)*dx+cos(angle)*dy
        sn=p["injectionPeakADU"]*np.exp(-0.5*((u/profile["sigmaX"])**2+(v/profile["sigmaY"])**2))
        region=(dx*dx+dy*dy)<=p["apertureRadius"]**2
        aperture=region[common]
        assert aperture.any()
        templates[profile["name"]]=dict(profile=profile,samples=sn[common],aperture=aperture,
            bins=[sn[s][ok] for s,ok in zip(groups,support,strict=True)], aperturePixels=int(aperture.sum()),
            apertureCenteredOnInjection=True)

    result=[]
    for pair in previous["cases"]:
        ref,target=pair["reference"],pair["target"]
        delta=images[target]-images[ref]
        bins=[delta[s][ok] for s,ok in zip(groups,support,strict=True)]
        baseline=medians(bins)
        original_cv=diagnostics(baseline)
        unit=pair["unit"]
        assert all(item["pass_"]==unit["edges"][edge]["pass"] for edge,item in original_cv.items() if edge in unit["edges"])
        assert all(original_cv[parity]["pass_"] for parity in ("parity0","parity1"))==unit["checkerboardPass"]
        original_fit={count:fit(baseline,count) for count in (1,3)}
        for name,temp in templates.items():
            trial=medians(d+s for d,s in zip(bins,temp["bins"],strict=True))
            signal,ap=temp["samples"],temp["aperture"]
            models={}
            for model,count in (("offset",1),("plane",3)):
                adjustment=basis[common,:count]@(original_fit[count]-fit(trial,count))
                fl=float(adjustment[ap].sum()/signal[ap].sum())
                l2=float(np.sqrt(np.sum(adjustment**2)/np.sum(signal**2)))
                passed=max(abs(fl),l2)<=p["sensitivity"]
                models[model]=dict(relativeFluxError=fl,relativeL2=l2,passed=passed)
                if "control" in temp["profile"]:
                    pinned_values=control[ref,target,temp["profile"]["control"]]["models"][model]
                    assert abs(fl-pinned_values["relativeFluxError"])<1e-10
                    assert abs(l2-pinned_values["relativeL2"])<1e-10
            new_cv=diagnostics(trial)
            result.append(dict(reference=ref,target=target,profile=name,models=models,
                originalCv={k:r["pass_"] for k,r in original_cv.items()}, injectedCv={k:r["pass_"] for k,r in new_cv.items()}))
    summary={}
    for name,temp in templates.items():
        rows=[r for r in result if r["profile"]==name]
        assert len(rows)==27
        summary[name]=dict(pairs=27,aperturePixels=temp["aperturePixels"],
            checkerPassAfter=sum(r["injectedCv"]["parity0"] and r["injectedCv"]["parity1"] for r in rows),
            allEdgesPassAfter=sum(all(r["injectedCv"][k] for k in ("left","right","top","bottom")) for r in rows),
            anyEdgePassButPlaneFails=sum(any(r["injectedCv"][k] for k in ("left","right","top","bottom")) and not r["models"]["plane"]["passed"] for r in rows),
            models={model:dict(passed=sum(r["models"][model]["passed"] for r in rows),
                medianFluxError=float(np.median([r["models"][model]["relativeFluxError"] for r in rows])),
                medianRelativeL2=float(np.median([r["models"][model]["relativeL2"] for r in rows]))) for model in ("offset","plane")})
    report=dict(protocolSha256=digest(p_raw),verifiedHistoricalCenterComparisons=108,summary=summary,trials=result,
                scientificClosures=0,nativeExecutions=0)
    raw=(json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    output=base/"riscontro.json"
    if verify:
        assert output.read_bytes()==raw
    else:
        with output.open("xb") as handle:
            handle.write(raw)
    print(json.dumps(summary))

if __name__=="__main__":
    main()
