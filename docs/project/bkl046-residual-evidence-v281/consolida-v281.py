"""Consolidate independent noise and saturation/astrometry evidence without closing criteria."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

INDEX="47a1e14a1f53440e1eb8ab417b450e8ad35945963550ff27427eadb1045141a9"
COVERAGE=dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
              scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
FINDINGS=("ztfIndependentPairAndEffectiveGain","acsSaturatedRecompositionAndAstrometry")
LINKS={
    "NOISE_FLUX/1":FINDINGS[:1],
    "SATURATION_BLEND/1":FINDINGS[1:],
    "SATURATION_BLEND/4":FINDINGS[1:],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04":FINDINGS,
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05":FINDINGS,
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03":FINDINGS,
}


def digest(raw):
    return sha256(raw).hexdigest()


def need(condition,message):
    if not condition:
        raise ValueError(message)


def read(path,sha):
    raw=path.read_bytes()
    need(digest(raw)==sha,f"Pinned input changed: {path.name}")
    return json.loads(raw)


def encode(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def interval(seq):
    return [min(seq),max(seq)]


def parent_valid(ledger,knowledge,sources):
    need(ledger["coverage"]==COVERAGE and len(ledger["axes"])==25
         and all(row["open"] for row in ledger["axes"])
         and len({row["id"].partition("/")[0] for row in ledger["axes"]})==7
         and len(ledger["ownerCriteria"])==19
         and all(row["status"]=="NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
         and ledger["knowledgeSha256"]==sources["conoscenza-v280.json"]["sha256"]
         and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"]
         and not knowledge["finalKnowledgeAccepted"] and knowledge["scientificClosures"]==0,
         "Parent coverage or delivery status differs")


def noise(evidence,sources):
    disjoint=evidence["ztf-coppia.json"]
    gain=evidence["ztf-guadagno.json"]
    need(disjoint["sharesExposureWithPriorJune22Work"] is False
         and disjoint["selectedUsingCalibratedLogSkyLevels"] is True
         and gain["isIndependentFlatPhotonTransfer"] is False
         and len(gain["pairs"])==3 and all(pair["qualified"] for pair in gain["pairs"]),
         "Exposure-selection or gain scope differs")
    admitted=[r for r in disjoint["comparisons"] if r["qualified"]]
    missing=[r for r in disjoint["comparisons"] if not r["qualified"]]
    need([r["ccd"] for r in admitted]==[8,12,15] and len(missing)==1 and missing[0]["ccd"]==14
         and missing[0]["reason"]=="QUIET_SCIENCE_PRODUCTS_NOT_IN_IRSA_ROSTER"
         and sum(r["pairedSkyCells"] for r in admitted)==363,
         "Independent-pair support differs")
    axes=[v for record in admitted for v in record["orientation"].values()]
    values=[row[1] for pair in gain["pairs"] for direction in pair["orientation"].values()
            for row in direction["effectiveGainElectronsPerDnP10P50P90"]]
    need(len(values)==12,"Gain estimator support differs")
    return dict(sources=[sources["ztf-coppia.json"],sources["ztf-guadagno.json"]],
                disjointPair=dict(bright=disjoint["bright"],quiet=disjoint["quiet"],cells=363,ccds=[8,12,15],
                                  omittedCcd=missing[0]["ccd"],omission=missing[0]["reason"],
                    sourceBitRemovalReductionDn2=interval([a["sourceBitsReductionWithOtherBitsRetainedDn2"][1] for a in axes]),
                    dqZeroToNominalShotRatio=interval([a["passes"]["dqZero"]["ratioToNominalShotP10P50P90"][1] for a in axes])),
                gain=dict(ccd=8,skyPairs=3,effectiveGainElectronsPerDn=interval(values),
                          measuredDetectorGain=False,nominalElectronsPerDn=6.2),
                boundary="La coppia è stata selezionata per il contrasto nei log. La stima del guadagno usa pose di cielo e "
                         "non costituisce una calibrazione con illuminazione controllata.")


def saturation(evidence,sources):
    small,cohort,grid,failed,restored=(evidence[n] for n in
        ("ngc104.json","ngc288.json","ngc288-griglia.json","ngc288-wcs-locale.json","ngc288-wcs-mast.json"))
    small_valid=[r for r in small["records"] if r["status"]=="MEASURED"]
    need(small["sourceCount"]==1 and len(small_valid)==4
         and all(r["mode"]=="flt" for r in small_valid)
         and cohort["sourceCount"]==8 and len(cohort["cases"])==64
         and cohort["variantSummary"]["3"]["sameSupportComparisons"]==52,
         "Recomposition cohort differs")
    status=grid["summary"]["trialStatusCounts"]
    need(status=={"FIXED_APERTURE_SUPPORT_INSUFFICIENT":44,"FIXED_WING_SUPPORT_INSUFFICIENT":80,"MEASURED":40}
         and grid["scienceIndependentObservationsAdded"]==0
         and failed["parentCaseStatuses"]["INDEPENDENT_SHORT_ANCHORS_UNAVAILABLE"]==41
         and not failed["trialStatuses"],"Grid or local WCS scope differs")
    need(restored["earlierLocalWcsFailureSha256"]==sources["ngc288-wcs-locale.json"]["sha256"]
         and restored["usesPriorWcsThresholds"] is True
         and restored["appliesSameGaiaAlignedReferenceToAllMethods"] is True
         and len(restored["shortAnchorFits"])==4
         and all(r["fit"]["status"]=="PASS" and r["fit"]["holdoutP90Px"]<=.75 for r in restored["shortAnchorFits"])
         and restored["trialStatuses"]=={"COMMON_APERTURE_SUPPORT_INSUFFICIENT":124,"MEASURED":40}
         and restored["parentCaseStatuses"]=={"EVALUATED":41,"PREVIOUS_SUPPORT_SCREEN_FAILED":23},
         "Recovered WCS scope differs")
    return dict(sources=[sources[n] for n in
                ("ngc104.json","ngc288.json","ngc288-griglia.json","ngc288-wcs-locale.json","ngc288-wcs-mast.json")],
                ngc104=dict(singleSource=True,measuredVariants=len(small_valid),
                    threePixelSignedFluxErrorPct=interval([next(v["fluxErrorPct"] for v in r["variants"] if v["widthPx"]==3)
                                                           for r in small_valid])),
                ngc288=dict(originalCohortSources=8,originalCohortLongExposures=8,transferMeasured=52,
                            transferWithinFivePct=dict(direct=cohort["variantSummary"]["3"]["directWithin5Pct"],
                                cosine3px=cohort["variantSummary"]["3"]["within5Pct"]),
                            fixedSupportGrid=grid["summary"],
                            localWcsCaseStatuses=failed["parentCaseStatuses"],
                            archiveWcsShortHoldoutP90Px=interval(
                                [r["fit"]["holdoutP90Px"] for r in restored["shortAnchorFits"]]),
                            archiveWcsTrialStatuses=restored["trialStatuses"],
                            sameReferenceComparison=restored["summary"]),
                boundary="Il flusso e il residuo al bordo sono esiti distinti. I confronti riusano guide e sorgenti e "
                         "non qualificano un raccordo generale o un processo nativo.")


def main(root,output):
    sources=read(root/"fonti.json",INDEX)
    evidence={name:read(root/"fonti"/name,meta["sha256"]) for name,meta in sources.items()}
    old=evidence.pop("rendiconto-v280.json")
    parent=evidence.pop("conoscenza-v280.json")
    parent_valid(old,parent,sources)
    need(all(row["scientificClosures"]==row["nativeExecutions"]==0 for row in evidence.values()),
         "Offline evidence has been promoted")
    ledger=deepcopy(old)
    findings=dict(zip(FINDINGS,(noise(evidence,sources),saturation(evidence,sources)),strict=True))
    visited=set()
    for rows in (ledger["axes"],ledger["ownerCriteria"]):
        for row in rows:
            if row["id"] in LINKS:
                visited.add(row["id"])
                row["additionalEvidenceV281"]={"references":LINKS[row["id"]],"statusChanged":False}
    need(visited==set(LINKS),"A required criterion link is missing")
    knowledge=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V281",baseVersion=parent["baseVersion"],
                   parentSha256=sources["conoscenza-v280.json"]["sha256"],delivery=parent["delivery"],
                   additions=findings,finalKnowledgeAccepted=False,scientificClosures=0)
    body=encode(knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V281",previousLedgerSha256=sources["rendiconto-v280.json"]["sha256"],
                  knowledgeSha256=digest(body),scientificClosuresAdded=0,
                  reconciliationV281=dict(sourceIndexSha256=INDEX,sources=sources,findings=findings,
                                           criteriaSupplemented=sorted(visited)))
    output.mkdir()
    with (output/"conoscenza-v281.json").open("xb") as writer:
        writer.write(body)
    with (output/"rendiconto-v281.json").open("xb") as writer:
        writer.write(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
