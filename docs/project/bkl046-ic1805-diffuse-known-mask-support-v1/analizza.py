from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
import sys

BOOT="92e98a722fe5e361b727891a43919ad7ba43ecac2971892382ed22d5fa4024ca"
LIMITS=(.005,.02,.05)
MINIMUM=12
MAX_CONDITION=1000


def freeze(path,obj):
    data=(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError("Replay differs")
    else:
        with path.open("xb") as out:
            out.write(data)
    return sha256(data).hexdigest()


def main():
    root,original,helper,vc,output=map(Path,sys.argv[1:])
    source=helper.read_bytes()
    if sha256(source).hexdigest()!=BOOT:
        raise ValueError("Frozen data setup differs")
    ns={"__name__":"verified_helper"}
    exec(compile(source,str(helper),"exec"),ns)
    ctx=ns["context"](original,vc)
    np=ctx["np"]
    protocol=freeze(root/"protocollo.json",dict(schema="BKL046_IC1805_WHOLE_FIELD_ORACLE_SUPPORT_V1",setup=BOOT,
        axes=["DIFFUSE_BACKGROUND/1","DIFFUSE_BACKGROUND/3"],maxSignalToPeakInBackgroundCells=LIMITS,
        minTrainingCells=MINIMUM,minHeldoutCells=MINIMUM,maxCondition=MAX_CONDITION,
        treatment="Exclude entire cells exceeding the fixed fraction of known injected peak, in both untreated and injected fits.",
        scope="Known-profile upper-bound diagnostic on fixed common support; no claim that real data supply the mask.",
        folds=list(ctx["folds"]),orientations=["forward","reverse"],ampADU=ctx["p"]["injectionPeakADU"]))
    design=ctx["design"]
    image=ctx["images"]
    pixel_basis=ctx["basis"][ctx["common"],:3]
    gram=pixel_basis.T@pixel_basis
    prepared={}
    all_masks=[]
    for name,t in ctx["templates"].items():
        amp=ctx["p"]["injectionPeakADU"]
        peak=np.array([np.max(x) for x in t["bins"]])
        proxy=pixel_basis[t["aperture"]].sum(axis=0)/t["samples"][t["aperture"]].sum()
        energy=float(t["samples"]@t["samples"])
        masks=[]
        for fraction in LIMITS:
            clean=peak<=amp*fraction
            splits=[(clean&f,clean&~f) for f in ctx["folds"].values()]
            counts=[dict(train=int(x.sum()),heldout=int(y.sum())) for x,y in splits]
            selected=design[clean,:3]
            condition=None if len(selected)<3 else float(np.linalg.cond(selected))
            state="EVALUABLE"
            if any(min(item.values())<MINIMUM for item in counts):
                state="INSUFFICIENT_SPATIAL_SUPPORT"
            elif not np.isfinite(condition) or condition>MAX_CONDITION or any(
                    np.linalg.cond(design[x,:3])>MAX_CONDITION for x,_ in splits):
                state="ILL_CONDITIONED"
            label=dict(profile=name,peakFraction=fraction,cleanCells=int(clean.sum()),foldSupport=counts,condition=condition,state=state)
            all_masks.append(label)
            masks.append((label,clean,splits))
        prepared[name]=(t,proxy,energy,masks)
    results=[]
    for pair in ctx["original"]["cases"]:
        ref,target=pair["referenceIndex"],pair["targetIndex"]
        delta=image[target]-image[ref]
        bins=[delta[s][ok] for s,ok in zip(ctx["groups"],ctx["support"],strict=True)]
        baseline=ctx["medians"](bins)
        for name,(template,proxy,energy,masks) in prepared.items():
            test_by_sign={sign:ctx["medians"](sign*b+signal for b,signal in zip(bins,template["bins"],strict=True))
                          for sign in (1,-1)} if any(r["state"]=="EVALUABLE" for r,_,_ in masks) else {}
            for policy,clean,splits in masks:
                row=dict(reference=ref,target=target,profile=name,fraction=policy["peakFraction"],state=policy["state"])
                results.append(row)
                if policy["state"]!="EVALUABLE":
                    continue
                stats={}
                for sign,label in ((1,"forward"),(-1,"reverse")):
                    injected=test_by_sign[sign]
                    models={}
                    for degree,n in (("offset",1),("plane",3)):
                        matrix=design[:,:n]
                        def fit(select,data):
                            coeff,_,rank,_=np.linalg.lstsq(matrix[select],data[select],rcond=None)
                            if rank!=n:
                                raise ValueError("Marked evaluable with nonunique fit")
                            return coeff
                        difference=fit(clean,sign*baseline)-fit(clean,injected)
                        flux=float(proxy[:n]@difference)
                        l2=sqrt(float(difference@gram[:n,:n]@difference)/energy)
                        heldout=[]
                        for train,test in splits:
                            error=np.abs(injected[test]-matrix[test]@fit(train,injected))
                            heldout.append(dict(median=float(np.median(error)),p90=float(np.quantile(error,.9))))
                        models[degree]=dict(relativeFluxError=flux,relativeL2=l2,
                                            within5Percent=max(abs(flux),l2)<=.05,cleanHeldout=heldout)
                    scores=zip(models["offset"]["cleanHeldout"],models["plane"]["cleanHeldout"],strict=True)
                    stats[label]=dict(models=models,planeWinsAllFolds=all(
                        b["median"]<=.9*a["median"] and b["p90"]<=a["p90"] for a,b in scores))
                row.update(stats)
    if len(results)!=1512:
        raise ValueError("Trial roster differs")
    grouped=defaultdict(list)
    for r in results:
        grouped[r["profile"],r["fraction"]].append(r)
    summaries=[]
    for (name,f),rows in sorted(grouped.items()):
        good=[r for r in rows if r["state"]=="EVALUABLE"]
        summaries.append(dict(profile=name,fraction=f,outcomes=dict(Counter(r["state"] for r in rows)),
            passBothDirections={m:sum(r["forward"]["models"][m]["within5Percent"] and
                                       r["reverse"]["models"][m]["within5Percent"] for r in good) for m in ("offset","plane")},
            evaluableBothDirections=len(good)))
    digest=freeze(output,dict(protocolSha256=protocol,masks=all_masks,summary=summaries,trials=results,
                              scientificClosures=0,nativeExecutions=0))
    print(digest,json.dumps([dict(profile=m["profile"],fraction=m["peakFraction"],cells=m["cleanCells"],state=m["state"])
                            for m in all_masks],sort_keys=True))
    print(json.dumps(summaries,sort_keys=True),flush=True)


if __name__=="__main__":
    main()

