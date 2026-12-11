"""Reconcile held noise, clock and local model controls without promoting scientific closures."""
from hashlib import sha1,sha256
import json
from pathlib import Path
from collections import Counter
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
    names=("knowledge","ledger","clock","tv4","wording","guard","models","archive")
    assert set(raw)==set(names)
    knowledge,prior,clock,tv4,wording,guard,models,archive=(json.loads(raw[name]) for name in names)
    assert knowledge["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V362"
    assert prior["schema"]=="BKL046_RESIDUAL_LEDGER_V362"
    assert digest(raw["knowledge"])==prior["knowledgeSha256"]
    assert prior["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    assert len(prior["axes"])==25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"])==19 and not prior["finalKnowledgeAccepted"]
    assert not knowledge["finalKnowledgeAccepted"] and not prior["completeGithubTransferVerified"]

    assert clock["schema"]=="BKL046_CAMERA_CLOCK_CHECK_VALIDATION_V1"
    assert not clock["physicalCapturePerformed"] and not clock["productionQualified"]
    positive=clock["clockFixture"]["positive"]
    assert positive["conditionalClockCheckPassed"] and not positive["externalClockTraceAuthenticated"]
    assert not positive["physicalQhy695aValidated"]
    flat_windows=sum(s["flatWindows"] for s in positive["sessions"].values())
    assert flat_windows==96 and len(clock["clockFixture"]["negative"])==7
    assert clock["cameraFixture"]["syntheticFITS"]==192

    assert tv4["schema"]=="BKL046_TV4_RED_DIRECTIONAL_PEDESTAL_TRANSFER_V1"
    assert tv4["historicalReportExact"] and tv4["flatHeldExposuresMs"]==[33.5,303.5]
    assert len(tv4["details"])==144 and tv4["biasPairs"]==2
    coverage=[]
    for exposure in tv4["flatHeldExposuresMs"]:
        rows=[row for row in tv4["details"] if row["role"]=="heldout"
              and row["integrationMs"]==exposure and row["phaseYX"]==[0.5,0.5]]
        assert len(rows)==9 and sum(r["samples"] for r in rows)==7056
        counts={key:sum(r["metrics"][key]["thresholdCount"] for r in rows)
                for key in ("none","allOtherTiles","sameSensorRow","sameSensorColumn")}
        coverage.append(dict(integrationMs=exposure,samples=7056,thresholdCounts=counts))
    assert [r["thresholdCounts"]["sameSensorRow"]-r["thresholdCounts"]["allOtherTiles"]
            for r in coverage]==[-1,1]

    assert wording["sourceCases"]==12 and wording["changedPairedDecisions"]==14
    assert not wording["productionRiskEstimated"]
    assert guard["schema"]=="BKL046_LOCAL_MISSING_OPERAND_AUDIT_V1"
    assert guard["originCounts"]=={"LOCAL_MODEL":48,"MISSING_OPERAND_GUARD":24}
    assert guard["completeCaseLabelChanges"]==0 and guard["missingCaseLabelChanges"]==18
    assert models["schema"]=="BKL046_LOCAL_MODEL_ASSET_AB_RESULT_V1" and models["modelCases"]==48
    assert models["baselineResultSha256"]==guard["reportsSha256"]["guarded"]
    assert models["lookupAbstentions"]==24 and models["independentConfirmatoryUnits"]==0
    assert guard["independentConfirmatoryUnits"]==0 and models["paidProviderCalls"]==0
    scores={name:sum(row[name]["correct"] for row in models["summary"].values())
            for name in ("baseline","candidate")}
    assert scores=={"baseline":29,"candidate":14}

    assert archive["schema"]=="BKL046_V67_ARCHIVE_REPLAY_H_RESULT_V1" and archive["archiveCount"]==8
    for report in (positive,tv4,models,archive):
        assert report["nativeExecutions"]==report["scientificClosures"]==0
    evidence=dict(clock=dict(conditionalSyntheticWindows=flat_windows,syntheticFITS=192,
                            negativeCases=clock["clockFixture"]["negative"],
                            physicalCapturePerformed=False,externalClockTraceAuthenticated=False),
                  directionalNoise=dict(axes=["NOISE_FLUX/2","NOISE_FLUX/3","DIFFUSE_BACKGROUND/2"],
                            independentInstrumentSeries="TV4 RED MRI",
                            heldFlatCoverage=coverage,nominalCoverageQualified=False),
                  decisionBehavior=dict(axes=["VERSION_BACKEND/1","VERSION_BACKEND/2","VERSION_BACKEND/3"],
                            pairedLabelsChangedByRepresentation=14,guardedOriginCounts=guard["originCounts"],
                            completeDecisionLabelsChangedByGuard=0,correctByModel=scores,modelRequests=48,
                            independentConfirmatoryUnits=0,productionRiskEstimated=False),
                  archivalReplay=dict(archiveCount=archive["archiveCount"],
                            reproducedLedgerSha256=archive["reproducedLedgerSHA256"],
                            completeGithubTransferVerified=False),
                  outstanding=["Acquire original QHY695A data with synchronized and independently measured dose",
                    "Qualify independent noise coverage, decision populations and all other open scientific axes",
                    "Verify owner-attested trust and obtain R4 admission before native orientation"])
    next_knowledge=dict(knowledge,schema="BKL046_KNOWLEDGE_INCREMENT_V363",baseVersion=362,
                          parentSha256=digest(raw["knowledge"]),incrementV363=evidence,sourcePinsV363=pins)
    data=encode(next_knowledge)
    ledger=dict(prior,schema="BKL046_RESIDUAL_LEDGER_V363",knowledgeSha256=digest(data),
                previousLedgerSha256=digest(raw["ledger"]),reconciliationV363=dict(
                    allScientificAxesPreserved=True,allOwnerCriteriaPreserved=True,evidence=evidence,sourcePins=pins))
    for key in prior.keys()-{"schema","knowledgeSha256","previousLedgerSha256"}:
        assert prior[key]==ledger[key],key
    output.mkdir()
    (output/"conoscenza-v363.json").write_bytes(data)
    (output/"rendiconto-v363.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))