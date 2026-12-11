from hashlib import file_digest
import json,sys
from pathlib import Path
import numpy as np

root=Path(sys.argv[1])
files={
    "empirical":"BKL046-Orion-Drizzle-Pixfrac-Supporto-Identico-20261209",
    "simulated":"BKL046-Orion-Drizzle-Covarianza-Aperture-20261209",
    "linear":"BKL046-Orion-Drizzle-Covarianza-Lineare-20261209",
}
reports={}
pins={}
for key,leaf in files.items():
    p=root/leaf/"riscontro.json"
    reports[key]=json.loads(p.read_bytes())
    with p.open("rb") as stream:
        pins[key]=file_digest(stream,"sha256").hexdigest()
emp={(r["visit"],r["source"],r["scaleArcsec"]):r for r in reports["empirical"]["results"]}
assert len(emp)==44 and reports["simulated"]["uniqueExposurePairs"]==2
def grouping(row):
    return row["visit"],row["source"],row["scaleArcsec"]
cases=reports["simulated"]["cases"]
assert len(cases)==176 and len({(*grouping(r),r["radius"],r["pixfrac"]) for r in cases})==len(cases)
rows=[]
for r in cases:
    e=emp[grouping(r)]
    assert r["pair"]==e["pair"]
    field="high" if r["pixfrac"]==1.0 else "low"
    nearest=np.mean([e["lags"][f"0.05/{axis}"][field]["pearson"] for axis in ("x","y")])
    v=r["estimates"]["ratio"]
    rows.append((r["visit"],r["source"],r["scaleArcsec"],r["radius"],r["pixfrac"],nearest,v))
def score(p,y):
    ae=np.abs(p/y-1)
    return dict(medianAbsoluteRelativeError=float(np.median(ae)),p90AbsoluteRelativeError=float(np.quantile(ae,.9)),
                maxAbsoluteRelativeError=float(ae.max()),withinTenPercent=int((ae<=.1).sum()),count=len(ae))
def train_groups(training):
    groups={}
    for row in training:
        groups.setdefault(row[2:5], []).append(row)
    assert len(groups)==8
    return groups
results={}
linear=reports["linear"]["rows"]
assert len(linear)==16
for held in ("150s","509s"):
    training=[r for r in rows if r[0]!=held]
    testing=[r for r in rows if r[0]==held]
    groups=train_groups(training)
    models={}
    for k,g in groups.items():
        a=np.array([[r[5],r[6]] for r in g])
        x=a[:,0]
        y=a[:,1]
        intercept,slope=np.linalg.lstsq(np.c_[np.ones(len(x)),x],y,rcond=None)[0]
        models[k]=(float(np.median(y)),intercept,slope,float(x.min()),float(x.max()))
    y=np.array([r[6] for r in testing])
    grouped=np.array([models[r[2:5]][0] for r in testing])
    empirical=np.array([models[r[2:5]][1]+models[r[2:5]][2]*r[5] for r in testing])
    out=sum(not models[r[2:5]][3]<=r[5]<=models[r[2:5]][4] for r in testing)
    fixed=[r for r in linear if r["visit"]==held]
    truth=np.array([r["exactRatio"] for r in fixed])
    pred=[]
    for r in fixed:
        e=emp[grouping(r)]
        field="high" if r["pixfrac"]==1.0 else "low"
        nearest=np.mean([e["lags"][f"0.05/{axis}"][field]["pearson"] for axis in ("x","y")])
        spec=models[r["scaleArcsec"],r["radius"],r["pixfrac"]]
        pred.append((spec[0],spec[1]+spec[2]*nearest))
    pred=np.array(pred)
    checks=dict(grouped=score(pred[:,0],truth),pearson=score(pred[:,1],truth))
    results[held]=dict(linearSubset=checks,unit=score(np.ones(len(y)),y),grouped=score(grouped,y),pearson=score(empirical,y),
                       empiricalPredictorOutsideTrainingRange=out)
print(json.dumps({"inputSha256":pins,"heldExposurePairs":results,"totalCases":len(rows),
                  "independentExposurePairs":2,"endpoint": "predict modeled aperture sigma ratio, not physical detector uncertainty",
                  "calibratedPhysicalNoise":False,"nativeExecutions":0,"scientificClosures":0}))
