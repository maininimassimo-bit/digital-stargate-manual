"""Test a one-term color correction against the fixed M42 Gaia holdout."""
from csv import DictReader
from hashlib import sha256
from io import StringIO
from itertools import combinations
import json
from pathlib import Path
import sys

ROOT=Path(__file__).parent.parent
COMPARISON=ROOT/"BKL046-CFA-M42-Square-affine-Gaia-20261206/riscontro.json"
COMPARISON_SHA="c1fbaa74d9089be513de444a8abe88e0ab7b54b8bab21e8c3260cbc169bd380a"
COLORS=ROOT/"BKL046-M42-GaiaXP-verdi-20261205/gaia-xp.csv"
COLORS_SHA="5e7b233f3b70a3aa93c41af9691c063fb249d7be039dc93454c7170fcfbbd96a"


def read(path,sha):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=sha:
        raise ValueError(f"{path.name}: fingerprint differs")
    return raw


def fit(np,color,response):
    slopes=[(response[j]-response[i])/(color[j]-color[i])
            for i,j in combinations(range(len(color)),2) if color[j]!=color[i]]
    if not slopes:
        raise ValueError("Unresolved training color range")
    slope=float(np.median(slopes))
    return float(np.median(response-slope*color)),slope


def metric(np,residual):
    magnitude=np.abs(residual)
    return {"medianAbsoluteMag":float(np.median(magnitude)),
            "p90AbsoluteMag":float(np.quantile(magnitude,.9)),
            "maximumAbsoluteMag":float(np.max(magnitude))}


def evaluate(np,x,y,h,z,ids):
    baseline=z-np.median(y)
    intercept,slope=fit(np,x,y)
    adjusted=z-intercept-slope*h
    base=metric(np,baseline)
    corrected=metric(np,adjusted)

    def omission(i):
        fit_x=np.delete(x,i)
        fit_y=np.delete(y,i)
        zero,b=fit(np,fit_x,fit_y)
        return b, np.quantile(np.abs(z-zero-b*h),.9)-np.quantile(np.abs(z-np.median(fit_y)),.9)

    leave=[omission(i) for i in range(len(x))]
    cyclic=[]
    for i in range(1,len(x)):
        zero,b=fit(np,np.roll(x,i),y)
        cyclic.append(float(np.quantile(np.abs(z-zero-b*h),.9)-base["p90AbsoluteMag"]))
    return {"slopeMagPerBminusV":slope,"baseline":base,"colorAdjusted":corrected,
            "p90ChangeMag":corrected["p90AbsoluteMag"]-base["p90AbsoluteMag"],
            "medianChangeMag":corrected["medianAbsoluteMag"]-base["medianAbsoluteMag"],
            "heldImproved":int(np.count_nonzero(np.abs(adjusted)<np.abs(baseline))),
            "heldExtrapolatedOutsideCalibrationColorRange":int(np.count_nonzero((h<x.min())|(h>x.max()))),
            "leaveOneCalibrationStarSlopeRange":list(map(float,(min(v[0] for v in leave),max(v[0] for v in leave)))),
            "leaveOneCalibrationStarP90ChangeRangeMag":list(map(float,(min(v[1] for v in leave),max(v[1] for v in leave)))),
            "trainingColorCyclicControlP90ChangeMag":cyclic,
            "held":[{"sourceId":sid,"bMinusV":float(c),"zeroOnlyResidualMag":float(b),"colorResidualMag":float(a)}
                    for sid,c,b,a in zip(ids,h,baseline,adjusted,strict=True)]}


def run(np):
    comparison=json.loads(read(COMPARISON,COMPARISON_SHA))["results"]
    catalog=list(DictReader(StringIO(read(COLORS,COLORS_SHA).decode())))
    lookup={r["source_id"]:r for r in catalog if r["b_jkc_mag"] and r["v_jkc_mag"] and
            r["b_jkc_flag"]==r["v_jkc_flag"]=="0"}
    assert len(lookup)==sum(bool(r["b_jkc_mag"] and r["v_jkc_mag"] and r["b_jkc_flag"]==r["v_jkc_flag"]=="0")
                            for r in catalog)
    keep={"fit":[],"held":[]}
    absent=[]
    for row in comparison["catalogSources"]:
        if "rawMagnitudeOffsets" not in row:
            continue
        sid=row["sourceId"]
        if sid not in lookup:
            absent.append({"sourceId":sid,"cohort":row["cohort"]})
            continue
        c=lookup[sid]
        color=float(c["b_jkc_mag"])-float(c["v_jkc_mag"])
        assert np.isfinite(color)
        keep[row["cohort"]].append((sid,color,row["rawMagnitudeOffsets"]))
    fit_ids,x,y=zip(*keep["fit"],strict=True)
    ids,h,z=zip(*keep["held"],strict=True)
    assert (len(x),len(h))==(16,19) and not set(fit_ids)&set(ids)
    assert len(absent)==2 and all(r["cohort"]=="held" for r in absent)
    y,z=np.asarray(y),np.asarray(z)
    fits={k:evaluate(np,np.asarray(x),y[:,i],np.asarray(h),z[:,i],ids)
          for i,k in enumerate(comparison["variants"])}
    return {"schema":"BKL046_M42_AFFINE_SQUARE_GAIA_COLOR_HOLDOUT_V1",
            "sourcePhotometrySha256":COMPARISON_SHA,"sourceColorCatalogSha256":COLORS_SHA,
            "calibrationStars":len(x),"pairedHeldStars":len(h),"omittedMissingCatalogColor":absent,
            "baselineComparedOnExactlySameHoldout":True,
            "primaryVariant":"(0.7, 'fullAffine')","estimator":"Theil–Sen slope and median intercept fit only on the calibration cohort",
            "colorReferenceFromGaiaDr3SyntheticJkcBminusV":True,
            "colorAndGaiaFluxNotIndependentSpectrophotometry":True,
            "cyclicReassignmentsAreControlsNotPValues":True,"variants":fits,
            "absoluteCameraResponseQualified":False,"pixInsightStarted":False,"scientificClosure":False}


if __name__=="__main__":
    sys.path.insert(0,str(Path(sys.argv[1])))
    import numpy as np
    report=run(np)
    with Path(sys.argv[2]).open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
