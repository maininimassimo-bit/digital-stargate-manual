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
    assert knowledge["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V354"
    assert prior["schema"]=="BKL046_RESIDUAL_LEDGER_V354" and prior["knowledgeSha256"]==digest(raw["knowledge"])
    assert prior["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    assert len(prior["axes"])==25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"])==19 and not prior["finalKnowledgeAccepted"]
    assert not knowledge["finalKnowledgeAccepted"] and not prior["completeGithubTransferVerified"]
    assert profile["schema"]=="BKL046_M8_MUSE_HELD_CONTINUUM_CORE_V1"
    assert translation["schema"]=="BKL046_M8_MUSE_FIXED_GAUSSIAN_WINGS_V1"
    assert profile["product"]==translation["product"]
    assert len(profile["heldWavelengthsAirAngstrom"])==translation["heldChannels"]==17
    assert profile["heldSpectralCriterionMet"] and profile["consistentStarCores"]==4
    assert profile["evaluatedHeldControls"]==10 and profile["passingHeldControls"]==0
    assert not any(result[key] for result in (profile,translation)
                   for key in ("scientificClosures","nativeExecutions","diffusePsfVerified"))
    stars=[row for row in translation["rows"] if row["status"]=="EVALUATED"]
    assert [row["sourceId"] for row in stars]==[row["sourceId"] for row in profile["rows"] if row["agreesWithPrior"]]
    assert len(stars)==4 and all(len(row["controls"])==2 and all(c["status"]=="EVALUATED" for c in row["controls"]) for row in stars)
    ranges=[]
    beyond=[]
    for i in range(2):
        residuals=[row["wingResidualPerStarModelCore"][i] for row in stars]
        ranges.append([min(residuals),max(residuals)])
        beyond.append([row["sourceId"] for row in stars if row["wingResidualPerStarModelCore"][i]>
                       max(abs(c["wingResidualPerStarModelCore"][i]) for c in row["controls"])])
    assert len(beyond[0])==1 and beyond[0]==beyond[1]
    evidence=dict(M8GaiaHeldCoresAndWings=dict(trackedAxes=["PSF_PIXEL/3","FILTER_COLOR/3"], product=profile["product"],
                    heldChannels=17, heldSpectralCriterionMet=True, consistentStarCores=4,
                    sameExposure=True, evaluatedSpectralControls=10, passingSpectralControls=0,
                    evaluatedWingControls=8, residualRangePerModelCore=ranges,
                    sourcesAboveBothLocalControlsByAnnulus=[len(row) for row in beyond],
                    diffusePsfVerified=False, absoluteAstrometryVerified=False, scientificClosures=0,nativeExecutions=0),
                    outstanding=["Test stellar core width and wings on independent data and at diffuse comparison locations",
                        "Authentic R3 attestation and canonical signed trust chain before R4 admission",
                        "Native Orion/M20 orientation, seven scientific families, final knowledge and full GitHub transfer"])
    next_knowledge=dict(knowledge,schema="BKL046_KNOWLEDGE_INCREMENT_V355",baseVersion=354,
                          parentSha256=digest(raw["knowledge"]),incrementV355=evidence,sourcePinsV355=pins)
    data=encode(next_knowledge)
    ledger=dict(prior,schema="BKL046_RESIDUAL_LEDGER_V355",knowledgeSha256=digest(data),
                previousLedgerSha256=digest(raw["ledger"]),reconciliationV355=dict(
                    allScientificAxesPreserved=True,allOwnerCriteriaPreserved=True,evidence=evidence,sourcePins=pins))
    for key in prior.keys()-{"schema","knowledgeSha256","previousLedgerSha256"}:
        assert prior[key]==ledger[key],key
    output.mkdir()
    (output/"conoscenza-v355.json").write_bytes(data)
    (output/"rendiconto-v355.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))