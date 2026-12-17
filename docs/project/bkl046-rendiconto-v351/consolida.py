"""Preserve BKL-046 and reconcile the M8 Gaussian PSF sensitivity controls."""
from hashlib import sha1,sha256
import json
from pathlib import Path
from statistics import median
import sys


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def main(root,output):
    pins=json.loads((root/"fonti.json").read_bytes())
    raw={}
    for pin in pins:
        name=pin["name"]
        assert name not in raw and pin["file"]==name+".json"
        data=(root/"fonti"/pin["file"]).read_bytes()
        assert (len(data),digest(data),sha1(f"blob {len(data)}\0".encode()+data).hexdigest())==(
            pin["bytes"],pin["sha256"],pin["gitBlob"]),name
        raw[name]=data
    assert raw.keys()=={"knowledge","ledger","unsupported","strips"}
    knowledge,prior,unsupported,strips=(json.loads(raw[name]) for name in
                                        ("knowledge","ledger","unsupported","strips"))
    assert knowledge["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V350"
    assert prior["schema"]=="BKL046_RESIDUAL_LEDGER_V350" and prior["knowledgeSha256"]==digest(raw["knowledge"])
    assert prior["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    assert len(prior["axes"])==25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"])==19 and not prior["finalKnowledgeAccepted"]
    assert not knowledge["finalKnowledgeAccepted"] and not prior["completeGithubTransferVerified"]
    for result in (unsupported,strips):
        assert len(result["pairs"])==3 and not any(result[key] for key in
            ("scientificClosures","nativeExecutions","heldOutcomesUsedForFit","effectivePsfMeasured"))
        assert sum(len(g["cases"]) for pair in result["pairs"] for g in pair["grids"])==24
    assert not any(case["status"]=="EVALUATED" for pair in unsupported["pairs"]
                   for g in pair["grids"] for case in g["cases"])
    assert strips["parentInsufficientResultSha256"]==digest(raw["unsupported"])
    assert strips["exploratoryRebin"] and strips["trainTestStencilsDisjoint"]
    pairs=[]
    for pair in strips["pairs"]:
        folds=[case for grid in pair["grids"] for case in grid["cases"] if case["status"]=="EVALUATED"]
        metrics={}
        for model in ("gain","blurLeft","blurRight","blurEitherGain"):
            fitted=[f["models"][model] for f in folds if f["models"][model]["status"]=="EVALUATED"]
            ratios=[item["held"]["NB659Lines"]["rmsRatioToIdentity"] for item in fitted]
            metrics[model]=dict(tests=len(ratios),improved=sum(r<1 for r in ratios),
                                medianRmsRatio=median(ratios) if ratios else None,
                                selectedSigmas=[item["blur"]["sigmaArcsec"] for item in fitted])
        pairs.append(dict(left=pair["left"],right=pair["right"],evaluated=len(folds),models=metrics))
    assert [row["evaluated"] for row in pairs]==[2,4,0]
    assert all(row["models"]["blurRight"]["improved"]==row["evaluated"] for row in pairs)
    assert all(value==1 for row in pairs for value in row["models"]["blurRight"]["selectedSigmas"])
    evidence=dict(M8PsfSensitivity=dict(trackedAxes=["PSF_PIXEL/3","FILTER_COLOR/3"],
                    fixedFourArcsecondBlocksEvaluated=0,exploratoryTwoArcsecondBlocksEvaluated=6,
                    heldStencilSeparationVerified=True,retainedCases=pairs,empiricalPsfMeasured=False,
                    scientificClosures=0,nativeExecutions=0),
                    outstanding=["Measure the effective PSF independently and verify throughput and reduction effects",
                        "Authentic R3 attestation and canonical signed trust chain before R4 admission",
                        "Native Orion/M20 orientation, seven scientific families, final knowledge and full GitHub transfer"])
    next_knowledge=dict(knowledge,schema="BKL046_KNOWLEDGE_INCREMENT_V351",baseVersion=350,
                          parentSha256=digest(raw["knowledge"]),incrementV351=evidence,sourcePinsV351=pins)
    data=encode(next_knowledge)
    ledger=dict(prior,schema="BKL046_RESIDUAL_LEDGER_V351",knowledgeSha256=digest(data),
                previousLedgerSha256=digest(raw["ledger"]),reconciliationV351=dict(
                    allScientificAxesPreserved=True,allOwnerCriteriaPreserved=True,evidence=evidence,sourcePins=pins))
    for key in prior.keys()-{"schema","knowledgeSha256","previousLedgerSha256"}:
        assert prior[key]==ledger[key],key
    output.mkdir()
    (output/"conoscenza-v351.json").write_bytes(data)
    (output/"rendiconto-v351.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))