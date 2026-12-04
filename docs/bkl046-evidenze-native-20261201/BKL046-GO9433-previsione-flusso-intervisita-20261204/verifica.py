"""Predict a visit using the forced third-profile flux from the other visit."""
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
from statistics import median
import sys


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "BKL046-GO9433-sensibilita-centroidi-fotometria-20261204" / "riscontro.json"
PIN = "6739ee5b834648f69158719e74756226697c8ad4aad28169a7c3602922d305e8"
MODELS = {"fixed":6,"shifted":10}
DURATIONS = (10,340)


def read():
    raw=SOURCE.read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("Pinned forced-fit report changed")
    return json.loads(raw)["records"]


def predict(training, target, mode):
    """The target nuisance terms are profiled at the frozen flux and at zero."""
    measure=target[mode]
    observed=measure["signedElectronsPerSecond"]
    err=measure["diagonalErrorElectronsPerSecond"]
    delta=measure["deltaDiagonalChiSquare"]
    if err<=0 or not isclose(delta,(observed/err)**2,rel_tol=1e-8,abs_tol=1e-7):
        raise ValueError("Unexpected profile-likelihood curvature")
    residual=measure["reducedDiagonalChiSquare"]*(measure["pixels"]-MODELS[mode])
    null=residual+delta
    if null<=0:
        raise ValueError("Invalid reference residuals")
    candidate_delta=(training/err)*(2*observed/err-training/err)
    return dict(exposure=target["exposure"], observedFlux=observed, trainingFlux=training,
                scaledImprovementPercent=100*candidate_delta/null,
                heldObservationPredictivelyBetterThanZero=candidate_delta>0)


def analyse(records):
    rows=[]
    for occurrence in sorted({record["occurrence"] for record in records}):
        matched=[item for item in records if item["occurrence"]==occurrence]
        if len(matched)!=2 or len({row["visit"] for row in matched})!=2:
            raise ValueError("Expected two visits per occurrence")
        for training,target in (matched,tuple(reversed(matched))):
            if training["evidenceClass"]!=target["evidenceClass"]:
                raise ValueError("Occurrence evidence changed")
            for mode in MODELS:
                for training_seconds in DURATIONS:
                    source=[item[mode]["signedElectronsPerSecond"] for item in training["measurements"]
                            if item["seconds"]==training_seconds and item[mode]["state"]=="MEASURED"]
                    if not source:
                        raise ValueError("No training exposures")
                    estimate=median(source)
                    for seconds in DURATIONS:
                        tests=[predict(estimate,item,mode) for item in target["measurements"]
                               if item["seconds"]==seconds and item[mode]["state"]=="MEASURED"]
                        rows.append(dict(occurrence=occurrence, evidence=target["evidenceClass"], mode=mode,
                                         trainingVisit=training["visit"],targetVisit=target["visit"],
                                         trainingSeconds=training_seconds,targetSeconds=seconds,
                                         predictions=tests))
    return rows


def summary(rows):
    result=[]
    for evidence in sorted({row["evidence"] for row in rows}):
        for mode in MODELS:
            for train in DURATIONS:
                for target in DURATIONS:
                    matching=[row for row in rows if (row["evidence"],row["mode"],row["trainingSeconds"],row["targetSeconds"])
                              == (evidence,mode,train,target)]
                    tests=[test for row in matching for test in row["predictions"]]
                    occurrences={row["occurrence"] for row in matching}
                    both=sum(all(test["heldObservationPredictivelyBetterThanZero"]
                                 for row in matching if row["occurrence"]==occurrence for test in row["predictions"])
                             for occurrence in occurrences)
                    result.append(dict(evidence=evidence, mode=mode, trainingSeconds=train,targetSeconds=target,
                                       exposures=len(tests), exposuresImproved=sum(test["heldObservationPredictivelyBetterThanZero"]
                                                                                  for test in tests),
                                       occurrences=len(occurrences),allExposuresImprovedInBothVisits=both,
                                       medianImprovementPercent=median(test["scaledImprovementPercent"] for test in tests)))
    return result


def proof():
    target={"shifted":dict(signedElectronsPerSecond=4,diagonalErrorElectronsPerSecond=2,
                           deltaDiagonalChiSquare=4,pixels=50,reducedDiagonalChiSquare=2),
            "exposure":"fixture"}
    assert predict(4,target,"shifted")["scaledImprovementPercent"] == 100*4/84
    assert predict(0,target,"shifted")["scaledImprovementPercent"] == 0
    assert predict(-4,target,"shifted")["scaledImprovementPercent"] == -100*12/84


def main():
    report=Path(sys.argv[1])
    proof()
    rows=analyse(read())
    data=dict(schema="BKL046_GO9433_FORCED_FLUX_CROSS_VISIT_V1", evidenceSha256=PIN, summary=summary(rows),
              rows=rows, conditionalAstrometryAndNoise=True, statisticalIndependenceQualified=False,
              falseSplitRateQualified=False, nativeExecutions=0, scientificClosures=0)
    with report.open("x",encoding="utf-8") as out:
        json.dump(data,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps(data["summary"]))


if __name__=="__main__":
    main()
