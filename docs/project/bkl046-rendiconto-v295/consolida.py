"""Carry the eight orientation qualification reports into the full residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys

LINKS={
    "DIFFUSE_BACKGROUND/2":["layout","science"],
    "FILTER_COLOR/1":["layout","science"],
    "FILTER_COLOR/2":["layout","science"],
    "VERSION_BACKEND/1":["start","window","permit","layout","science"],
    "VERSION_BACKEND/2":["pipes","process","scm","start","window","permit"],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03":["window","permit","layout","science"],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04":["pipes","process","scm","start","science"],
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03":["start","window","permit","layout","science"],
}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(row):
    return (json.dumps(row,ensure_ascii=False,allow_nan=False,sort_keys=True,indent=2)+"\n").encode()


def cases(proof):
    return {row["case"]:row for row in proof["cases"]}


def consolidate(base,target):
    sources=json.loads((base/"fonti.json").read_bytes())
    documents={}
    for name,pin in sources.items():
        raw=(base/"fonti"/pin["file"]).read_bytes()
        need(digest(raw)==pin["sha256"],"SOURCE_PIN:"+name)
        documents[name]=json.loads(raw)
    ledger,parent=documents["ledger"],documents["knowledge"]
    need(ledger["schema"]=="BKL046_RESIDUAL_LEDGER_V294" and parent["schema"]=="BKL046_KNOWLEDGE_ADDENDUM_V294" and
         ledger["knowledgeSha256"]==sources["knowledge"]["sha256"] and
         ledger["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7) and
         len(ledger["axes"])==25 and all(row["open"] for row in ledger["axes"]) and
         len({row["id"].partition("/")[0] for row in ledger["axes"]})==7 and len(ledger["ownerCriteria"])==19 and
         all(row["status"]=="NOT_YET_SATISFIED" for row in ledger["ownerCriteria"]) and
         not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],"PARENT_SCOPE")
    pipes,process,scm,start,window,permit,layout,science=(documents[key] for key in
        ("pipes","process","scm","start","window","permit","layout","science"))
    need(not any(doc.get(field) for doc in (pipes,process,scm,start,window,permit,layout,science) for field in
         ("pixInsightStarted","nativeAdmission","canonicalRegistryWritten","productionServiceStarted",
          "session0Qualified","trueNativeProbe","scientificClosures")),"SCOPE_PROMOTED")
    need(pipes["actualWindowsPipe"] and pipes["fixtureToken"] and pipes["allowedWithRestrictedSid"] and
         pipes["refusedWithDifferentRestrictedSid"] and pipes["clientCreateInstanceDenied"] and
         process["fixtureToken"] and process["actualWindowsProcess"] and process["observationHandleOpened"] and
         process["unrelatedSidDenied"] and process["excessRightsDenied"] and process["aclRestored"],
         "WINDOWS_SECURITY")
    need(scm["host"].upper()=="DSG-SHARED" and scm["ordinaryTokenDenied"] and not scm["serviceCreated"],
         "SCM_PREPARATION_ONLY")
    starts=cases(start)
    need(start["independentPreparationObserved"] and start["preArmedActualPipes"] and not start["processStarted"] and
         all(row["installedBinaryHashVerified"] and row["twoExactFitsHeld"] for row in starts.values()) and
         starts["wrongCommand"]["preparedRequestsMatched"] and starts["capacityDrop"]["preparedRequestsMatched"] and
         not starts["observerDrift"]["preparedRequestsMatched"],"START")
    windows,permits=cases(window),cases(permit)
    need(window["realQtWindow"] and window["independentObserverProcess"] and
         windows["signed"]["discoveredClassSigned"] and windows["signed"]["releaseVerified"] and
         windows["signedWindowAltered"]["closeVaultReads"]==0 and not windows["signedWindowAltered"]["releaseVerified"] and
         permits["signed"]["retainedSignatureVerified"] and permits["signed"]["releaseVerified"] and
         not permits["signedPermitAltered"]["releaseVerified"] and
         permits["signedPermitAltered"]["reason"]=="ZTF_ORIENTATION_RELEASE_PERMIT_PIN","CLOSE_RELEASE")
    oriented=cases(layout)["signed"]["derivedLayout"]
    plans=cases(science)
    need(oriented["replicaOnly"] and len(oriented["rejected"])==5 and science["actualDpapi"] and
         science["alteredProbeLayoutAndProvenanceRejected"] and plans["ordinary"]["verifiedConsumers"]==2 and
         plans["ordinary"]["vaultReads"]==1 and plans["foreignLayout"]["vaultReads"]==0 and
         not plans["ordinary"]["nativeProductionTrust"],"SCIENCE_HANDOFF")
    tracked={
        "session0":dict(sources=["pipes","process","scm"],accessVerifiedWithFixtureToken=True,
                        restrictedScmQualification=False,consoleElevationRequired=True),
        "preparedProbe":dict(sources=["start"],independentlyRebuilt=True,installedBinaryChecked=True,
                             fixedFitsCount=2,nativeLaunchObserved=False),
        "exitEvidence":dict(sources=["window","permit"],realQtWindow=True,retainedReleaseSignatureVerified=True,
                            canonicalRegistryUsed=False,alteredReleaseRetained=True),
        "orientationPlan":dict(sources=["layout","science"],independentConsumers=2,fixtureEd25519=True,
                            rebuiltFromReleasedProbe=True,trialScientificValidation=False),
    }
    linked=set()
    for row in ledger["axes"]+ledger["ownerCriteria"]:
        key=row["id"]
        if key in LINKS:
            need("additionalEvidenceV295" not in row,"IMMUTABLE_LINK")
            row["additionalEvidenceV295"]={"references":LINKS[key],"statusChanged":False}
            linked.add(key)
    need(linked==LINKS.keys(),"CRITERIA_SCOPE")
    knowledge=encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V295",baseVersion=parent["baseVersion"],
        parentSha256=sources["knowledge"]["sha256"],delivery=parent["delivery"],additions=tracked,
        finalKnowledgeAccepted=False,scientificClosures=0))
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V295",previousLedgerSha256=sources["ledger"]["sha256"],
        knowledgeSha256=digest(knowledge),scientificClosuresAdded=0,
        reconciliationV295=dict(sources=sources,criteriaSupplemented=sorted(linked)))
    target.mkdir()
    for name,raw in (("conoscenza-v295.json",knowledge),("rendiconto-v295.json",encode(ledger))):
        with (target/name).open("xb") as stream:
            stream.write(raw)
        print(name,digest(raw))


if __name__=="__main__":
    consolidate(Path(sys.argv[1]),Path(sys.argv[2]))
