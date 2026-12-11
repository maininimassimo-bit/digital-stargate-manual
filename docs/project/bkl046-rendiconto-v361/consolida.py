"""Preserve BKL-046 and reconcile the M20 ZTF companion studies."""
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
    assert raw.keys()=={"knowledge","ledger","centroid","joint"}
    knowledge,prior,centroid,joint=(json.loads(raw[name]) for name in
                                     ("knowledge","ledger","centroid","joint"))
    assert knowledge["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V360"
    assert prior["schema"]=="BKL046_RESIDUAL_LEDGER_V360"
    assert prior["knowledgeSha256"]==digest(raw["knowledge"])
    assert prior["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    assert len(prior["axes"])==25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"])==19 and not prior["finalKnowledgeAccepted"]
    assert not knowledge["finalKnowledgeAccepted"] and not prior["completeGithubTransferVerified"]
    assert centroid["schema"]=="BKL046_ZTF_M20_BLEND_OBSERVED_CENTROID_SCALE_V1"
    assert centroid["referenceFoldMedians"]==40 and centroid["medianIsolatedCentroidScalePixels"]==0.1
    assert not centroid["crowdedCentroidDistributionMeasured"] and centroid["historicalReplayExact"]
    assert joint["schema"]=="BKL046_ZTF_M20_COMPANION_SHIFT_WIDTH_V1"
    assert joint["allCentroidOnlyRowsExact"]==1080 and joint["detailedRows"]==3240
    assert not joint["crowdedWidthDistributionVerified"]
    assert all(result[key]==0 for result in (centroid,joint) for key in ("nativeExecutions","scientificClosures"))
    summary=joint["summary"]
    assert len(summary)==216
    near=[row for row in summary if abs(row["companionOffsetPixels"])<=0.2]
    assert near and all(row["falseFaintTarget"]==0 for row in near)
    selected={}
    for offset in (0.2,0.5):
        rows=sorted((row for row in summary if row["side"]=="dark" and row["separationArcsec"]==2
                 and row["magnitude"]==19.75 and row["companionOffsetPixels"]==offset),
                 key=lambda row:row["companionWidthFactor"])
        assert [row["companionWidthFactor"] for row in rows]==[0.9,1,1.1]
        assert all(row["eligibleScenes"]==600 for row in rows)
        selected[str(offset)]=rows
    assert [row["bothAboveThreshold"] for row in selected["0.2"]]==[557,538,471]
    assert [row["falseFaintTarget"] for row in selected["0.5"]]==[44,26,4]
    evidence=dict(m20CrowdedCompanionSensitivity=dict(
        trackedAxes=["PSF_PIXEL/3","PSF_PIXEL/4"],isolatedReferenceFoldMedians=40,
        isolatedCentroidScalePixels=centroid["medianIsolatedCentroidScalePixels"],
        crowdedCentroidDistributionMeasured=False,crowdedWidthDistributionVerified=False,
        historicalRowsReplayed=1080,simulatedCasesWithinPointTwoPixels=len(near),
        falseFaintTargetsWithinPointTwoPixels=sum(row["falseFaintTarget"] for row in near),
        darkTwoArcsecMagnitude19p75=selected),
        outstanding=["Measure position and empirical PSF on independent observed crowded sources",
          "Verify the signed trust chain and obtain R4 admission before native orientation",
          "Complete native controls and independent scientific validation for the seven open families"])
    next_knowledge=dict(knowledge,schema="BKL046_KNOWLEDGE_INCREMENT_V361",baseVersion=360,
                          parentSha256=digest(raw["knowledge"]),incrementV361=evidence,sourcePinsV361=pins)
    data=encode(next_knowledge)
    ledger=dict(prior,schema="BKL046_RESIDUAL_LEDGER_V361",knowledgeSha256=digest(data),
                previousLedgerSha256=digest(raw["ledger"]),reconciliationV361=dict(
                    allScientificAxesPreserved=True,allOwnerCriteriaPreserved=True,evidence=evidence,sourcePins=pins))
    for key in prior.keys()-{"schema","knowledgeSha256","previousLedgerSha256"}:
        assert prior[key]==ledger[key],key
    output.mkdir()
    (output/"conoscenza-v361.json").write_bytes(data)
    (output/"rendiconto-v361.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))