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
    assert knowledge["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V351"
    assert prior["schema"]=="BKL046_RESIDUAL_LEDGER_V351" and prior["knowledgeSha256"]==digest(raw["knowledge"])
    assert prior["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    assert len(prior["axes"])==25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"])==19 and not prior["finalKnowledgeAccepted"]
    assert not knowledge["finalKnowledgeAccepted"] and not prior["completeGithubTransferVerified"]
    assert profile["qualifiedPointings"]==0 and not profile["empiricallyMatchedDiffusePsf"]
    assert translation["parentResultSha256"]==digest(raw["profile"])
    assert translation["exploratory"] and not translation["heldOutcomesUsedForFit"]
    assert not translation["empiricalPsfQualified"] and not translation["absoluteAstrometryCorrected"]
    assert not any(result[key] for result in (profile,translation) for key in ("scientificClosures","nativeExecutions"))
    assert profile["pointings"].keys()==translation["pointings"].keys()
    stars=[row for pointing in profile["pointings"].values() for row in pointing["rows"]]
    pooled=Counter(row["passbands"]["pooled"]["status"] for row in stars)
    assert pooled=={"REJECT_CENTROID_BOUND":4,"REJECT_EDGE":3,"REJECT_SIGNAL":3}
    assert not any(star["stableSource"] for star in stars)
    cases=[row for pointing in translation["pointings"].values() for row in pointing["cases"]]
    held=Counter(row["status"] for row in cases)
    assert held=={"REFUSED_HELD_CORE":4,"INSUFFICIENT_TRAINING_SUPPORT":6}
    identified=[row for row in cases if row.get("heldShiftedContrast") is not None]
    assert len(identified)==3 and all(row["heldShiftedContrast"]>row["heldNominalContrast"] for row in identified)
    assert all(row["heldProfiles"]["pooled"]["gaiaOffsetArcsec"][1]==-0.6 for row in identified)
    assert not any(group["pointingTranslationSupported"] for group in translation["pointings"].values())
    evidence=dict(M8GaiaCore=dict(trackedAxes=["PSF_PIXEL/3","FILTER_COLOR/3"],sourceAttempts=len(stars),
                    pooledRejections=dict(pooled),noStableSources=True,translationsExplored=True,
                    heldOutcomeCounts=dict(held),heldContrastIncreasedButCentroidsStillAtLimit=len(identified),
                    measuredPointingPsf=False,verifiedAstrometry=False,scientificClosures=0,nativeExecutions=0),
                    outstanding=["Acquire independent astrometric and PSF anchors with sufficient support",
                        "Authentic R3 attestation and canonical signed trust chain before R4 admission",
                        "Native Orion/M20 orientation, seven scientific families, final knowledge and full GitHub transfer"])
    next_knowledge=dict(knowledge,schema="BKL046_KNOWLEDGE_INCREMENT_V352",baseVersion=351,
                          parentSha256=digest(raw["knowledge"]),incrementV352=evidence,sourcePinsV352=pins)
    data=encode(next_knowledge)
    ledger=dict(prior,schema="BKL046_RESIDUAL_LEDGER_V352",knowledgeSha256=digest(data),
                previousLedgerSha256=digest(raw["ledger"]),reconciliationV352=dict(
                    allScientificAxesPreserved=True,allOwnerCriteriaPreserved=True,evidence=evidence,sourcePins=pins))
    for key in prior.keys()-{"schema","knowledgeSha256","previousLedgerSha256"}:
        assert prior[key]==ledger[key],key
    output.mkdir()
    (output/"conoscenza-v352.json").write_bytes(data)
    (output/"rendiconto-v352.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))