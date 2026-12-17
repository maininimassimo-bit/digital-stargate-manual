"""Preserve BKL-046 and reconcile the M8 Gaia continuum profile and astrometry controls."""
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
    assert raw.keys()=={"knowledge","ledger","profile","translation","reconstruction","replay"}
    knowledge,prior,profile,translation=(json.loads(raw[name]) for name in
                                        ("knowledge","ledger","profile","translation"))
    assert knowledge["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V358"
    assert prior["schema"]=="BKL046_RESIDUAL_LEDGER_V358" and prior["knowledgeSha256"]==digest(raw["knowledge"])
    assert prior["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    assert len(prior["axes"])==25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"])==19 and not prior["finalKnowledgeAccepted"]
    assert not knowledge["finalKnowledgeAccepted"] and not prior["completeGithubTransferVerified"]
    reconstruction,replay=(json.loads(raw[name]) for name in ("reconstruction","replay"))
    assert profile["schema"]=="BKL046_ASI2600MC_LOCAL_PEDESTAL_TRANSFER_V1"
    assert profile["heldSplits"]==5040 and profile["wholeExposurePairs"]==7
    assert profile["fullyReplayedJointBaseline"] and not profile["calibratedCoverageAccepted"]
    assert translation["schema"]=="BKL046_ASI2600MC_PEDESTAL_AND_VARIANCE_CHECK_V1"
    assert translation["heldCases"]==1260 and translation["chronologicalFlatPairs"]==7 and translation["lightLevels"]==1
    assert not translation["calibratedCoverageAccepted"] and not translation["doseLinearityQualified"]
    assert not any(result[key] for result in (profile,translation,replay) for key in ("scientificClosures","nativeExecutions"))
    assert reconstruction["schema"]=="BKL046_M8_MUSE_RECONSTRUCTION_V1"
    assert reconstruction["blobs"]==219 and len(reconstruction["verifiedTrees"])==40
    assert reconstruction["fitsEntriesVerifiedByArchiveAudit"]==10 and not reconstruction["wholeMilestoneReconstructed"]
    assert replay["snapshotCommit"]==reconstruction["commit"] and replay["replayCompleteForScope"]
    assert not replay["wholeMilestoneReplayed"] and len(replay["replayed"])==3
    assert all(row["expectedSha256"]==row["observedSha256"] for row in replay["replayed"])
    x,y=(profile["groups"][f"3-{axis}"] for axis in ("x","y"))
    values=lambda group:{name:row["exceedanceFraction"] for name,row in group.items()}
    xx,yy=values(x),values(y)
    assert xx["localPlane"]<xx["localMedian"]<xx["otherTilesOnly"]
    assert yy["localMedian"]<yy["otherTilesOnly"]<yy["localPlane"]
    evidence=dict(ASI2600MCLocalBackgroundAndVariance=dict(trackedAxes=["NOISE_FLUX/2","NOISE_FLUX/3","DIFFUSE_BACKGROUND/2"],
                    archivedFlatPairs=7,heldSplits=5040,halfPixelAboveNominalThresholdX=xx,halfPixelAboveNominalThresholdY=yy,
                    formalCoverageVerified=False,independentDoseSeries=False,qhy695aPhysicalEvidenceAdded=False),
                  M8ArchiveReplay=dict(files=219,gitTrees=40,publicFitsVerified=10,measurementsReplayed=3,
                    fullMilestoneTransferVerified=False,gitCommit=reconstruction["commit"]),
                  outstanding=["Original QHY695A calibration exposures and independent dose/clock monitor",
                    "Authentic R3 attestation and canonical signed trust chain before R4 admission",
                    "Native orientation, all seven scientific families, final knowledge and full GitHub transfer"])
    next_knowledge=dict(knowledge,schema="BKL046_KNOWLEDGE_INCREMENT_V359",baseVersion=358,
                          parentSha256=digest(raw["knowledge"]),incrementV359=evidence,sourcePinsV359=pins)
    data=encode(next_knowledge)
    ledger=dict(prior,schema="BKL046_RESIDUAL_LEDGER_V359",knowledgeSha256=digest(data),
                previousLedgerSha256=digest(raw["ledger"]),reconciliationV359=dict(
                    allScientificAxesPreserved=True,allOwnerCriteriaPreserved=True,evidence=evidence,sourcePins=pins))
    for key in prior.keys()-{"schema","knowledgeSha256","previousLedgerSha256"}:
        assert prior[key]==ledger[key],key
    output.mkdir()
    (output/"conoscenza-v359.json").write_bytes(data)
    (output/"rendiconto-v359.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))