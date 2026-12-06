"""Synthetic joint timing and covariance controls with known detector responses."""
from copy import deepcopy
from fractions import Fraction as F
import hashlib
from itertools import product
import json
from pathlib import Path
import runpy
import sys

import verifica as v

ROOT=Path(__file__).parent.parent
cv_fixture=runpy.run_path(str(ROOT/"BKL051-F06-proposta-dose-covarianza-20261206/collauda.py"))["fixture"]


def fixtures(mode="permuted"):
    cov=cv_fixture("monotone")
    tm=v.load(v.TIMING,v.TIMING_SHA)
    _,plan=tm["load"]()
    proposed=plan["minimaxSecondSessionOrderUnderUnitPairNoise"]
    timing={"schema":tm["SCHEMA"],"orderModel":mode,"clockTicksPerSecond":5,"durationTicks":10,"sessions":[]}
    for visit,s in enumerate(cov["sessions"]):
        if visit==1 and mode=="permuted":
            # Keep each original exactly once while assigning its synthetic slot.
            old=list(s["flatPairs"])
            s["flatPairs"]=[old[idx] for idx in (1,0,2,3,5,4)]
            assert [r["level"] for r in s["flatPairs"]]==proposed
        clock={"id":s["id"],"timingReceiptSha256":hashlib.sha256(s["id"].encode()).hexdigest(),"pairs":[]}
        for i,pair in enumerate(s["flatPairs"]):
            pair["sequence"]=i+1
            base=5000*visit+100*i
            clock["pairs"].append({"ordinal":i+1,"level":pair["level"],"responseAvailable":True,"frames":[
                {"sha256":h,"durationTicks":10,"startTick":base+j*(20+(i%3)*7*visit)}
                for j,h in enumerate(pair["frames"])]})
        timing["sessions"].append(clock)
    return cov,timing


def exercise():
    cov,timing=fixtures()
    positive=v.evaluate(cov,timing)
    assert positive["responsePairsUsed"]==12
    first="middleMinusLow"
    second="highMinusMiddle"
    for name in (first,second):
        contrast=positive["contrasts"][name]
        assert F(contrast["effectiveDoseContrast"][0])>0
        assert [contrast["covarianceByLag"][k]["direction"] for k in ("horizontal1","horizontal2","vertical1")]==[
            "POSITIVE","NEGATIVE","UNRESOLVED"]
    c2,t2=fixtures("original")
    # Use equal temporal spacing for the aliased original order.
    for session in t2["sessions"]:
        for pair in session["pairs"]:
            a,b=pair["frames"]
            b["startTick"]=a["startTick"]+20
    aliased=v.evaluate(c2,t2)
    assert all(r["status"]=="CONTRAST_NOT_ESTIMABLE" for r in aliased["contrasts"].values())
    m1,m2=deepcopy(cov),deepcopy(timing)
    m2["sessions"][0]["pairs"][0]["responseAvailable"]=False
    m1["sessions"][0]["flatPairs"][0]["covarianceADU2"]=None
    missing=v.evaluate(m1,m2)
    assert missing["responsePairsUsed"]==11 and all(r["status"]=="ESTIMATED_INTERVAL" for r in missing["contrasts"].values())
    weights=[F(2),F(-3),F(4)]
    boxes=[(F(1),F(6)),(F(-2),F(3)),(F(-4),F(-1))]
    corners=[sum(w*x for w,x in zip(weights,p,strict=True)) for p in product(*boxes)]
    assert v.weighted(weights,boxes)==(min(corners),max(corners))
    rejected={}
    for mode in ("frameOrder","duration","crossSessionDoseOverlap","missingWithValues","monitor"):
        c,t=deepcopy(cov),deepcopy(timing)
        pair=c["sessions"][0]["flatPairs"][0]
        if mode=="frameOrder":
            pair["frames"].reverse()
            want="FLAT_TIMING_BINDING_DIFFERS"
        if mode=="duration":
            t["clockTicksPerSecond"]=6
            want="DURATION_DOES_NOT_MATCH_TIMING"
        if mode=="crossSessionDoseOverlap":
            pair["dose"]=["9","25"]
            want="MONITOR_BANDS_OVERLAP_ACROSS_SESSIONS"
        if mode=="missingWithValues":
            t["sessions"][0]["pairs"][0]["responseAvailable"]=False
            want="UNAVAILABLE_RESPONSE_HAS_VALUES"
        if mode=="monitor":
            pair["monitorSha256"]=c["sessions"][1]["monitorSha256"]
            want="MONITOR_BINDING_DIFFERS"
        try:
            v.evaluate(c,t)
        except ValueError as exc:
            assert str(exc)==want,(mode,str(exc))
            rejected[mode]=want
        else:
            raise AssertionError(mode)
    return {"schema":"BKL051_F06_EQUAL_DURATION_LAG_DOSE_PAIRED_INTERVAL_FIXTURE_V1",
            "synthetic":True,"testedWithUnequalPairedSpacings":True,"originalCadenceContrastsUnidentifiable":True,
            "signedIntervalMatchesAllEndpointCombinations":True,"positiveAndNegativeEffects":positive,
            "oneResponseMissingKeepsBothEstimable":True,"rejections":rejected}


if __name__=="__main__":
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(exercise(),out,indent=2,allow_nan=False)
        out.write("\n")
