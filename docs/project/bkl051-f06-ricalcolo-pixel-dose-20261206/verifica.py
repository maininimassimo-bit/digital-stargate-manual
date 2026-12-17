"""Recompute the F06 full-frame lag covariance point estimates from verified XISF bytes."""
from argparse import ArgumentParser
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).parent.parent
INTAKE=ROOT/"BKL051-F06-rilettura-originali-dose-20261206/verifica.py"
INTAKE_SHA="090dfd6078d731a3855a0e8942f58e01b616a058c425b7fe583313ad5aed2259"
ESTIMATOR=ROOT/"BKL051-F06-dark-flat-correlazioni-locali-20261206/verifica.py"
ESTIMATOR_SHA="9c0acfe25de77ba80f9cc56176a735d9f309313303e4e7e499653d6209545f92"
LAGS={"horizontal1":"0,1","horizontal2":"0,2","vertical1":"1,0"}


def load(path,pin):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=pin:
        raise ValueError(f"SOURCE_DIGEST_DIFFERS {path.name}")
    scope={"__name__":"fixed_source","__file__":str(path)}
    exec(compile(content,str(path),"exec"),scope)
    return scope


def pixels(root,row,xy,np):
    file=root/row["name"]
    needed=2*xy[0]*xy[1]
    raw=file.read_bytes()
    if sha256(raw).hexdigest()!=row["sha256"] or len(raw)<needed:
        raise ValueError("ORIGINAL_CHANGED_BEFORE_PIXEL_MEASUREMENT")
    return np.frombuffer(raw[-needed:],dtype="<u2").reshape(xy[1],xy[0])


def contains(interval,value):
    a,b=(F(x) for x in interval)
    return a<=value<=b


def recalculate(root,inventory,covariance,timing,np):
    intake=load(INTAKE,INTAKE_SHA)
    prior=intake["verify"](covariance,timing,inventory,root)
    calculate=load(ESTIMATOR,ESTIMATOR_SHA)["measurements"]
    paths={entry["sha256"]:entry for entry in inventory["originals"]}
    xy=inventory["geometry"]
    if xy[0]<3 or xy[1]<2:
        raise ValueError("ORIGINAL_PIXEL_GEOMETRY_TOO_SMALL_FOR_LAGS")
    rows=[]
    for visit,(session,times) in enumerate(zip(covariance["sessions"],timing["sessions"],strict=True),1):
        for kind,key in (("dark","darkPairs"),("flat","flatPairs")):
            for ordinal,pair in enumerate(session[key],1):
                a,b=(pixels(root,paths[ref],xy,np) for ref in pair["frames"])
                sums=[int(x.sum(dtype=np.uint64)) for x in (a,b)]
                if kind=="flat" and min(sums)<=0:
                    raise ValueError("FLAT_SUM_IS_ZERO")
                q=F(*sums) if kind=="flat" else F(1)
                observed=calculate(np,a,float(q)*b if kind=="flat" else b,LAGS.values())
                lags={name:observed["lagExcessCovarianceADU2"][lag] for name,lag in LAGS.items()}
                supplied=kind=="dark" or times["pairs"][ordinal-1]["responseAvailable"]
                agreement={}
                if supplied:
                    agreement={name:contains(pair["covarianceADU2"][name],F.from_float(c)) for name,c in lags.items()}
                    if kind=="flat":
                        agreement["scale"]=contains(pair["scaling"],q)
                rows.append({"visit":visit,"kind":kind,"ordinal":ordinal,"sourceFrameSha256":pair["frames"],
                             "pixelSumADU":sums,"normalizationScaleExact":str(q),
                             "zeroPixels":[int(np.count_nonzero(x==0)) for x in (a,b)],
                             "uint16MaxPixels":[int(np.count_nonzero(x==65535)) for x in (a,b)],
                             "varianceAfterAxisRemovalADU2":observed["pixelVarianceADU2"],
                             "lagPointCovarianceADU2":lags,"suppliedIntervalsChecked":supplied,
                             "pointInSuppliedIntervals":agreement})
    discordant=[{"visit":r["visit"],"kind":r["kind"],"ordinal":r["ordinal"],
                 "fields":[k for k,state in r["pointInSuppliedIntervals"].items() if not state]}
                for r in rows if not all(r["pointInSuppliedIntervals"].values())]
    return {"schema":"BKL051_F06_EQUAL_DURATION_LAG_DOSE_PIXEL_READBACK_V1","xisfReadbackVerifierSha256":INTAKE_SHA,
            "pixelEstimatorSourceSha256":ESTIMATOR_SHA,"originalCount":prior["originalCount"],"rows":rows,
            "suppliedPointIntervalDiscordances":discordant,
            "calculationScope":"Whole-frame x-q*y, remove additive row and column means and IID projection bias.",
            "detectorRailPixelsCountedWithoutChangingSupport":True,
            "covarianceValuesAreBinary64PointEstimates":True,
            "intervalUncertaintyQualified":False,"captureToTimestampAuthenticated":False,
            "physicalGainQualified":False,"admissionRequested":False,"scientificClosure":False}


def main():
    parser=ArgumentParser(description=__doc__)
    for argument in ("runtime","covariance","timing","inventory","originals","output"):
        parser.add_argument(argument,type=Path)
    opt=parser.parse_args()
    sys.path.insert(0,str(opt.runtime))
    import numpy as np
    raw=[x.read_bytes() for x in (opt.covariance,opt.timing,opt.inventory)]
    c,t,inv=map(json.loads,raw)
    report=recalculate(opt.originals,inv,c,t,np)
    report["inputSha256"]=dict(zip(("covariance","timing","inventory"),
                                    (sha256(r).hexdigest() for r in raw),strict=True))
    with opt.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
