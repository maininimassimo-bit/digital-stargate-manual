import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np


def require(condition, label):
    if not condition:
        raise ValueError(label)


def pinned(path, expected):
    raw=path.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==expected,path.name)
    return raw


def nonnegative(x, y, columns):
    matrix=np.column_stack([x**power for power in columns])
    scales=np.sqrt(np.sum(matrix**2,axis=0))
    require(np.all(scales>0),"nonzero design")
    scaled=matrix/scales
    best=None
    for bitmask in range(1<<len(columns)):
        active=[i for i in range(len(columns)) if bitmask&(1<<i)]
        coeff=np.zeros(len(columns))
        if active:
            found,_,rank,_=np.linalg.lstsq(scaled[:,active],y,rcond=None)
            if rank!=len(active) or np.any(found<0):
                continue
            coeff[active]=found/scales[active]
        error=float(np.sum((matrix@coeff-y)**2))
        if best is None or error<best[0]:
            best=(error,coeff)
    require(best is not None,"nonnegative least squares")
    return best[1]


def main(root,output):
    protocol_raw=(root/"protocollo.json").read_bytes()
    plan=json.loads(protocol_raw)
    source=json.loads(pinned(root/"fonti"/"tutti-gli-esiti.json",plan["detailsSha256"]))
    pinned(root/"fonti"/"riscontro.json",plan["originalReportSha256"])
    flat, dark=source["flat"],source["shortDark"]
    bands=("R","G1","G2","B")
    roster={(p,t,b) for p in range(7) for t in range(9) for b in bands}
    for rows in (flat,dark):
        require(len(rows)==252 and {(r["pair"],r["tile"],r["band"]) for r in rows}==roster
                and all(r["status"]=="MEASURED" for r in rows),"measured calibrator roster")
    check=nonnegative(np.array([1.,2.,3.,4.]),np.array([3.,8.,15.,24.]),(1,2))
    require(np.allclose(check,[2,1],rtol=0,atol=1e-10),"linear quadratic fixture")
    summary,results={},[]
    for pair in range(7):
        for tile in range(9):
            train=[r for r in flat if r["pair"]!=pair and r["tile"]!=tile]
            require(len(train)==192,"blocked training roster")
            bg={}
            for b in bands:
                same_band=[r for r in dark if r["tile"]!=tile and r["band"]==b]
                require(len(same_band)==56,"dark reference")
                bg[b]=(float(np.median([r["meanAdu"] for r in same_band])),
                       float(np.median([r["avgPixelVarianceAdu2"] for r in same_band])))
            def coordinates(rows):
                x=np.array([r["meanAdu"]-bg[r["band"]][0] for r in rows])
                y=np.array([r["avgPixelVarianceAdu2"]-bg[r["band"]][1] for r in rows])
                require(np.all(x>0) and np.all(y>0),"positive excess")
                return x,y
            a, b=coordinates(train)
            shared=nonnegative(a,b,(1,))[0]
            for band in bands:
                same_band=[r for r in train if r["band"]==band]
                require(len(same_band)==48,"training parity")
                x,y=coordinates(same_band)
                linear=nonnegative(x,y,(1,))[0]
                lin,quad=nonnegative(x,y,(1,2))
                held=next(r for r in flat if (r["pair"],r["tile"],r["band"])==(pair,tile,band))
                signal=held["meanAdu"]-bg[band][0]
                measured=held["avgPixelVarianceAdu2"]
                require(signal>0 and measured>0,"held observation")
                predicted={
                    "constantPerParity": np.median(y),
                    "linearShared": shared*signal,
                    "linearPerParity": linear*signal,
                    "linearQuadraticPerParity": lin*signal+quad*signal**2,
                }
                estimates={name:dict(predictedVarianceAdu2=float(value+bg[band][1]),
                    relativeError=float((value+bg[band][1])/measured-1)) for name,value in predicted.items()}
                results.append(dict(pair=pair,tile=tile,band=band,signalAdu=signal,darkReference=bg[band],
                    measuredVarianceAdu2=measured,trainingSignalRangeAdu=[float(x.min()),float(x.max())],
                    outsideTrainingSignal=bool(signal<x.min() or signal>x.max()),
                    fit=dict(sharedSlope=float(shared),bandSlope=float(linear),
                             bandTwoTermSlope=float(lin),bandQuadratic=float(quad)),
                    outcomes=estimates))
    require(len(results)==252,"held out roster")
    for band in ("all",*bands):
        rows=[r for r in results if band=="all" or r["band"]==band]
        models={}
        for name in plan["models"]:
            z=np.array([r["outcomes"][name]["relativeError"] for r in rows])
            models[name]=dict(medianSigned=float(np.median(z)),medianAbsolute=float(np.median(abs(z))),
                              p95Absolute=float(np.percentile(abs(z),95)),
                              withinTenPercent=int(np.sum(abs(z)<=.10)),
                              wholePairMedianAbsolute=[float(np.median([abs(r["outcomes"][name]["relativeError"])
                                 for r in rows if r["pair"]==p])) for p in range(7)])
        summary[band]=dict(heldRows=len(rows),outsideTrainingSignal=sum(r["outsideTrainingSignal"] for r in rows),
                           quadraticNonzero=sum(r["fit"]["bandQuadratic"]>0 for r in rows),models=models)
    result=dict(schema="BKL046_ASI2600MC_FLAT_VARIANCE_TRANSFER_RESULT_V1",
        protocolSha256=hashlib.sha256(protocol_raw).hexdigest(),heldWholePairs=7,holdoutRows=results,
        summary=summary,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))