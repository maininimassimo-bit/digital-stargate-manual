"""Measure signal preservation with a frozen external MDW mask."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


def read(path, expected):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==expected,path
    return raw


def load(path, expected):
    scope={"__name__":"verified_helper"}
    exec(compile(read(path,expected),str(path),"exec"),scope)
    return scope


def fit(np,design,data,mask):
    coef,_,rank,_=np.linalg.lstsq(design[mask],data[mask],rcond=None)
    assert rank==design.shape[1]
    return coef


def main():
    root,volume,runtime,output=map(Path,sys.argv[1:])
    pp=root/"protocollo.json"
    p=json.loads(pp.read_bytes())
    external=volume/"BKL046-IC1805-MDW-referencia-v1"
    mdw=json.loads(read(external/"riepilogo.json",p["mdwReport"]))
    settings=json.loads(read(external/"protocollo.json",p["mdwProtocol"]))
    assert settings["upperFraction"]==p["exclusionFraction"]
    helper=load(volume/"BKL046-IC1805-maschera-ausiliaria-v1/misura.py",p["measureHelper"])
    setup=load(volume/"BKL046-IC1805-fondo-supporto-maschera-v1/setup-inversione.py",p["setup"])
    ctx=setup["context"](volume/"BKL046-IC1805-fondo-posizione-v1",runtime)
    np=ctx["np"]
    assert np.__version__=="2.3.5"
    assert ctx["p"]["injectionPeakADU"]==p["sciencePeakADU"]
    index=np.array([int(cell["index"]) for cell in mdw["cells"]])
    assert len(index)==len(set(index))==178
    x,y=np.asarray([(g[1].start//ctx["cell"],g[0].start//ctx["cell"]) for g in ctx["groups"]]).T
    assert len(x)==192 and np.array_equal(np.arange(192),16*y+x)
    values=np.array([c["unfilledJy"] for c in mdw["cells"]])
    order=np.lexsort((index,-values))
    excluded=index[order[:int(np.ceil(len(index)*p["exclusionFraction"]))]]
    coverage=np.zeros(192,dtype=bool)
    coverage[index]=True
    tracer=coverage.copy()
    tracer[excluded]=False
    assert int(tracer.sum())==mdw["masks"]["unfilledJy"]["free"]==133

    design=ctx["design"][:,:3]
    basis=ctx["basis"][ctx["common"],:3]
    gram=basis.T@basis
    partitions=ctx["folds"]
    assert p["minCellsPerSide"]==12
    opts=dict(minCellsPerSplitSide=12,maxCondition=p["maxCondition"])
    assert helper["support"](np,coverage,partitions,design,opts)
    assert helper["support"](np,tracer,partitions,design,opts)
    injection=ctx["p"]["injectionPeakADU"]
    methods={}
    for name,t in ctx["templates"].items():
        contaminated=np.asarray([np.max(s) for s in t["bins"]])>=p["oracleFraction"]*injection
        oracle=coverage&~contaminated
        methods[name] = dict(template=t,contaminated=contaminated,
            masks={"coverageOnly":coverage,"mdwFixed":tracer,"oracleDiagnostic":oracle},
            counts={mode:int(mask.sum()) for mode,mask in (
                ("coverageOnly",coverage),("mdwFixed",tracer),("oracleDiagnostic",oracle))},
            coveredContaminated=int((coverage&contaminated).sum()),
            retainedContaminated=int((tracer&contaminated).sum()))
    pairs=sorted({(r["referenceIndex"],r["targetIndex"]) for r in ctx["original"]["cases"]})
    trials=[]
    for a,b in pairs:
        delta=ctx["images"][b]-ctx["images"][a]
        data=[delta[g][ok] for g,ok in zip(ctx["groups"],ctx["support"],strict=True)]
        before=ctx["medians"](data)
        for name,model in methods.items():
            t=model["template"]
            inject=ctx["medians"](v+s for v,s in zip(data,t["bins"],strict=True))
            ap=t["aperture"]
            sample=t["samples"]
            flux=basis[ap].sum(axis=0)/sample[ap].sum()
            energy=float(sample@sample)
            measures={}
            for mode,mask in model["masks"].items():
                if not helper["support"](np,mask,partitions,design,opts):
                    measures[mode]=dict(state="LOW_SPATIAL_SUPPORT")
                    continue
                probe={}
                for key,n in (("offset",1),("plane",3)):
                    xmat=design[:,:n]
                    displacement=fit(np,xmat,before,mask)-fit(np,xmat,inject,mask)
                    probe[key]=helper["metric"](np,displacement,flux,gram,energy,p["jointTolerance"])
                measures[mode]=dict(state="MEASURED",models=probe)
            trials.append(dict(science=[a,b],profile=name,measures=measures))

    summary={}
    for name,data in methods.items():
        rows=[row["measures"] for row in trials if row["profile"]==name]
        stats={}
        for mode in data["masks"]:
            outcomes=[r[mode] for r in rows]
            measured=[r["models"] for r in outcomes if r["state"]=="MEASURED"]
            stats[mode]=dict(counts=dict(Counter(r["state"] for r in outcomes)),
                byMethod={key:dict(jointPass=sum(r[key]["passed"] for r in measured),
                                   medianFluxError=float(np.median([r[key]["relativeFluxError"] for r in measured])),
                                   medianL2=float(np.median([r[key]["relativeL2"] for r in measured])))
                          for key in ("offset","plane")} if measured else {})
        summary[name]=dict(cells=data["counts"],coveredContaminated=data["coveredContaminated"],
                           retainedContaminatedByMDW=data["retainedContaminated"],modes=stats)
    assert len(trials)==504
    report=dict(schema=p["schema"],protocolSha256=sha256(pp.read_bytes()).hexdigest(),
                summary=summary,trials=trials,masks={"coveredCells":178,"selectedCells":133},
                independentOpticalFieldsForScience=1,scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as handle:
        json.dump(report,handle,sort_keys=True,indent=2,allow_nan=False)
        handle.write("\n")


if __name__=="__main__":
    main()
