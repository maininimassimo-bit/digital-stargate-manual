"""Score a frozen 2013 repeatability term on the 2003 stellar application."""
from hashlib import sha256
import json
from math import exp, log, sqrt
from pathlib import Path
from statistics import median
import sys

PLAN="3efcf428687c567cc364cd67913b8b8054fc525265f88b0b133cbb26f85f6a5f"


def pin(raw):
    return sha256(raw).hexdigest()


def read(path, expected=None):
    raw=path.read_bytes()
    if expected and pin(raw)!=expected:
        raise ValueError("Input pin differs: "+path.name)
    return json.loads(raw),pin(raw)


def save(path, report):
    raw=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes()==raw


def main(root, training):
    plan,_=read(root/"protocollo.json",PLAN)
    historic,_=read(training,plan["training2013Sha256"])
    prior={row["field"]:row["fieldFloorDiagnostic"] for row in historic["fields"]}
    assert set(prior)=={"7299","7585","2127","3079"} and not historic["scientificClosure"]
    floor=median(prior.values())
    application,photo_pin=read(root/"fotometria.json")
    covariances,mask_pin=read(root/"misure-mascherate.json")
    assert set(application)==set(plan["fields"])
    notes=[]; audit=[]
    for field in plan["fields"]:
        stars=application[field]
        values=[r for r in stars if r["fluxA"]>0 and r["fluxB"]>0]
        assert len({row["sourceId"] for row in values})==len(values)
        tiles={(r["ccd"],*r["center"]):r["apertures"]["7"] for r in covariances["fieldMeasurements"][field]["tiles"]}
        picked=[]
        rejected=[]
        for ccd in (1,2,3,4):
            test=[r for r in values if r["ccd"]==ccd]
            if not test:
                continue
            train=[r for r in values if r["ccd"]!=ccd]
            detectors=sorted({r["ccd"] for r in train})
            if len(train)<plan["minPhotometricTrainingStars"] or len(detectors)<plan["minNonemptyTrainingCCDs"]:
                rejected.append({"ccd":ccd,"excludedStars":len(test),"availableTrainingStars":len(train),
                                 "availableTrainingCCDs":detectors})
                continue
            scale=exp(median(log(r["fluxA"]/r["fluxB"]) for r in train))
            for row in test:
                assert ccd not in detectors
                a,b=row["fluxA"],scale*row["fluxB"]
                d2=(a-b)**2/2
                mean=(a+b)/2
                calibrators=[tiles[tuple(key)] for key in row["calibrators"]]
                assert len(calibrators)==4
                background=median((t["varA"]+scale**2*t["varB"]-2*scale*t["cross"])/2 for t in calibrators)
                assert background>0
                total=background+(mean*floor)**2
                picked.append({"field":field,"sourceId":row["sourceId"],"ccd":ccd,"gaiaBin":row["bin"],
                               "trainingStars":len(train),"trainingCCDs":detectors,"scale":scale,
                               "fractionalBefore":(row["fluxA"]-row["fluxB"])/row["meanFlux"],
                               "fractionalAfter":(a-b)/mean,"backgroundZSquared":d2/background,
                               "transferredZSquared":d2/total})
        assert len(picked)+sum(row["excludedStars"] for row in rejected)==len(values)
        audit.extend(picked)
        notes.append({"field":field,"aperturesWithFourCalibrators":len(stars),
                      "excludedNonpositiveFluxes":len(stars)-len(values),"failedTrainingFolds":rejected,
                      "scored":len(picked),
                      "withinTwoSigmaBackground":sum(r["backgroundZSquared"]<=4 for r in picked),
                      "withinTwoSigmaTransferred":sum(r["transferredZSquared"]<=4 for r in picked),
                      "absoluteFractionalDifferenceBefore":median(abs(r["fractionalBefore"]) for r in picked)
                      if picked else None,
                      "absoluteFractionalDifferenceAfter":median(abs(r["fractionalAfter"]) for r in picked)
                      if picked else None})
    save(root/"riscontro.json",audit)
    save(root/"riepilogo.json",{"schema":plan["schema"],"axis":plan["axis"],"protocolSha256":PLAN,
        "stellarMeasurementsSha256":photo_pin,"localBackgroundSha256":mask_pin,
        "priorFloors2013":prior,"frozenFloor2013":floor,"fields":notes,
        "transferredTermRefitOn2003":False,"scientificClosure":False,"pixInsightStarted":False})


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
