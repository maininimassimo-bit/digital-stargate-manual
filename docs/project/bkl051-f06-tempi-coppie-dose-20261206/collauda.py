"""Synthetic controls for exact timing estimability and source-shape checks."""
from copy import deepcopy
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import sys

import verifica


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def fixture(mode, irregular=False):
    _,design=verifica.load()
    first=design["existingSequenceBothSessions"]
    second=first if mode=="original" else design["minimaxSecondSessionOrderUnderUnitPairNoise"]
    sessions=[]
    for visit,sequence in enumerate((first,second)):
        pairs=[]
        for i,level in enumerate(sequence):
            t=5000*visit+100*i
            separation=20+(i%3)*7 if irregular and visit==1 else 20
            pairs.append({"ordinal":i+1,"level":level,"responseAvailable":True,"frames":[
                {"sha256":digest(f"{visit}-{i}-{j}"),"durationTicks":10,"startTick":tick}
                for j,tick in enumerate((t,t+separation))]})
        sessions.append({"id":f"visit-{visit}","timingReceiptSha256":digest(f"clock-{visit}"),"pairs":pairs})
    return {"schema":verifica.SCHEMA,"orderModel":mode,"durationTicks":10,"sessions":sessions}


def exact_recovery(report):
    rows = [r for r in report["pairRows"] if r["responseAvailable"]]
    dose = {"low":F(10),"middle":F(21),"high":F(47)}
    data=[]
    for r in rows:
        t,t2,_=map(F,r["moment123"])
        a,b,c=(7,5,-4) if r["session"]==1 else (19,-3,9)
        data.append(dose[r["level"]]+a+b*t+c*t2)
    for name,want in (("middleMinusLow",11),("highMinusMiddle",26)):
        row=report["observedAvailability"][name]
        assert row is not None
        got=sum(F(w)*y for w,y in zip(row["weights"],data,strict=True))
        assert got==want
    return True


def run():
    control=fixture("permuted")
    regular=verifica.evaluate(control)
    original=verifica.evaluate(fixture("original"))
    assert all(v is None for v in original["observedAvailability"].values())
    assert all(not x["lostContrasts"] for x in regular["oneMorePairOmitted"])
    assert [F(r["unitPairNoiseVariance"]) for r in regular["observedAvailability"].values()]==[F(7,8),F(35,32)]
    test=fixture("permuted",irregular=True)
    uneven=verifica.evaluate(test)
    assert exact_recovery(regular) and exact_recovery(uneven)
    assert any(F(v) for row in uneven["observedAvailability"].values()
               for v in row["normalizedSquareOfMeanTimeTransferBySession"])
    assert all(not F(v) for row in regular["observedAvailability"].values()
               for v in row["normalizedSquareOfMeanTimeTransferBySession"])
    missing=deepcopy(test)
    missing["sessions"][0]["pairs"][0]["responseAvailable"]=False
    after=verifica.evaluate(missing)
    assert exact_recovery(after)
    assert all(len(r["weights"])==11 for r in after["observedAvailability"].values())
    two=deepcopy(control)
    for idx in (0,5):
        two["sessions"][0]["pairs"][idx]["responseAvailable"]=False
    failed=verifica.evaluate(two)
    assert any(v is None for v in failed["observedAvailability"].values())
    validations={}
    for case in ("overlap","digestReuse","changedDuration","changedOrder","sameTimingEvidence"):
        x=deepcopy(control)
        a,b=x["sessions"]
        f0,f1=b["pairs"][0]["frames"]
        match="none"
        if case=="overlap":
            f1["startTick"]=f0["startTick"]+9
            match="EXPOSURE_TIME_OVERLAP_OR_REGRESSION"
        if case=="digestReuse":
            f1["sha256"]=f0["sha256"]
            match="FRAME_DIGEST_DIFFERS_OR_REUSED"
        if case=="changedDuration":
            f1["durationTicks"]=11
            match="FRAME_DURATION_DIFFERS"
        if case=="changedOrder":
            b["pairs"][0]["level"]="low"
            match="DOSE_ORDER_DIFFERS"
        if case=="sameTimingEvidence":
            b["timingReceiptSha256"]=a["timingReceiptSha256"]
            match="TIMING_RECEIPT_REUSED"
        try:
            verifica.evaluate(x)
        except ValueError as exc:
            assert str(exc)==match
            validations[case]=match
        else:
            raise AssertionError(case)
    return {
        "schema":"BKL051_F06_EQUAL_DURATION_LAG_DOSE_TIMING_FIXTURE_V1",
        "synthetic":True,"actualTimingQualified":False,"admissionRequested":False,"scientificClosure":False,
        "mirroredOriginalOrderConfoundedBothContrasts":True,
        "permutedNominalBothContrasts":regular["observedAvailability"],
        "unequalWithinPairSpacingBothContrasts":uneven["observedAvailability"],
        "sameTwoKnownContrastsRecoveredWithUnequalSpacing":True,
        "sameTwoKnownContrastsRecoveredWithOnePairMissing":True,
        "twoPairsMissingCanLoseContrast":True,"validationRejections":validations,
    }


if __name__=="__main__":
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as f:
        json.dump(run(),f,indent=2,allow_nan=False)
        f.write("\n")
