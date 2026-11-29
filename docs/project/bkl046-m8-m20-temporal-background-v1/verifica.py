from collections import defaultdict
from datetime import datetime
from hashlib import sha256
import json
from math import cos, radians, sin
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
source=Path(r"O:\BKL046-M8-M20-fondo-riferimento-v1\replica-da-H")
ingress=source
profiles_path=Path(r"O:\BKL046-M8-M20-fondo-posizione-v1\protocollo.json")

def hash_bytes(data):
    return sha256(data).hexdigest()

def checked(path,pin):
    raw=path.read_bytes()
    assert hash_bytes(raw)==pin,path
    return raw

def main():
    assert sys.argv[1:] in ([],["--verify"])
    verify=bool(sys.argv[1:])

    raw=checked(base/"protocollo.json",(base/"protocollo.sha256").read_text().strip())
    protocol=json.loads(raw.decode("utf-8-sig"))
    history=json.loads(checked(source/"riscontro.json",protocol["referenceSha256"]))
    profile_plan=json.loads(checked(profiles_path,protocol["profileProtocolSha256"]).decode("utf-8-sig"))
    helper=run_path(r"O:\BKL046-ACS17979-visite-riuscite-v1\verifica-carica-17979.py")
    np=helper["np"]
    module=source/"riferimenti.py"
    boot,marker,_=checked(module,history["programSha256"]).decode().partition("\ncomparisons = []\n")
    assert marker
    data={"__file__":str(module)}
    argv=sys.argv
    try:
        sys.argv=[str(module),str(source),str(ingress/"capture"),str(ingress/"stellar/riscontro.json"),
                  str(Path(np.__file__).parent.parent),str(base)]
        exec(compile(boot,str(module),"exec"),data)
    finally:
        sys.argv=argv
    images,common,groups,design,basis,x,y,train,scores,cell,lights=(
        data[k] for k in ("images","common","groups","design","basis","x","y","train","scores","cell","lights"))
    assert len(images)==12 and len(groups)==192 and len(history["cases"])==27
    clock={idx:datetime.fromisoformat(lights[idx]["dateObs"]) for idx in images}
    order=sorted(clock,key=clock.get)
    assert order==sorted(images) and len(set(clock.values()))==len(images)
    support=[common[s] for s in groups]
    cells=np.array([(s[1].start//cell,s[0].start//cell) for s in groups])
    folds={"all":np.ones(len(groups),dtype=bool),"parity0":train,"parity1":~train}
    for name,axis,index in (("left",0,0),("right",0,14),("top",1,0),("bottom",1,10)):
        folds[name]=(cells[:,axis]>=index)&(cells[:,axis]<index+2)
    assert sum(folds["left"])==24 and sum(folds["top"])==32
    design_pixels=basis[common,:3]
    templates={}
    for profile in profile_plan["profiles"]:
        dx,dy=x-profile["x"],y-profile["y"]
        angle=radians(profile["degrees"])
        u=cos(angle)*dx+sin(angle)*dy
        v=-sin(angle)*dx+cos(angle)*dy
        model=profile_plan["injectionPeakADU"]*np.exp(-0.5*((u/profile["sigmaX"])**2+(v/profile["sigmaY"])**2))
        ap=((dx*dx+dy*dy)<=profile_plan["apertureRadius"]**2)[common]
        templates[profile["name"]]=(model[common],ap)

    def sampled(ref,target):
        delta=images[target]-images[ref]
        med=np.array([np.median(delta[s][valid]) for s,valid in zip(groups,support,strict=True)])
        return delta,med

    def fit(med):
        result={}
        for label,count in (("offset",1),("plane",3)):
            coeff,_,rank,_=np.linalg.lstsq(design[:,:count],med,rcond=None)
            assert rank==count
            padded=np.zeros(3)
            padded[:count]=coeff
            result[label]=padded
        return result

    fits_by_pair={}
    for ref in history["references"]:
        for idx in images:
            if idx!=ref:
                _,med=sampled(ref,idx)
                fits_by_pair[ref,idx]=fit(med)

    def residual(med,coefficients):
        result={}
        for name,mask in folds.items():
            measures={}
            for label,coeff in coefficients.items():
                err=np.abs(med[mask]-design[mask]@coeff)
                measures[label]=dict(median=float(np.median(err)),p90=float(np.quantile(err,.9)))
            a,b=measures["offset"],measures["plane"]
            result[name]=dict(measures,passed=b["median"]<=0.9*a["median"] and b["p90"]<=a["p90"])
        return result

    outcomes=[]
    for case in history["cases"]:
        ref,target=case["referenceIndex"],case["targetIndex"]
        delta,med=sampled(ref,target)
        for i,fold in enumerate(case["folds"]):
            for name,count in (("offset",1),("plane",3)):
                observed=scores(design,med,train if i==0 else ~train,count)
                assert all(abs(value-fold[name][metric])<1e-10 for metric,value in observed.items())
        first=[i for i in order if i!=ref and clock[i]<clock[target]]
        last=[i for i in order if i!=ref and clock[i]>clock[target]]
        identity=dict(reference=ref,target=target)
        if not first or not last:
            outcomes.append(dict(identity,status="NO_BRACKET"))
            continue
        left,right=first[-1],last[0]
        span=(clock[right]-clock[left]).total_seconds()
        alpha=(clock[target]-clock[left]).total_seconds()/span
        assert 0<alpha<1 and len({left,right,target,ref})==4
        forecast={label:(1-alpha)*coef+alpha*fits_by_pair[ref,right][label]
                  for label,coef in fits_by_pair[ref,left].items()}
        predicted=residual(med,forecast)
        direct=residual(med,fits_by_pair[ref,target])
        signal_replay={}
        for label,coef in forecast.items():
            model=design_pixels@coef
            control=delta[common]-model
            cases={}
            for name,(signal,ap) in templates.items():
                corrected=(delta[common]+signal)-model
                errors=corrected-control-signal
                fl=float(errors[ap].sum()/signal[ap].sum())
                l2=float(np.sqrt(np.sum(errors*errors)/np.sum(signal*signal)))
                cases[name]=dict(relativeFluxError=fl,relativeL2=l2,passed=max(abs(fl),l2)<=0.05)
            signal_replay[label]=cases
        outcomes.append(dict(identity,status="BRACKETED",earlier=left,later=right,spanSeconds=span,laterWeight=alpha,
                             forecast=predicted,directFitDiagnostic=direct,synthetic=signal_replay))
    ready=[r for r in outcomes if r["status"]=="BRACKETED"]
    assert len(outcomes)==27 and len(ready)>0
    synthetic=[v for row in ready for model in row["synthetic"].values() for v in model.values()]
    summary=dict(candidatePairs=len(outcomes),bracketed=len(ready),abstained=len(outcomes)-len(ready),
        forecastJointPass=sum(all(item["passed"] for name,item in row["forecast"].items() if name!="all") for row in ready),
        forecastWholePass=sum(row["forecast"]["all"]["passed"] for row in ready),
        directJointPassOnSamePairs=sum(all(item["passed"] for name,item in row["directFitDiagnostic"].items() if name!="all") for row in ready),
        forecastMedianResidual={name:float(np.median([row["forecast"]["all"][name]["median"] for row in ready]))
                                for name in ("offset","plane")},
        syntheticChecks=len(synthetic),syntheticPasses=sum(r["passed"] for r in synthetic),
        maxSyntheticRelativeL2=max(r["relativeL2"] for r in synthetic))
    comparison=json.loads(checked(Path(r"O:\BKL046-IC1805-fondo-interpolato-v1\sintesi.json"),protocol["ic1805TransferSha256"]))["summary"]
    report=dict(otherField= dict(field="IC1805",summary=comparison),protocolSha256=hash_bytes(raw),sourcePairsChecked=27,summary=summary,trials=outcomes,
                scientificClosures=0,nativeExecutions=0)
    payload=(json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    out=base/"riscontro.json"
    if verify:
        assert out.read_bytes()==payload
    else:
        with out.open("xb") as file:
            file.write(payload)
    print(json.dumps(summary))

if __name__=="__main__":
    main()
