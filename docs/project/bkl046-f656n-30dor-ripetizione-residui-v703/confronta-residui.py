"""Measure repetition of stellar residuals across disjoint 30 Doradus visit pairs."""
import hashlib
import json
from pathlib import Path
import sys

TRANSFER="5723b7de701886aaba316430133bc480ce94c5288aef1a7f7cf3cfde1b66cb07"
CALIBRATION="5f5638c53db0eacf93eadcbc870de2621d2876dd249167566ad7ecd51c0b1984"


def checked(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Hash mismatch: {path.name}")
    return json.loads(raw)


def arrays(report):
    rows={r["source"]:r for r in report["verificationRows"]}
    if report["testCount"]!=len(rows) or any(row["diag"]<=0 for row in rows.values()):
        raise ValueError("Invalid verification rows")
    return rows


def metrics(values):
    return dict(medianAbsolute=float(np.median(np.abs(values))),
                p90Absolute=float(np.percentile(np.abs(values),90)),
                rms=float(np.sqrt(np.mean(values**2))))


def flags(y,err,floor,mult):
    return np.abs(y)>np.hypot(err,floor)*mult


def paired(a,b):
    if (len(a),len(b))!=(51,51):
        raise ValueError("Unexpected shared-source support")
    return dict(
        signedSpearman=float(spearmanr(a,b).statistic),
        absoluteSpearman=float(spearmanr(np.abs(a),np.abs(b)).statistic),
        sameSign=int(np.sum(np.sign(a)==np.sign(b))),
        first=metrics(a),second=metrics(b),firstMinusSecond=metrics(a-b))


def repeat_flags(a,b):
    aa,bb=int(a.sum()),int(b.sum())
    observed=int(np.sum(a&b))
    return dict(firstMisses=aa,secondMisses=bb,both=observed,
                either=int(np.sum(a|b)),iidMarginalExpectation=float(aa*bb/len(a)))


def diagonal_groups(y,err):
    # Rank by the propagated per-source uncertainty, before examining exceedance.
    order=np.argsort(err,kind="stable")
    groups=[]
    for group in np.array_split(order,2):
        groups.append(dict(count=len(group),diagMedian=float(np.median(err[group])),
                           medianResidualAbs=float(np.median(np.abs(y[group]))),
                           nominalMisses=int(flags(y[group],err[group],0,1.96).sum()),
                           p90StandardizedAbs=float(np.percentile(np.abs(y[group]/err[group]),90))))
    return groups


def remove_largest(a,b):
    peak=np.maximum(np.abs(a),np.abs(b))
    keep=np.argsort(peak,kind="stable")[:-5]
    return dict(n=len(keep),signedSpearman=float(spearmanr(a[keep],b[keep]).statistic),
                absoluteSpearman=float(spearmanr(np.abs(a[keep]),np.abs(b[keep])).statistic),
                sameSign=int(np.sum(np.sign(a[keep])==np.sign(b[keep]))))


def main(root):
    external=checked(root/"BKL046-F656N-verifica-visite-30Dor-v702/riscontro.json",TRANSFER)
    calibr=checked(root/"BKL046-NGC1850-F656N-incertezza-relativa-v700/riscontro.json",CALIBRATION)
    reports=external["results"]
    names=("oct20-oct27","oct22-oct26")
    x,z=(arrays(reports[n]) for n in names)
    shared=sorted(x.keys()&z.keys())
    if len(shared)!=external["sharedVerificationSources"]:
        raise ValueError("Invalid shared-source count")
    r1,r2=(np.array([rows[s]["residual"]-reports[n]["zeroPoint"] for s in shared])
           for rows,n in zip((x,z),names,strict=True))
    e1,e2=(np.array([rows[s]["diag"] for s in shared]) for rows in (x,z))
    repeat={"nominal":repeat_flags(flags(r1,e1,0,1.96),flags(r2,e2,0,1.96))}
    for label,v in calibr["withinPair"].items():
        for key,floor,mult in (("scalar",0,v["scalarMultiplier"]),
                               ("relative",v["floorLogFlux"],v["floorMultiplier"])):
            repeat[f"{label}/{key}"]=repeat_flags(flags(r1,e1,floor,mult),flags(r2,e2,floor,mult))
    print(json.dumps(dict(schema="BKL046-30Dor-repeatability-of-residuals-v703",
                          sourceReportSha256=TRANSFER,calibrationSha256=CALIBRATION,
                          sameStars=len(shared),raw=paired(r1,r2),standardized=paired(r1/e1,r2/e2),
                          excludeFiveLargestJointRawResiduals=remove_largest(r1,r2),
                          repeatedExclusions=repeat,
                          uncertaintyHalves={n:diagonal_groups(y,e) for n,y,e in zip(names,(r1,r2),(e1,e2),strict=True)},
                          scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[2])
    import numpy as np
    from scipy.stats import spearmanr
    main(Path(sys.argv[1]))
