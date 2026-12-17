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
    assert raw.keys()=={"knowledge","ledger","profile","translation"}
    knowledge,prior,profile,translation=(json.loads(raw[name]) for name in
                                        ("knowledge","ledger","profile","translation"))
    assert knowledge["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V352"
    assert prior["schema"]=="BKL046_RESIDUAL_LEDGER_V352" and prior["knowledgeSha256"]==digest(raw["knowledge"])
    assert prior["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    assert len(prior["axes"])==25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"])==19 and not prior["finalKnowledgeAccepted"]
    assert not knowledge["finalKnowledgeAccepted"] and not prior["completeGithubTransferVerified"]
    assert profile["qualifiedPointings"]==0 and not profile["empiricallyMatchedDiffusePsf"]
    assert translation["cohortIdsDisjoint"] and not translation["offsetFitOnNewCohort"]
    assert not any(result[key] for result in (profile,translation) for key in ("scientificClosures","nativeExecutions"))
    assert profile["pointings"].keys()==translation["pointings"].keys()
    stars=[row for pointing in profile["pointings"].values() for row in pointing["rows"]]
    pooled=Counter(row["passbands"]["pooled"]["status"] for row in stars)
    assert pooled=={"REJECT_CENTROID_BOUND":5,"REJECT_SIGNAL":4}
    assert len({row["sourceId"] for row in stars})==9 and not any(row["stableSource"] for row in stars)
    assert sum(point["evaluatedControls"] for point in profile["pointings"].values())==17
    assert not any(point["stableControls"] for point in profile["pointings"].values())
    supported=[point for point in translation["pointings"].values() if point["fixedOffsetEastNorthArcsec"] is not None]
    assert len(supported)==1
    field=supported[0]
    assert field["fixedOffsetEastNorthArcsec"]==[0.75,-0.5] and len(field["earlierFits"])==4
    assert field["evaluatedControls"]==10 and not field["stableControls"] and not field["independentStableSources"]
    for row in field["profiles"]:
        assert row["nominal"]["pooled"]["status"]==row["shifted"]["pooled"]["status"]=="REJECT_CENTROID_BOUND"
        assert row["shifted"]["pooled"]["gaiaOffsetArcsec"][1]==-0.60
    assert len(field["profiles"])==5
    evidence=dict(M8GaiaIndependentCohort=dict(trackedAxes=["PSF_PIXEL/3","FILTER_COLOR/3"],sourceAttempts=len(stars),
                    pooledRejections=dict(pooled),noStableSources=True,nominalEvaluatedControls=17,
                    transferEvaluatedControls=10,stableControls=0,fixedOffsetEastNorthArcsec=[0.75,-0.5],
                    heldSourcesStillAtLimit=5,productsWithoutSufficientEarlierFits=2,
                    measuredPointingPsf=False,verifiedAstrometry=False,scientificClosures=0,nativeExecutions=0),
                    outstanding=["Independent astrometric and PSF anchors with sufficient support",
                        "Authentic R3 attestation and canonical signed trust chain before R4 admission",
                        "Native Orion/M20 orientation, seven scientific families, final knowledge and full GitHub transfer"])
    next_knowledge=dict(knowledge,schema="BKL046_KNOWLEDGE_INCREMENT_V353",baseVersion=352,
                          parentSha256=digest(raw["knowledge"]),incrementV353=evidence,sourcePinsV353=pins)
    data=encode(next_knowledge)
    ledger=dict(prior,schema="BKL046_RESIDUAL_LEDGER_V353",knowledgeSha256=digest(data),
                previousLedgerSha256=digest(raw["ledger"]),reconciliationV353=dict(
                    allScientificAxesPreserved=True,allOwnerCriteriaPreserved=True,evidence=evidence,sourcePins=pins))
    for key in prior.keys()-{"schema","knowledgeSha256","previousLedgerSha256"}:
        assert prior[key]==ledger[key],key
    output.mkdir()
    (output/"conoscenza-v353.json").write_bytes(data)
    (output/"rendiconto-v353.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))