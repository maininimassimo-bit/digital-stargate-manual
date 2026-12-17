"""Preserve BKL-046 and reconcile the raw-cube M8 registration sensitivity tests."""
from hashlib import sha1,sha256
import json
from pathlib import Path
from statistics import median
import sys


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def summarize(report, angular):
    assert not any(report[key] for key in ("scientificClosures","nativeExecutions","heldOutcomesUsedForFit"))
    assert not report["effectivePsfMeasured" if angular else "exactPsfQualified"]
    assert len(report["pairs"])==3
    endpoint="NB659Lines" if angular else "allLines"
    data=[]
    for pair in report["pairs"]:
        folds=[r for g in pair["grids"] for r in g["cases" if angular else "folds"]]
        active=[r["models" if angular else "joint"] for r in folds if r["status"]=="EVALUATED"]
        summary={}
        for model in ("shift","gain","shiftGain"):
            values=[a[model]["held"][endpoint]["rmsRatioToIdentity"] for a in active
                    if a[model]["status"]=="EVALUATED"]
            assert all(value is not None for value in values)
            summary[model]=dict(tests=len(values),improved=sum(r<1 for r in values),
                                medianRmsRatio=median(values) if values else None)
        data.append(dict(left=pair["left"],right=pair["right"],folds=len(folds),
                         evaluated=len(active),scope=endpoint,models=summary))
    assert [row["folds"] for row in data]==[8,8,8] and [row["evaluated"] for row in data]==[4,4,0]
    return data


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
    assert raw.keys()=={"knowledge","ledger","spectral","blur","angular"}
    knowledge,prior,spectral,blur,angular=(json.loads(raw[name]) for name in
                                         ("knowledge","ledger","spectral","blur","angular"))
    assert knowledge["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V349"
    assert prior["schema"]=="BKL046_RESIDUAL_LEDGER_V349" and prior["knowledgeSha256"]==digest(raw["knowledge"])
    assert prior["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    assert len(prior["axes"])==25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"])==19 and not prior["finalKnowledgeAccepted"]
    assert not knowledge["finalKnowledgeAccepted"] and not prior["completeGithubTransferVerified"]
    waves,sky=summarize(spectral,False),summarize(angular,True)
    assert [(row["left"],row["right"]) for row in waves]==[(row["left"],row["right"]) for row in sky]
    assert blur["exploratory"] and len(blur["rows"])==8 and not blur["blurFittedToHeldData"]
    assert blur["pairedSpectraSha256"]==spectral["pairedSpectraSha256"]
    blur_wins=[sum(entry["blurRmsRatio"]<entry["shiftRmsRatio"] for entry in blur["rows"]
                   if entry["right"]==row["right"]) for row in waves[:2]]
    assert blur_wins==[0,2]
    evidence=dict(M8RegistrationTests=dict(trackedAxes=["FILTER_COLOR/4","DIFFUSE_BACKGROUND/1","PSF_PIXEL/3"],
           spectralHeldBlocks=waves,angularHeldBlocks=sky,blurOutperformedShiftByAssessablePair=blur_wins,
           evaluatedFoldsPerTest=8,spatialFoldsShareSky=True,absoluteCorrectionIdentified=False,
           scientificClosures=0,nativeExecutions=0),
           outstanding=["Independently measured PSF and throughput; disambiguate reduction and spatial effects",
              "Authentic R3 attestation and canonical signed trust chain before R4 admission",
              "Native Orion/M20 orientation, seven scientific families, final knowledge and full GitHub transfer"])
    next_knowledge=dict(knowledge,schema="BKL046_KNOWLEDGE_INCREMENT_V350",baseVersion=349,
                        parentSha256=digest(raw["knowledge"]),incrementV350=evidence,sourcePinsV350=pins)
    data=encode(next_knowledge)
    ledger=dict(prior,schema="BKL046_RESIDUAL_LEDGER_V350",knowledgeSha256=digest(data),
                previousLedgerSha256=digest(raw["ledger"]),reconciliationV350=dict(
                    allScientificAxesPreserved=True,allOwnerCriteriaPreserved=True,evidence=evidence,sourcePins=pins))
    for key in prior.keys()-{"schema","knowledgeSha256","previousLedgerSha256"}:
        assert prior[key]==ledger[key],key
    output.mkdir()
    (output/"conoscenza-v350.json").write_bytes(data)
    (output/"rendiconto-v350.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))