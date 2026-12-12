"""Check M42 green photometry on the fixed holdout against Gaia DR3 GSPC."""
import csv
from hashlib import sha256
from io import StringIO
import json
from math import isfinite, log10
from pathlib import Path
from statistics import median
import sys

COHORT="00a1890bcb331af2510af5f1afff78e291ed6b77d7762c9400c09b2b80d6a676"
GSPC="5e7b233f3b70a3aa93c41af9691c063fb249d7be039dc93454c7170fcfbbd96a"


def read(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs for {path.name}")
    return raw.decode("utf-8-sig")


def quantile(values,p):
    values=sorted(values)
    rank=(len(values)-1)*p
    i=int(rank)
    return values[i]+(values[min(i+1,len(values)-1)]-values[i])*(rank-i)


def measure(training,holdout):
    result={"training":len(training),"holdout":len(holdout)}
    if len(training)<8 or len(holdout)<8:
        return {**result,"status":"INSUFFICIENT_COHORT"}
    limits=min(v[0] for v in training),max(v[0] for v in training)
    held=[(x,y) for x,y in holdout if limits[0]<=x<=limits[1]]
    result["heldInsideTrainingColorRange"]=len(held)
    if len(held)<5:
        return {**result,"status":"INSUFFICIENT_COLOR_OVERLAP"}
    color=median(x for x,y in training)
    slopes=[(y2-y1)/(x2-x1) for i,(x1,y1) in enumerate(training) for x2,y2 in training[:i] if abs(x2-x1)>.05]
    if not slopes:
        return {**result,"status":"INSUFFICIENT_COLOR_SPREAD"}
    slope=median(slopes)
    fixed=median(y for _,y in training)
    zp=median(y-slope*(x-color) for x,y in training)
    a=[abs(val-fixed) for _,val in held]
    b=[abs(val-zp-slope*(x-color)) for x,val in held]
    return {**result,"status":"COMPARED","colorSlope":slope,"p90AbsoluteFixedMag":quantile(a,.9),
            "p90AbsoluteColorMag":quantile(b,.9),"medianAbsoluteFixedMag":median(a),
            "medianAbsoluteColorMag":median(b)}


def main():
    cohort_path,table_path,out=map(Path,sys.argv[1:])
    cohort=json.loads(read(cohort_path,COHORT))
    catalog=list(csv.DictReader(StringIO(read(table_path,GSPC))))
    ids=cohort["sourceIds"]
    rows={r["source_id"]:r for r in catalog}
    if len(rows)!=len(catalog) or not set(rows)<=set(ids) or len(ids)!=44 or sum(cohort["trainingMask"])!=20:
        raise ValueError("Unexpected cohort identity")
    wide, strict = [], []
    for i,sourceid in enumerate(ids):
        row=rows.get(sourceid)
        if not row or row["phot_variable_flag"]=="VARIABLE":
            continue
        try:
            b,v,bf,vf,be,ve=(float(row[k]) for k in ("b_jkc_mag","v_jkc_mag","b_jkc_flux","v_jkc_flux",
                                                     "b_jkc_flux_error","v_jkc_flux_error"))
        except (ValueError,TypeError):
            continue
        if not all(isfinite(x) for x in (b,v,bf,vf,be,ve)) or not (0<be<=bf/50 and 0<ve<=vf/50):
            continue
        frames=[sum(frame[1][1])/2 for frame in cohort["fluxNativeADU"][i]]
        if min(frames)<=0:
            continue
        star=(cohort["trainingMask"][i],(b-v,v+2.5*log10(median(frames))))
        wide.append(star)
        if (row["b_jkc_flag"],row["v_jkc_flag"])==("1","1"):
            strict.append(star)
    findings={"catalogMatches":len(catalog),"publishedVariableFlagsExcluded":sum(r["phot_variable_flag"]=="VARIABLE" for r in catalog),
              "minimumReferenceFluxSnr":50,"cohortSha256":COHORT,"gspcSha256":GSPC,
              "band":"Gaia DR3 synthetic JKC V","nativeGreenRadiusPx":7,"independentDetectorPhotometry":True,
              "independentFromRegistrationCatalog":False,"passbandEquivalenceEstablished":False,"scientificClosures":0}
    for name,pool in (("bothBandsInValidatedDomain",strict),("includingOutsideValidatedDomain",wide)):
        findings[name]=measure([entry for train,entry in pool if train],[entry for train,entry in pool if not train])
    with out.open("x",encoding="utf-8",newline="\n") as f:
        print(json.dumps(findings,indent=2,sort_keys=True,allow_nan=False),file=f)


if __name__=="__main__":
    main()