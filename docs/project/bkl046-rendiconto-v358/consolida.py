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
    assert raw.keys()=={"knowledge","ledger","profile","translation","reserve","earlier_wings"}
    knowledge,prior,profile,translation=(json.loads(raw[name]) for name in
                                        ("knowledge","ledger","profile","translation"))
    assert knowledge["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V357"
    assert prior["schema"]=="BKL046_RESIDUAL_LEDGER_V357" and prior["knowledgeSha256"]==digest(raw["knowledge"])
    assert prior["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    assert len(prior["axes"])==25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"])==19 and not prior["finalKnowledgeAccepted"]
    assert not knowledge["finalKnowledgeAccepted"] and not prior["completeGithubTransferVerified"]
    reserve,earlier=(json.loads(raw[name]) for name in ("reserve","earlier_wings"))
    assert profile["schema"]=="BKL046_M8_MUSE_WIDTH_FLOOR_DIAGNOSTIC_V1"
    assert profile["acceptedShiftedCores"]==2 and len(profile["synthetic"])==3
    assert reserve["schema"]=="BKL046_M8_MUSE_AUG24_RESERVE_CORE_RESULT_V1"
    assert reserve["limitedPointingCriterionMet"] and reserve["combinedAcceptedCores"]==3
    assert reserve["combinedEvaluatedControls"]==6 and reserve["combinedPassingControls"]==0
    assert reserve["fixedEastNorthArcsec"]==profile["fixedEastNorthArcsec"]
    assert earlier["schema"]=="BKL046_M8_MUSE_FIXED_GAUSSIAN_WINGS_V1"
    assert translation["schema"]=="BKL046_M8_MUSE_AUG24_WING_TEST_V1" and translation["blueFitFrozen"]
    assert earlier["product"]!=translation["product"] and len(translation["rows"])==3
    assert not any(result[key] for result in (profile,reserve,earlier,translation)
                   for key in ("scientificClosures","nativeExecutions"))
    assert not any((profile["diffusePsfVerified"],reserve["relativeDiffusePsfVerified"],
                    earlier["diffusePsfVerified"],translation["relativeDiffusePsfVerified"]))
    cores={row["sourceId"]:row["shifted"]["blue"]["gaussianFwhmArcsec"] for row in [*profile["rows"],*reserve["newRows"]]}
    assert len(cores)==3 and translation["heldPlaneCount"]==17
    for row in translation["rows"]:
        assert row["fitFwhmArcsec"]==cores[row["sourceId"]] and row["status"]=="EVALUATED"
        assert len(row["controls"])==2 and all(c["status"]=="EVALUATED" for c in row["controls"])
    ranges=[]
    beyond=[]
    for i in range(2):
        residuals=[row["wingResidualPerStarModelCore"][i] for row in translation["rows"]]
        ranges.append([min(residuals),max(residuals)])
        beyond.append(sum(row["exceedsBothControlMagnitudes"][i] for row in translation["rows"]))
    assert beyond==[1,0]
    evidence=dict(M8August24CompactCoresAndWings=dict(trackedAxes=["PSF_PIXEL/3","FILTER_COLOR/3"], product=translation["product"],
                    acceptedCores=3,measuredCoreFwhmArcsec=[min(cores.values()),max(cores.values())],
                    compactPointingCriteriaMet=True,heldWingPlanes=17,wingControls=6,
                    wingResidualRangesPerModelCore=ranges,aboveBothLocalControls=beyond,
                    crossExposureTransferVerified=False,relativeDiffusePsfVerified=False,
                    scientificClosures=0,nativeExecutions=0),
                    outstanding=["Test cross-exposure transfer and qualify PSF in the actual diffuse overlap region",
                        "Authentic R3 attestation and canonical signed trust chain before R4 admission",
                        "Native Orion/M20 orientation, seven scientific families, final knowledge and full GitHub transfer"])
    next_knowledge=dict(knowledge,schema="BKL046_KNOWLEDGE_INCREMENT_V358",baseVersion=357,
                          parentSha256=digest(raw["knowledge"]),incrementV358=evidence,sourcePinsV358=pins)
    data=encode(next_knowledge)
    ledger=dict(prior,schema="BKL046_RESIDUAL_LEDGER_V358",knowledgeSha256=digest(data),
                previousLedgerSha256=digest(raw["ledger"]),reconciliationV358=dict(
                    allScientificAxesPreserved=True,allOwnerCriteriaPreserved=True,evidence=evidence,sourcePins=pins))
    for key in prior.keys()-{"schema","knowledgeSha256","previousLedgerSha256"}:
        assert prior[key]==ledger[key],key
    output.mkdir()
    (output/"conoscenza-v358.json").write_bytes(data)
    (output/"rendiconto-v358.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))