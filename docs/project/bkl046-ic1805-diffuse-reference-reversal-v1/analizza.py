from collections import Counter
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
import sys

SOURCE="2224d5a1a962a4b8a3f30e5a061bc055d8487e69d3da0b43766f820893a0ed9e"
REPORT="a9c0a3cb67128c185dc78fb1b213f97e35db5f555fbe78eee084e2741067e016"


def checked(path,expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Archived input changed: {path}")
    return raw


def freeze(path,value):
    data=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError("Replay differs")
    else:
        with path.open("xb") as out:
            out.write(data)
    return sha256(data).hexdigest()


def context(previous,vc):
    source=previous/"verifica.py"
    raw=checked(source,SOURCE).decode()
    prep,marker,_=raw.partition("    result=[]\n")
    if not marker:
        raise ValueError("Archived setup differs")
    context={}
    args=sys.argv
    try:
        sys.argv=[str(source),str(vc),"--verify"]
        context={"__file__":str(source)}
        exec(compile(prep+"    return locals()\n",str(source),"exec"),context)
        return context["main"]()
    finally:
        sys.argv=args


def main():
    root,previous,vc,output=map(Path,sys.argv[1:])
    historical=json.loads(checked(previous/"riscontro.json",REPORT))
    p=freeze(root/"protocollo.json",dict(schema="BKL046_IC1805_REFERENCE_TARGET_REVERSAL_V1",
        source=SOURCE,originalReport=REPORT,axes=["DIFFUSE_BACKGROUND/1","DIFFUSE_BACKGROUND/3"],
        scope="Same unit-scale aligned pairs, common support and seven frozen 2 ADU synthetic profiles.",
        treatment="Reverse the observed aligned difference but inject the same positive profile. Retain all outcomes.",
        reference="Replay original 504 results and their six blocked validation folds before scoring the reverse direction."))
    q=context(previous,vc)
    np=q["np"]
    mask=q["common"]
    groups=q["groups"]
    support=q["support"]
    fit=q["fit"]
    medians=q["medians"]
    diagnostics=q["diagnostics"]
    image=q["images"]
    previous_rows={(r["reference"],r["target"],r["profile"]):r for r in historical["trials"]}
    templates={}
    design=q["basis"][mask,:3]
    gram=design.T@design
    for name,temp in q["templates"].items():
        samples=temp["samples"]
        ap=temp["aperture"]
        templates[name]=(temp["bins"],design[ap].sum(axis=0)/samples[ap].sum(),float(samples@samples))
    result=[]
    for pair in q["original"]["cases"]:
        ref,target=pair["referenceIndex"],pair["targetIndex"]
        delta=image[target]-image[ref]
        bins=[delta[g][ok] for g,ok in zip(groups,support,strict=True)]
        baseline=medians(bins)
        base={n:fit(baseline,n) for n in (1,3)}
        base_folds={key:v["pass_"] for key,v in diagnostics(baseline).items()}
        if base_folds!={key:v["pass_"] for key,v in diagnostics(-baseline).items()}:
            raise ValueError("Uninjected residual magnitude must be sign-invariant")
        for name,(signal,aperture,energy) in templates.items():
            row=previous_rows[ref,target,name]
            if row["originalCv"]!=base_folds:
                raise ValueError("Historical unperturbed folds differ")
            data={}
            for sign,label in ((1,"forward"),(-1,"reverse")):
                test=medians(sign*v+w for v,w in zip(bins,signal,strict=True))
                stats={}
                for n,model in ((1,"offset"),(3,"plane")):
                    coeff=sign*base[n]-fit(test,n)
                    flux=float(aperture[:n]@coeff)
                    l2=sqrt(float(coeff@gram[:n,:n]@coeff)/energy)
                    stats[model]=dict(relativeFluxError=flux,relativeL2=l2,
                                      passed=max(abs(flux),l2)<=q["p"]["sensitivity"])
                flags={key:v["pass_"] for key,v in diagnostics(test).items()}
                if sign==1:
                    if flags!=row["injectedCv"] or any(
                        abs(stats[model][metric]-row["models"][model][metric])>1e-9
                        for model in stats for metric in ("relativeFluxError","relativeL2")):
                        raise ValueError("Original positive profile failed to replay")
                data[label]=dict(models=stats,folds=flags,joint=all(flags.values()))
            result.append(dict(reference=ref,target=target,profile=name,**data))
    if len(result)!=504 or len(previous_rows)!=504:
        raise ValueError("Historical trial roster differs")
    slices={}
    for name in templates:
        rows=[r for r in result if r["profile"]==name]
        slices[name]=dict(cases=len(rows),maxPlaneFluxAsymmetry=max(
            abs(x["forward"]["models"]["plane"]["relativeFluxError"]-x["reverse"]["models"]["plane"]["relativeFluxError"]) for x in rows),
            jointTransitions=dict(Counter(f"{int(r['forward']['joint'])}->{int(r['reverse']['joint'])}" for r in rows)))
    summary=dict(cases=len(result),forwardJointPass=sum(r["forward"]["joint"] for r in result),
                 reverseJointPass=sum(r["reverse"]["joint"] for r in result),
                 jointTransitions=dict(Counter(f"{int(r['forward']['joint'])}->{int(r['reverse']['joint'])}" for r in result)),
                 signalPasses={direction:{model:sum(r[direction]["models"][model]["passed"] for r in result)
                                          for model in ("offset","plane")} for direction in ("forward","reverse")},
                 profiles=slices)
    digest=freeze(output,dict(protocolSha256=p,summary=summary,trials=result,scientificClosures=0,nativeExecutions=0))
    print(digest,json.dumps(summary,sort_keys=True),flush=True)


if __name__=="__main__":
    main()

