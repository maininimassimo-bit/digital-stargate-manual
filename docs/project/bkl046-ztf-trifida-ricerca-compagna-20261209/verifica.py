"""Search for a companion without being given its position, on the four Trifid epochs."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.wcs import FITSFixedWarning
import numpy as np


HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/"BKL046-ZTF-Trifida-Sovrapposizioni-20261209"
CODE="9ba359ecfbd53186b7dbafccedabd35b27ec7b78403df66f450f554ce9b74dc1"
REPORT="d850edeaaa7d52f52198ee73aef00babcf5a60bed2c443306c8809fa1fdb6722"
OFFSETS=np.asarray([(y/2,x/2) for y in range(-8,9) for x in range(-8,9) if 4<=x*x+y*y<=64])
LOCALIZATION_TOLERANCE=.75
NULL_QUANTILE=.90


def read(file,expected):
    raw=file.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Frozen input differs: {file.name}")
    return raw


def central_model(rows):
    profile=np.median([row["profile"] for row in rows],axis=0)
    return profile/profile.sum()


def scanner(star,model,parent):
    valid=star["valid"]&(parent["R2"]<=110)
    base=np.column_stack((model[valid],np.ones(np.count_nonzero(valid))))
    q,_=np.linalg.qr(base,mode="reduced")
    templates=np.asarray([parent["shifted"](model,offset)[valid] for offset in OFFSETS])
    projected=templates-(templates@q)@q.T
    norms=np.linalg.norm(projected,axis=1)
    if np.min(norms)<=1e-10:
        raise ValueError("A candidate companion is indistinguishable from the primary model")
    profiles=projected/norms[:,None]
    return profiles,norms,valid


def winner(vector,flux,searcher):
    profiles,norms,_=searcher
    response=profiles@vector
    index=int(np.argmax(response))
    return dict(offset=OFFSETS[index].tolist(),score=float(response[index]/flux),
                amplitude=float(response[index]/norms[index]))


def controls_then_tests(train,test,parent):
    calibration=[]
    for n,star in enumerate(train):
        model=central_model(train[:n]+train[n+1:])
        scanner_=scanner(star,model,parent)
        response=winner(star["pixels"][scanner_[2]],star["anchorFlux"],scanner_)
        calibration.append(response["score"])
    threshold=max(0.,float(np.quantile(calibration,NULL_QUANTILE,method="higher")))
    model=central_model(train)
    null=[]
    trials=[]
    for star in test:
        searcher=scanner(star,model,parent)
        valid=searcher[2]
        flux=star["anchorFlux"]
        original=star["pixels"][valid]
        null_best=winner(original,flux,searcher)
        null.append(dict(source=star["id"],aboveThreshold=null_best["score"]>threshold,**null_best))
        for distance in parent["DISTANCES"]:
            for direction,offset in (("x",(0.,distance)),("y",(distance,0.))):
                truth=parent["shifted"](star["profile"],offset)[valid]
                for ratio in parent["RATIOS"]:
                    injected=ratio*flux
                    best=winner(original+injected*truth,flux,searcher)
                    moved=float(np.linalg.norm(np.asarray(best["offset"])-offset))
                    passed=best["score"]>threshold
                    trials.append(dict(source=star["id"],separationPixel=distance,injectedPrimaryRatio=ratio,
                        direction=direction,bestOffset=best["offset"],searchScore=best["score"],
                        detected=passed,located=passed and moved<=LOCALIZATION_TOLERANCE,
                        positionErrorPixel=moved,relativeAmplitudeError=best["amplitude"]/injected-1))
    return dict(calibrationScores=calibration,threshold=threshold,null=null,trials=trials)


def summarize(trials,parent):
    results=[]
    for distance in parent["DISTANCES"]:
        for ratio in parent["RATIOS"]:
            selected=[row for row in trials if row["separationPixel"]==distance and row["injectedPrimaryRatio"]==ratio]
            found=[row for row in selected if row["located"]]
            results.append(dict(separationPixel=distance,injectedPrimaryRatio=ratio,n=len(selected),
                detected=sum(row["detected"] for row in selected),correctlyLocated=len(found),
                wrongLocation=sum(row["detected"] and not row["located"] for row in selected),
                amplitudeP90AbsWhenLocated=float(np.quantile([abs(r["relativeAmplitudeError"]) for r in found],.9))
                    if found else None))
    return results


def main(root):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    code=PARENT/"verifica.py"
    read(code,CODE)
    before=json.loads(read(PARENT/"riscontro.json",REPORT))
    parent=runpy.run_path(str(code))
    for file,pin in ((parent["PER_EPOCH"],parent["PER_EPOCH_PIN"]),
                     (parent["PER_EPOCH"].with_name("verifica.py"),parent["HELPER_PIN"])):
        read(file,pin)
    api=runpy.run_path(str(parent["PER_EPOCH"]))
    first,initial,later=api["scene_pairs"](root)
    core=api["load_engines"](root)[0]
    reference=initial[0][2]
    roster=first["roster"](root,reference)
    all_null=[]
    all_trials=[]
    records=[]
    for scene,baseline in zip([*initial,*later],before["byEpoch"],strict=True):
        if scene[3]["FILENAME"]!=baseline["name"]:
            raise ValueError("Exposure differs from the fixed known-centre experiment")
        bank=[entry for row in roster if (entry:=parent["stamp"](scene,row,reference,core)) is not None]
        folds=[]
        for group,counts in enumerate(baseline["groups"]):
            train=[row for row in bank if row["group"]==group]
            test=[row for row in bank if row["group"]!=group]
            if (len(train),len(test))!=(counts["train"],counts["test"]):
                raise ValueError("The fixed spatial sample differs")
            if min(len(train),len(test))<5:
                continue
            if {r["id"] for r in train}&{r["id"] for r in test}:
                raise ValueError("Threshold calibration would touch test stars")
            result=controls_then_tests(train,test,parent)
            folds.append(dict(trainingGroup=group,train=len(train),test=len(test),**result))
            all_null.extend(result["null"])
            all_trials.extend(result["trials"])
        records.append(dict(name=baseline["name"],folds=folds))
    if len(all_trials)!=before["gridCount"]:
        raise ValueError("The frozen injected sample differs")
    return dict(schema="BKL046_TRIFID_UNKNOWN_COMPANION_LOCATION_V1",fields=records,
                noInjectionControls=len(all_null), falseAlarms=sum(row["aboveThreshold"] for row in all_null),
                totalInjections=len(all_trials),aggregate=summarize(all_trials,parent),
                primaryPositionKnown=True,companionPositionKnownDuringSearch=False,gridPoints=len(OFFSETS),
                localizationTolerancePixels=LOCALIZATION_TOLERANCE,calibrationQuantile=NULL_QUANTILE,
                thresholdCalibratedLeaveOneTrainingStarOut=True, spatialTrainAndTestDisjoint=True,
                usesSimulatedCompanionsOnRealImages=True,nativeExecutions=0,scientificClosure=False)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
