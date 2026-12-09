"""Transfer PS1 aperture corrections between nights and compare on identical held-out stars."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import numpy as np


HERE=Path(__file__).resolve().parent
ORIGINAL=HERE.parent/"BKL046-ZTF-Trifida-Correzione-Apertura-20261209"
PROGRAM_PIN="c7c7c6ed9299c95c1f24c83052c618bd1bc33e9ca37eaad611e12afb42e6c64f"
HELPER_PIN="22c00a9498b35edd04bcf60220fe706222099e614cddbaef8f0019acc06e73d7"
RESULT_PIN="f90d50d7c6f137ee0e8f749536b3187ba071e3eeb5cdc1fef1d03fa9a5ef0175"
LABELS=("unconvolved","header","trainingMoments")


def frozen(file,pin):
    raw=file.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Frozen input differs: {file.name}")
    return raw


def capture(root):
    code=ORIGINAL/"per-epoca.py"
    frozen(code,PROGRAM_PIN)
    frozen(ORIGINAL/"verifica.py",HELPER_PIN)
    expected=json.loads(frozen(ORIGINAL/"riscontro-per-epoca.json",RESULT_PIN))
    renderer=runpy.run_path(str(code))
    tools=renderer["tools"]
    evaluate=tools["evaluate"]
    records={}

    def retain(audits,nights,refs,headers):
        [audit]=audits
        [night]=nights
        recipe={}
        train_set={row["id"] for row in audit["train"]}
        test_set={row["id"] for row in audit["test"]}
        for idx,label in enumerate(LABELS):
            metrics={}
            for radius in ("3","7"):
                metrics[radius]={key:tools["compute"](audit[key],refs,headers[night],idx,radius,0)
                                 for key in ("train","test")}
            recipe[label]=metrics
        records[night,audit["group"]]=dict(trainIds=train_set,testIds=test_set,recipes=recipe)
        return evaluate(audits,nights,refs,headers)

    tools["evaluate"]=retain
    actual=renderer["main"](root)
    if json.loads(json.dumps(actual,allow_nan=False))!=expected:
        raise ValueError("Frozen per-exposure corrections do not reproduce")
    if len(records)!=8:
        raise ValueError("Unexpected number of captured exposure/sector pairs")
    return records,tools["metrics"]


def run(root):
    records,metrics=capture(root)
    detector={stamp:pair for pair,stamps in enumerate((
        ("20250509371586","20250606328808"),("20250621314560","20250714291632")))
        for stamp in stamps}
    output=[]
    for (target,group), data in sorted(records.items()):
        if len(data["testIds"])<5:
            continue
        donors=[(night,row) for (night,other_group),row in sorted(records.items()) if night!=target and other_group==group
                and len(row["trainIds"])>=5]
        for night, donor in donors:
            if donor["trainIds"]&data["testIds"]:
                raise ValueError("Donor training and target holdout overlap")
            stats={}
            for recipe in LABELS:
                apertures={}
                for radius in ("3","7"):
                    test=data["recipes"][recipe][radius]["test"]
                    source_resid=donor["recipes"][recipe][radius]["train"]
                    trained=-float(np.median(source_resid))
                    local_fit=( -float(np.median(data["recipes"][recipe][radius]["train"]))
                               if len(data["trainIds"])>=5 else None)
                    apertures[radius]=dict(uncorrected=metrics(test),transfer=metrics(test+trained),
                        local=metrics(test+local_fit) if local_fit is not None else None, donorCorrectionMag=trained)
                stats[recipe]=apertures
            output.append(dict(source=night,target=target,group=group, train=len(donor["trainIds"]),
                heldOut=len(data["testIds"]),sameDetector=detector[night]==detector[target],metrics=stats))
    trends=[]
    for radius in ("3","7"):
        for same in (True,False):
            members=[row["metrics"]["trainingMoments"][radius] for row in output if row["sameDetector"]==same]
            deltas=[test["transfer"]["p90Abs"]-test["uncorrected"]["p90Abs"] for test in members]
            local=[row["transfer"]["p90Abs"]-row["local"]["p90Abs"] for row in members if row["local"]]
            trends.append(dict(radius=int(radius),sameDetector=same,trials=len(members),
                improvedVsNoApertureCorrection=sum(v<0 for v in deltas),deltaRangeVsNoCorrection=[min(deltas),max(deltas)],
                comparableLocalTrials=len(local),improvedVsLocal=sum(v<0 for v in local),
                deltaRangeVsLocal=[min(local),max(local)] if local else []))
    return dict(schema="BKL046_TRIFID_APERTURE_CORRECTION_CROSS_NIGHT_V1",comparisons=output,summary=trends,
        fullLocalReplayVerified=True,disjointTrainingAndHoldoutStars=True,targetUsedInTransferredOffset=False,
        kernelRemainsTrainedOnContemporaryPair=True,independentAbsoluteFluxValidation=False,
        nativeExecutions=0,scientificClosure=False)


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
