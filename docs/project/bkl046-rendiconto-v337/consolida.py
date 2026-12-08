"""Reconcile corrected ZTF fields, scientific limits and production evidence."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(data):
    return (json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)+"\n").encode()


def main(root, output):
    pins = json.loads((root/"fonti.json").read_bytes())
    require(set(pins) == {"knowledge","ledger","fieldAudit","rectifications","catalogue",
                          "local","controls","clean","arb","rq","loss","triage"}, "PIN_SET")
    data = {}
    for key,pin in pins.items():
        raw=(root/"fonti"/f"{key}.json").read_bytes()
        require(len(raw)==pin["byteLength"] and digest(raw)==pin["sha256"], f"SOURCE_{key}")
        data[key]=json.loads(raw)
    k,l = data["knowledge"],data["ledger"]
    coverage = dict(criteria=14521, requirements=4920, ownerCriteriaOpen=19,
                    scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    require(k["schema"]=="BKL046_KNOWLEDGE_ADDENDUM_V336" and
            l["schema"]=="BKL046_RESIDUAL_LEDGER_V336" and l["knowledgeSha256"]==pins["knowledge"]["sha256"] and
            l["coverage"]==coverage and len(l["axes"])==25 and all(row["open"] for row in l["axes"]) and
            len(l["ownerCriteria"])==19 and all(row["status"]=="NOT_YET_SATISFIED" for row in l["ownerCriteria"]) and
            not l["completeGithubTransferVerified"] and not l["finalKnowledgeAccepted"], "PARENT")

    a,rect,c,local,controls,clean = (data[key] for key in
                                    ("fieldAudit","rectifications","catalogue","local","controls","clean"))
    require(all(row["scientificClosures"]==row["nativeExecutions"]==0 for row in (a,c,local,controls,clean)),
            "SCOPE")
    require(a["fieldId"]==282 and len(a["wideFootprints"])==len(a["narrowFootprints"])==10 and
            not any(row["containsM20"] for row in a["wideFootprints"]+a["narrowFootprints"]) and
            rect["reportSha256"]==pins["fieldAudit"]["sha256"] and len(rect["files"])==24,
            "FIELD_CORRECTION")
    lunar19 = [r["differenceDn"] for r in local["pairs"] if r["status"]=="MEASURED"]
    require(c["candidatePairs"]==5 and len(c["verifiedFootprints"])==7 and len(c["completePairs"])==len(lunar19)==2 and
            controls["originalLunarDifferencesDn"]==lunar19 and controls["measuredPairs"]==5,
            "CATALOGUE_AND_CONTROLS")
    lunar,control = (clean["summaries"][key] for key in ("lunar","control"))
    require((lunar["candidates"],lunar["measured"],lunar["positive"])==(21,7,7) and
            (control["candidates"],control["measured"])==(7,3) and
            all(q["INFOBITS"]==0 for q in clean["quality"].values()), "CLEAN_REPLICATION")

    arb,rq,loss,triage = (data[key] for key in ("arb","rq","loss","triage"))
    require(arb["role"]=="ARB" and rq["role"]=="RQ" and arb["subjectSha256"]==rq["subjectSha256"] and
            rq["arbSha256"]==pins["arb"]["sha256"] and all(row["decision"]=="APPROVED_TECHNICAL" and
                row["scope"]=="COMMON_COORDINATOR_CANDIDATE" and not row["signedReceipt"] and
                not row["productionAuthorized"] and not row["fullScientificLauncherReviewed"]
                for row in (arb,rq)), "REVIEW_SCOPE")
    require(not loss["productionPolicyInstalled"] and not loss["nativeAdmissionRequested"] and
            len(loss["loss"])==2 and all(row["milestone"]=="BKL-051" and row["afterGuardianExitWin32"]==32
                and row["afterParentExitWin32"]==0 and row["startRefusedBeforeDispatch"] and
                row["releaseRefused"] and row["reservationRecordsPreserved"]==3 for row in loss["loss"]),
            "GUARDIAN_LOSS_SCOPE")
    require(triage["exactCapsuleSha256"]==k["delivery"]["historicalV1146"]["sha256"] and
            triage["residualOccurrences"]==15 and triage["residualUniqueContent"]==14 and
            not triage["contentRightsApproved"] and not triage["fileUploadPerformed"] and
            not triage["fullRemoteRecoveryVerified"], "V571_DELIVERY_SCOPE")

    additions=dict(
        sources={key:pin for key,pin in pins.items() if key not in ("knowledge","ledger")},
        fieldCorrection=dict(alteredHistoricalJson=False,
                             predecessorKeys={"m20Blend":"ZTF_FIELD_282_CCD8_Q1",
                                              "m20Isolated":"ZTF_FIELD_282_CCD8_Q1",
                                              "m20Astrometry":"ZTF_FIELD_282_CCD8_Q1"},
                             angularSeparationDegrees=a["testCenterToM20Degrees"],
                             verifiedFootprintsExcludingCatalogueM20=20, amendedDocuments=24),
        m20LocalIntensity=dict(detector=[282,11,2], nativeExecutions=0,
                               measured2019Dn=lunar19, candidate2019Pairs=c["candidatePairs"],
                               darkControl2019Pairs=controls["measuredPairs"],
                               darkControl2019MaxAbsoluteDn=controls["maximumAbsoluteControlDn"],
                               clean2020To2025Lunar=lunar,clean2020To2025Controls=control,
                               clean2020To2025ByYear=clean["byYear"],
                               relatedAxes=["DIFFUSE_BACKGROUND/2","DIFFUSE_BACKGROUND/3"],
                               limitations=["Annulus may contain diffuse emission",
                                            "Original DN scale does not calibrate surface brightness",
                                            "Incomplete paired measurements and uneven year coverage",
                                            "The result does not isolate a causal lunar effect"]),
        nativeCommonCandidate=dict(subjectSha256=arb["subjectSha256"],technicalReviewRoles=["ARB","RQ"],
                                   operationalSignaturesVerified=False, productionAuthorized=False,
                                   guardedLossDescriptorsBkl051=2, nativeM20Evidence=False,
                                   protectedRegistryTested=False, scientificLauncherReviewed=False),
        historicDeliveryV571=dict(capsuleSha256=triage["exactCapsuleSha256"],
                                  residualOccurrences=triage["residualOccurrences"],
                                  distinctResidualContents=triage["residualUniqueContent"],
                                  distributionRightsConfirmed=False, fullRemoteRecoveryVerified=False))
    next_k=encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V337", baseVersion=k["baseVersion"],
                       parentSha256=pins["knowledge"]["sha256"], delivery=k["delivery"],
                       dependencies=k["dependencies"], scientificClosures=0,
                       finalKnowledgeAccepted=False, additions=additions))
    next_l=dict(l,schema="BKL046_RESIDUAL_LEDGER_V337",previousLedgerSha256=pins["ledger"]["sha256"],
                knowledgeSha256=digest(next_k),scientificClosuresAdded=0,
                reconciliationV337=dict(evidence=additions,allScientificAxesPreserved=True,
                                        allOwnerCriteriaPreserved=True))
    require(all(next_l[key]==l[key] for key in ("axes","ownerCriteria","coverage")), "LEDGER_SCOPE")
    output.mkdir()
    for name,value in (("conoscenza-v337.json",next_k),("rendiconto-v337.json",encode(next_l))):
        with (output/name).open("xb") as writer:
            writer.write(value)

if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))