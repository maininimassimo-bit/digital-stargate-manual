from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys


PIN={
    "vectors":"be03d95e8577283c2f09495ec56f5ee86576a6daa08eab5226e00c757f389cfd",
    "forecast":"059c9d9eee740af0d5550c9d443394990bab907544b0dc69294bda56b3549b8c",
    "catalogFit":"1670e598211ff0a4a87c217422a8f84905c62eab180f2c38cb7a7f40fcaf65aa",
    "stars":"eb36f255976fbef04ea8dd3acc20201153f20bec4dff1b3fe80c723e8d7768ae",
    "square":"94dce7c5556b8d17f81706e073b73d0999f8f01e7907733d77fd6d803a968d2b",
}


def load(path,pin):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Frozen source differs: {Path(path).name}")
    return json.loads(raw)


def main():
    directory,physical,packages=map(Path,sys.argv[1:])
    sys.path.insert(0,str(packages))
    import numpy as np

    root=physical/"BKL046-CFA-IC1805-Gaia-predicibilita-20261203"
    data=load(root/"vettori.json",PIN["vectors"])
    prior=load(root/"riscontro.json",PIN["forecast"])
    catalog=load(physical/"BKL046-CFA-IC1805-Gaia-registrazione-v1"/"riscontro.json",PIN["catalogFit"])
    stars=load(physical/"BKL046-CFA-IC1805-stelle-v1"/"riscontro.json",PIN["stars"])
    synthetic=load(physical/"BKL046-CFA-Square-errori-registrazione-20261203"/"riscontro.json",PIN["square"])
    limits=sorted({abs(float(Fraction(v))) for errors in synthetic["reconstructionOffsetErrors"].values()
                   for vector in errors for v in vector if v!="0"})
    if limits!=[.125,.25] or len(data)!=1123 or sum(r["selected"] for r in data)!=630:
        raise ValueError("Frozen supports differ")
    keys=[(r["member"],r["starOrdinal"]) for r in data]
    if keys!=[(r["member"],r["starOrdinal"]) for r in catalog["rows"]] or len(set(keys))!=len(keys):
        raise ValueError("Historical association identity differs")
    values=np.asarray([r["vectorsPx"] for r in data])
    np.testing.assert_allclose(np.linalg.norm(values,axis=-1),[r["normsPx"] for r in catalog["rows"]],rtol=0,atol=5.1e-10)
    frames=[row["member"] for row in catalog["coverage"]]
    groups={frame:[] for frame in frames}
    for i,r in enumerate(data):
        groups[r["member"]].append(i)
    tile=stars["referenceTiles"]
    xy=np.asarray(stars["referenceCoordinatesBinned"],float)
    design=np.column_stack([np.ones(len(xy)),(xy-np.median(xy,axis=0))/1024])

    def coverage(array):
        length=np.linalg.norm(array,axis=1)
        limits_axis=np.max(abs(array),axis=1)
        return dict(n=len(length),p90Px=float(np.quantile(length,.9)),withinRadialPoint30=int(np.count_nonzero(length<=.30)),
                    withinBothComponentsPoint125=int(np.count_nonzero(limits_axis<=.125)),
                    withinBothComponentsPoint25=int(np.count_nonzero(limits_axis<=.25)))

    raw={}
    for selected,label in ((False,"all"),(True,"greenAgreementSelected")):
        mask=np.asarray([r["selected"] or not selected for r in data])
        raw[label]=dict(differential=coverage(values[mask,2]),detector=coverage(values[mask,3]))

    def evaluate(selected):
        histories=defaultdict(list)
        baseline=[]
        combined=[]
        condition=[]
        for frame in frames:
            indices=[i for i in groups[frame] if data[i]["selected"] or not selected]
            persistent={key:np.median(values[previous,2],axis=0) for key,previous in histories.items()
                        if len(previous)>=8}
            for i in indices:
                star=data[i]["starOrdinal"]
                other=[j for j in indices if tile[data[j]["starOrdinal"]]!=tile[star]]
                if star not in persistent or len(other)<12:
                    continue
                truth=values[i,2]
                raw_shift=np.median(values[other,2],axis=0)
                baseline.append([truth,truth-persistent[star],truth-raw_shift,values[i,3]])
                available=[j for j in other if data[j]["starOrdinal"] in persistent]
                if len(available)<12:
                    continue
                training_stars=[data[j]["starOrdinal"] for j in available]
                x=design[training_stars]
                residual=values[available,2]-np.asarray([persistent[k] for k in training_stars])
                if np.linalg.matrix_rank(x)!=3:
                    continue
                w=np.ones(len(x))
                for _ in range(5):
                    a=np.sqrt(w)[:,None]
                    coef=np.linalg.lstsq(x*a,residual*a,rcond=None)[0]
                    e=np.linalg.norm(residual-x@coef,axis=1)
                    w=np.minimum(1,.30/np.maximum(e,1e-12))
                shift=np.median(residual,axis=0)
                fitted=design[star]@coef
                condition.append(float(np.linalg.cond(x)))
                combined.append((star,frame,[truth,truth-persistent[star],
                                             truth-persistent[star]-shift,truth-persistent[star]-fitted]))
            for i in indices:
                histories[data[i]["starOrdinal"]].append(i)
        if selected:
            historical=np.asarray(baseline)
            if len(historical)!=prior["commonEvaluation"]["pairs"]:
                raise ValueError("Previous selected comparison size differs")
            np.testing.assert_allclose(np.quantile(np.linalg.norm(historical,axis=2),.9,axis=0),
                                       prior["commonEvaluation"]["p90Px"],rtol=0,atol=1e-13)
        values_combined=np.asarray([r[2] for r in combined])
        metric_names=("uncorrected","sameStarPriorMedian","priorMedianAndOtherTileShift","priorMedianAndOtherTileAffine")
        results={name:coverage(values_combined[:,i]) for i,name in enumerate(metric_names)}
        return dict(pairs=len(combined),stars=len({r[0] for r in combined}),poses=len({r[1] for r in combined}),
                    maximumDesignCondition=max(condition),measures=results)

    report=dict(schema="BKL046_IC1805_GAIA_CROSS_TILE_CAUSAL_RESIDUAL_V1",pins=PIN,
                controlThresholdsNativePixels=limits,rawScope=raw,previousSelectedForecastReproduced=True,
                combinedComparison=dict(all=evaluate(False),greenAgreementSelected=evaluate(True)),
                fitsUseOnlyEarlierHistoryAndOtherTilesOfTargetExposure=True,
                vectorMagnitudeIsNotPhotometricError=True,nativeExecutions=0,scientificClosures=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()

