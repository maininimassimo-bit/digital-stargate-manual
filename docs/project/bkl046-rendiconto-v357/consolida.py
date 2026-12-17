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
    assert raw.keys()=={"knowledge","ledger","profile","translation","geometry","pairs"}
    knowledge,prior,profile,translation=(json.loads(raw[name]) for name in
                                        ("knowledge","ledger","profile","translation"))
    assert knowledge["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V356"
    assert prior["schema"]=="BKL046_RESIDUAL_LEDGER_V356" and prior["knowledgeSha256"]==digest(raw["knowledge"])
    assert prior["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    assert len(prior["axes"])==25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"])==19 and not prior["finalKnowledgeAccepted"]
    assert not knowledge["finalKnowledgeAccepted"] and not prior["completeGithubTransferVerified"]
    from math import hypot
    from statistics import median

    geometry,pairs=(json.loads(raw[name]) for name in ("geometry","pairs"))
    assert profile["schema"]=="BKL046_M8_MUSE_MATCHED_KERNEL_SECOND_MOMENT_V1" and profile["sameSecondMoment"]
    assert abs(profile["nativeRealizedSigmaArcsec"]-profile["postMatchedRealizedSigmaArcsec"])<1e-12
    assert geometry["schema"]=="BKL046_M8_MUSE_GAIA_PAIR_GEOMETRY_V1" and len(geometry["pairs"])==36
    assert not geometry["scienceImagesRead"] and not any(pair["prioritized"] for pair in geometry["pairs"])
    assert pairs["schema"]=="BKL046_M8_MUSE_GAIA_ARCHIVE_PAIR_TEST_V1" and len(pairs["pairs"])==2
    assert not any(pair["comparable"] for pair in pairs["pairs"])
    assert translation["schema"]=="BKL046_M8_MUSE_AUG24_OFFSET_TRANSFER_V1" and len(translation["rows"])==2
    assert translation["acceptedShiftedCores"]==0 and not translation["pointingCriterionMet"]
    assert translation["evaluatedControls"]==4 and not translation["passingControls"]
    assert not any(result[key] for result in (profile,geometry,pairs,translation)
                   for key in ("scientificClosures","nativeExecutions"))
    assert not profile["relativePsfMeasured"] and not pairs["relativePsfVerified"] and not translation["diffusePsfVerified"]
    radii=[]
    for row in translation["rows"]:
        assert all(fit["status"]=="REJECT_WIDTH_BOUND" for fit in row["shifted"].values())
        radii.extend(hypot(*fit["gaiaOffsetArcsec"]) for fit in row["shifted"].values())
    assert max(radii)<=0.075
    errors=[row["heldMetrics"]["NB659Lines"] for row in profile["comparisons"] if row["status"]=="EVALUATED"]
    assert len(errors)==4
    evidence=dict(M8IndependentMUSEAndAstrometricTransfer=dict(
                    trackedAxes=["PSF_PIXEL/3","FILTER_COLOR/3"], sameKernelSecondMoment=True,
                    beforeMappingRmsRatioMedian=median(row["preMappingRmsRatio"] for row in errors),
                    afterMappingRmsRatioMedian=median(row["matchedPostMappingRmsRatio"] for row in errors),
                    geometricalPairsScreened=36, newSourcesAtFullMargin=0, measuredCrossEpochPairs=2,
                    crossEpochPairsWithAcceptedWidths=0, sameExposureHeldAstrometricTransfers=2,
                    maximumResidualCenterArcsec=max(radii), widthsAtOriginalLowerLimit=True,
                    relativeDiffusePsfVerified=False, scientificClosures=0,nativeExecutions=0),
                    outstanding=["Resolve the width limit, then qualify compact and diffuse PSF across independent exposures",
                        "Authentic R3 attestation and canonical signed trust chain before R4 admission",
                        "Native Orion/M20 orientation, seven scientific families, final knowledge and full GitHub transfer"])
    next_knowledge=dict(knowledge,schema="BKL046_KNOWLEDGE_INCREMENT_V357",baseVersion=356,
                          parentSha256=digest(raw["knowledge"]),incrementV357=evidence,sourcePinsV357=pins)
    data=encode(next_knowledge)
    ledger=dict(prior,schema="BKL046_RESIDUAL_LEDGER_V357",knowledgeSha256=digest(data),
                previousLedgerSha256=digest(raw["ledger"]),reconciliationV357=dict(
                    allScientificAxesPreserved=True,allOwnerCriteriaPreserved=True,evidence=evidence,sourcePins=pins))
    for key in prior.keys()-{"schema","knowledgeSha256","previousLedgerSha256"}:
        assert prior[key]==ledger[key],key
    output.mkdir()
    (output/"conoscenza-v357.json").write_bytes(data)
    (output/"rendiconto-v357.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))