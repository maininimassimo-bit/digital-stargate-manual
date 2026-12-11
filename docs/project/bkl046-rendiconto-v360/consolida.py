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
    assert raw.keys()=={"knowledge","ledger","profile","translation","dark_control"}
    knowledge,prior,profile,translation=(json.loads(raw[name]) for name in
                                        ("knowledge","ledger","profile","translation"))
    assert knowledge["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V359"
    assert prior["schema"]=="BKL046_RESIDUAL_LEDGER_V359" and prior["knowledgeSha256"]==digest(raw["knowledge"])
    assert prior["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    assert len(prior["axes"])==25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"])==19 and not prior["finalKnowledgeAccepted"]
    assert not knowledge["finalKnowledgeAccepted"] and not prior["completeGithubTransferVerified"]
    dark=json.loads(raw["dark_control"])
    assert profile["schema"]=="BKL046_ASI2600MC_CROSS_TILE_DIRECTIONAL_PEDESTAL_V1"
    assert profile["noTargetTileInFit"] and profile["wholePairsPerSeries"]==7 and profile["heldSplits"]==15120
    assert dark["schema"]=="BKL046_ASI2600MC_DIRECTIONAL_PEDESTAL_DARK_CONTROL_V1"
    assert dark["historicalDarkRowsReplayed"]==2520 and dark["varianceEstimatorIdenticalAcrossSeries"]
    assert translation["schema"]=="BKL046_CANON_IC1805_DIRECTIONAL_PEDESTAL_TRANSFER_V1"
    assert translation["historicalNonilluminatedRowsReplayed"]==2340 and not translation["physicallyMatchedDarkFlat"]
    assert not any(result[key] for result in (profile,translation,dark)
                   for key in ("scientificClosures","nativeExecutions","calibratedCoverageAccepted"))
    asi={}
    for axis in ("x","y"):
        models=profile["summary"][f"flat/3/{axis}"]
        assert models["allOtherTiles"]["exceedanceFraction"]==dark["summary"][f"flat/3/{axis}"]["otherTilesOnly"]["exceedanceFraction"]
        assert all(a<b<c for a,b,c in zip(models["sameSensorRow"]["wholePairFractions"],
                                         models["allOtherTiles"]["wholePairFractions"],
                                         models["sameSensorColumn"]["wholePairFractions"],strict=True))
        asi[axis]={name:row["exceedanceFraction"] for name,row in models.items()}
    models=translation["summary"]["flats/3"]["models"]
    assert len(models["sameSensorColumn"]["wholePairFractions"])==8
    assert all(value<models["allOtherTiles"]["wholePairFractions"][pair]
               for pair,value in models["sameSensorColumn"]["wholePairFractions"].items())
    canon={name:row["exceedanceFraction"] for name,row in models.items()}
    assert canon["sameSensorColumn"]<canon["allOtherTiles"]<canon["sameSensorRow"]
    evidence=dict(DirectionalFlatPedestalAcrossCameras=dict(
                    trackedAxes=["NOISE_FLUX/2","NOISE_FLUX/3","DIFFUSE_BACKGROUND/2"],
                    asiWholePairs=7,canonWholePairs=8,asiHalfPixelAboveNominalThreshold=asi,
                    canonHalfPixelAboveNominalThreshold=canon,identicalAcquisitionConditionsAcrossCameras=False,
                    directionTransferVerified=False,physicalCauseEstablished=False,formalCoverageVerified=False,
                    qhy695aPhysicalEvidenceAdded=False),
                  outstanding=["Original QHY695A calibration exposures and independent dose/clock monitor",
                    "Authentic R3 attestation and canonical signed trust chain before R4 admission",
                    "Native orientation, all seven scientific families, final knowledge and full GitHub transfer"])
    next_knowledge=dict(knowledge,schema="BKL046_KNOWLEDGE_INCREMENT_V360",baseVersion=359,
                          parentSha256=digest(raw["knowledge"]),incrementV360=evidence,sourcePinsV360=pins)
    data=encode(next_knowledge)
    ledger=dict(prior,schema="BKL046_RESIDUAL_LEDGER_V360",knowledgeSha256=digest(data),
                previousLedgerSha256=digest(raw["ledger"]),reconciliationV360=dict(
                    allScientificAxesPreserved=True,allOwnerCriteriaPreserved=True,evidence=evidence,sourcePins=pins))
    for key in prior.keys()-{"schema","knowledgeSha256","previousLedgerSha256"}:
        assert prior[key]==ledger[key],key
    output.mkdir()
    (output/"conoscenza-v360.json").write_bytes(data)
    (output/"rendiconto-v360.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))