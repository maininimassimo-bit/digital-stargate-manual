import hashlib
import json
from pathlib import Path
import sys


def require(condition, label):
    if not condition:
        raise ValueError(label)


def pinned(path, expected):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == expected, path.name)
    return raw


def summary(np, observed, draws, count):
    return dict(pairs=count, observedMedianResidualDn2=float(observed),
                simulatedMedianIntervalDn2=np.quantile(draws,[.025,.50,.975]).tolist(),
                absoluteExceedanceCount=int(np.sum(np.abs(draws)>=abs(observed))),
                simulations=len(draws))


def median_model(np, rows):
    return np.median([r["observed"] for r in rows]),np.median(
        np.stack([r["draws"] for r in rows]),axis=0)


def main(root,data,model,cross,cross_local,reference,noise,local,previous,prop,ensemble,output):
    raw=(root/"protocollo.json").read_bytes()
    cfg=json.loads(raw)
    prior=pinned(ensemble/"riscontro.json", cfg["ensembleReportSha256"])
    f=ensemble/"misura.py"
    source=pinned(f,cfg["ensembleCodeSha256"]).decode()
    anchor='        group_draws[pair["group"]].append(centered)'
    require(source.count(anchor)==1,"ensemble hook")
    source=source.replace(anchor,anchor+"\n        record(pair,observed-expected,centered)")
    observations=[]
    def record(pair, observed, draws):
        observations.append(dict(group=pair["group"],year=pair["year"],baseline=pair["baseline"],
                                 comparison=pair["comparison"],observed=observed,draws=draws.copy()))
    namespace=dict(__name__="observed_ensemble",record=record)
    exec(compile(source,str(f),"exec"),namespace)
    scratch=root/(output.stem+"-ensemble")
    scratch.mkdir()
    with (scratch/"protocollo.json").open("xb") as file:
        file.write(pinned(ensemble/"protocollo.json", cfg["ensembleProtocolSha256"]))
    replay=scratch/"riscontro.json"
    namespace["main"](scratch,data,model,cross,cross_local,reference,noise,local,previous,prop,replay)
    require(replay.read_bytes()==prior,"exact simulation replay")
    import numpy as np
    keys=lambda rows: [(r["baseline"],r["comparison"],r["group"],r["year"]) for r in rows]
    require(keys(observations)==keys(json.loads(prior)["pairs"]),"same cohort")
    output_groups={}
    for group in ("lunar","control"):
        rows=[r for r in observations if r["group"]==group]
        by_year={year:[r for r in rows if r["year"]==year] for year in sorted({r["year"] for r in rows})}
        models={year:median_model(np,subset) for year,subset in by_year.items()}
        observed,draws=median_model(np,rows)
        output_groups[group]=dict(
            allPairs=summary(np,observed,draws,len(rows)),
            byYear={year:summary(np,v[0],v[1],len(by_year[year])) for year,v in models.items()},
            equalYearWeight=summary(np,np.median([v[0] for v in models.values()]),
                np.median(np.stack([v[1] for v in models.values()]),axis=0),len(rows)),
            leaveOneYearOut={year:summary(np,*median_model(np,subset),len(subset))
                for year in by_year for subset in [[r for r in rows if r["year"]!=year]]})
    overlap={}
    for year in sorted({r["year"] for r in observations}):
        rows=[[r for r in observations if r["year"]==year and r["group"]==group]
              for group in ("lunar","control")]
        if not all(rows):
            continue
        a,b=[median_model(np,subset) for subset in rows]
        overlap[year]=dict(counts={"lunar":len(rows[0]),"control":len(rows[1])},
            contrast=summary(np,a[0]-b[0],a[1]-b[1],sum(map(len,rows))))
    report=dict(schema="BKL046_M20_CONDITIONAL_NOISE_YEAR_SENSITIVITY_RESULT_V1",
                protocolSha256=hashlib.sha256(raw).hexdigest(),exactReplay=True,
                groups=output_groups,sharedYears=overlap,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")


if __name__=="__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))