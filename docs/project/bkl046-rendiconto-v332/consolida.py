"""Add operational R18 R2 evidence without changing the scientific ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n").encode("utf-8")


def main(root,output):
    pins=json.loads((root/"fonti.json").read_bytes())
    inputs={}
    for name,pin in pins.items():
        raw=(root/"fonti"/(name+".json")).read_bytes()
        need(digest(raw)==pin["sha256"] and len(raw)==pin["byteLength"],"SOURCE:"+name)
        inputs[name]=json.loads(raw)
    knowledge,ledger=inputs["knowledge"],inputs["ledger"]
    need(knowledge["schema"]=="BKL046_KNOWLEDGE_ADDENDUM_V331"
         and ledger["schema"]=="BKL046_RESIDUAL_LEDGER_V331"
         and ledger["knowledgeSha256"]==pins["knowledge"]["sha256"]
         and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],"PARENT_V331")
    coverage=dict(criteria=14521,requirements=4920,ownerCriteriaOpen=19,
                  scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    need(ledger["coverage"]==coverage and len(ledger["axes"])==25 and all(axis["open"] for axis in ledger["axes"])
         and len(ledger["ownerCriteria"])==19 and all(row["status"]=="NOT_YET_SATISFIED" for row in ledger["ownerCriteria"]),
         "PRESERVE_SCIENTIFIC_COVERAGE")
    blocked,subject,pipe,arb,rq,authority,freeze,integrated=(inputs[name] for name in
        ("blocked","subject","pipe","arb","rq","authority","freeze","integrated"))
    subject_pin=pins["subject"]["sha256"]
    need(blocked["decision"]=="BLOCKED" and not blocked["signedReceipt"] and not blocked["rqRequested"],
         "R17_BLOCKED")
    need(arb["decision"]==rq["decision"]=="APPROVED_TECHNICAL" and
         arb["scope"]==rq["scope"]=="COMMON_COORDINATOR_CANDIDATE" and
         arb["subjectSha256"]==rq["subjectSha256"]==subject_pin and
         rq["arbSha256"]==pins["arb"]["sha256"] and not arb["signedReceipt"] and not rq["signedReceipt"]
         and not arb["fullScientificLauncherReviewed"] and not rq["fullScientificLauncherReviewed"],
         "TECHNICAL_SCOPE")
    need(not subject["deploymentAuthorized"] and not subject["signedReviewsProduced"]
         and subject["reportsR2"]["pipe"]==pins["pipe"]["sha256"],"FROZEN_SUBJECT")
    regression=pipe["checks"]
    need(len(regression)==5 and regression[0]["version"]=="old" and regression[0]["uncaughtStreamErrors"]==1
         and all(case["firstErrorPreserved"] and case["uncaughtStreamErrors"]==case["retryWrites"]==0
                 for case in regression[1:]),"PIPE_CUSTODY")
    need(authority["fixtureKeysEphemeral"] and not authority["productionTrustAttested"] and len(authority["checks"])==15
         and not authority["productionFilesWritten"] and freeze["files"]==50 and freeze["pythonModules"]==30
         and freeze["pythonCommonPinsMatchNode"] and freeze["verifiedReplica"] and not freeze["productionTrustAttested"]
         and all(c["rows"]==78 and c["rootLoaded"] for c in freeze["checks"]),"AUTHORITY_AND_FREEZE")
    need(integrated["descriptorRows"]==78 and integrated["frozenFiles"]==50
         and len(integrated["results"])==2 and all(r["preparedFiles"]==78 and r["commonSourcesExact"]==5
         and r["reservationRecordsExact"]==3 and r["writeConflicts"]==4 and r["publicationBoundAfterPrepare"]
         and r["originalPendingObservedWithoutResend"] and r["isolatedReservationHeld"] and not r["nativeStartSent"]
         for r in integrated["results"]) and not integrated["productionPolicyInstalled"],"INTEGRATED_REPLICA")
    names=("blocked","subject","pipe","arb","rq","authority","freeze","integrated")
    need(all(inputs[name].get("canonicalRegistryAccesses",0)==0 and not inputs[name]["nativeAdmissionRequested"]
             and not inputs[name]["pixInsightStarted"] for name in names),"EVIDENCE_SCOPE")

    additions=dict(commonCoordinator=dict(subjectSha256=subject_pin,
                       technicalArbSha256=pins["arb"]["sha256"],technicalRqSha256=pins["rq"]["sha256"],
                       priorCandidateBlocked=True,pipeCasesCorrected=4,technicalCommonReviewsApproved=True,
                       signedOperationalReceipts=False,productionPolicyAttested=False),
                   apiProbeComposition=dict(descriptorRows=78,frozenFiles=50,pythonModules=30,
                       originalPrepareReplicas=2,preparedFilesEach=78,guardedRecordCopiesEach=3,
                       publicationBoundAfterPrepare=True,completeScientificLauncherReviewed=False,
                       nativeAdmissionRequested=False,scientificAcceptance=False),
                   references={name:pins[name] for name in names})
    next_knowledge=encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V332",baseVersion=knowledge["baseVersion"],
                               parentSha256=pins["knowledge"]["sha256"],delivery=knowledge["delivery"],
                               dependencies=knowledge["dependencies"],scientificClosures=0,
                               finalKnowledgeAccepted=False,additions=dict(r18r2ControlEvidence=additions)))
    next_ledger=dict(ledger,schema="BKL046_RESIDUAL_LEDGER_V332",
                     previousLedgerSha256=pins["ledger"]["sha256"],knowledgeSha256=digest(next_knowledge),
                     scientificClosuresAdded=0,reconciliationV332=dict(controlEvidence=additions,
                                allScientificAxesPreserved=True,allOwnerCriteriaPreserved=True))
    need(next_ledger["axes"]==ledger["axes"] and next_ledger["ownerCriteria"]==ledger["ownerCriteria"] and
         next_ledger["coverage"]==ledger["coverage"] and not next_ledger["completeGithubTransferVerified"],
         "SCIENTIFIC_REQUIREMENTS_CHANGED")
    raw_ledger=encode(next_ledger)
    output.mkdir()
    for name,data in (("conoscenza-v332.json",next_knowledge),("rendiconto-v332.json",raw_ledger)):
        with (output/name).open("xb") as file:
            file.write(data)
    print(json.dumps(dict(knowledgeSha256=digest(next_knowledge),ledgerSha256=digest(raw_ledger),
                          coverage=coverage,technicalEvidenceAnchored=len(names)),sort_keys=True,indent=2))


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
