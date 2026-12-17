"""Consolidate v9 evidence while preserving every open BKL-046 criterion."""
from hashlib import sha256
import json
from pathlib import Path
import sys

LINKS={
    "DIFFUSE_BACKGROUND/2":["coverage","diagnostic","candidate"],
    "FILTER_COLOR/1":["coverage","candidate"],
    "FILTER_COLOR/2":["diagnostic","candidate"],
    "VERSION_BACKEND/1":["candidate","signer","executionTiming"],
    "VERSION_BACKEND/2":["controller","lifecycle","scm","deadlines","executionTiming"],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03":["coverage","diagnostic","lifecycle"],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04":["candidate","signer","scm"],
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03":["coverage","diagnostic","controller","lifecycle"],
}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(row):
    return (json.dumps(row,ensure_ascii=False,allow_nan=False,sort_keys=True,indent=2)+"\n").encode()


def consolidate(base,destination):
    sources=json.loads((base/"fonti.json").read_bytes())
    documents={}
    for name,pin in sources.items():
        raw=(base/"fonti"/pin["file"]).read_bytes()
        need(digest(raw)==pin["sha256"],"SOURCE_PIN:"+name)
        documents[name]=json.loads(raw)
    ledger,parent=documents["ledger"],documents["previousKnowledge"]
    need(ledger["schema"]=="BKL046_RESIDUAL_LEDGER_V293" and parent["schema"]=="BKL046_KNOWLEDGE_ADDENDUM_V293" and
         ledger["knowledgeSha256"]==sources["previousKnowledge"]["sha256"] and
         ledger["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7) and
         len(ledger["axes"])==25 and all(row["open"] for row in ledger["axes"]) and
         len({row["id"].partition("/")[0] for row in ledger["axes"]})==7 and len(ledger["ownerCriteria"])==19 and
         all(row["status"]=="NOT_YET_SATISFIED" for row in ledger["ownerCriteria"]) and
         not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],"PARENT_SCOPE")
    coverage,diagnostic,signer,deadlines,timing,controller,lifecycle,candidate,scm=(documents[key] for key in
        ("coverage","diagnostic","signer","deadlines","executionTiming","controller","lifecycle","candidate","scm"))
    need(not any(part.get("pixInsightStarted",False) or part.get("nativeAdmission",False) or
        part.get("admissionRequested",False) or part.get("canonicalRegistryWritten",False) or
        part.get("scientificClosures",0) for part in
        (coverage,diagnostic,signer,deadlines,timing,controller,lifecycle,candidate,scm)),"NATIVE_SCOPE_PROMOTED")
    m20,orion=coverage["fields"]["M20"],coverage["fields"]["Orion"]
    need(m20["disjointFromDeclaredCircleCount"]==coverage["groupCounts"]["R"]==73 and
         m20["lowerSeparationFromAllCirclesDeg"]>3.6 and orion["containedInDeclaredCircleCount"]==3 and
         not coverage["nativeConsoleObserved"],"MARS_INDEX")
    need(diagnostic["syntheticConsole"] and len(diagnostic["negativeConsoleCases"])==9 and
         not diagnostic["productionReviewerQualified"] and diagnostic["unsignedObservationInconclusive"],"M20_REVIEW")
    need(signer["actualLocalNamedPipe"] and signer["dpapiCurrentUser"] and signer["fixtureEd25519"] and
         signer["cases"][0]["verifierReleaseDecision"] and signer["cases"][1]["vaultReads"]==0 and
         timing["cases"][1]["elapsedSeconds"]>5 and timing["cases"][1]["verifierReleaseDecision"],"SIGNER_CHAIN")
    need(deadlines["cases"][7]["bothPermitsVerified"] and not deadlines["cases"][8]["bothPermitsVerified"] and
         not deadlines["cases"][9]["bothPermitsVerified"],"TIME_POLICY")
    need(controller["originalParentReopenedAuthority"] and controller["installedPinsVerified"] and
         lifecycle["realQtWindow"] and lifecycle["realSupervisorCapture"] and lifecycle["syntheticScienceTranscript"] and
         lifecycle["cases"][0]["releaseVerified"] and
         all(case["expectedTerminalRejection"] and not case["releaseVerified"] for case in lifecycle["cases"][1:]),"R4_LIFECYCLE")
    need(candidate["actualInputPins"]==8 and candidate["actualInputBytes"]==13766924000 and
         candidate["nativeHostCompiled"] and not candidate["processStarted"],"PREPARATION")
    need(scm["scmConnectCode"]==0 and scm["scmCreateServiceHandleCode"]==5 and not scm["scmCreateServiceInvoked"] and
         scm["canonicalServiceState"]=="Stopped" and scm["canonicalServiceStartRegistryValue"]==4 and
         scm["pixInsightProcessCount"]==0,"SCM_SCOPE")
    evidence=dict(
        independentMarsIndex=dict(source="coverage",redSearchCircles=73,m20MinimumGapDeg=m20["lowerSeparationFromAllCirclesDeg"],
            orionContainedCircles=orion["containedInDeclaredCircleCount"],nativeCoverageObserved=False),
        m20Diagnostic=dict(source="diagnostic",negativeConsoles=len(diagnostic["negativeConsoleCases"]),
            signedReviewerRequired=True,productionReviewerQualified=False),
        signedPermitPath=dict(sources=["signer","deadlines","executionTiming"],realLocalPipe=True,dpapiCurrentUser=True,
            separateClosurePermit=True,isolatedKeysOnly=True,productionServiceQualified=False),
        candidateInputs=dict(source="candidate",heldCount=8,heldBytes=candidate["actualInputBytes"],nativeStarted=False),
        r4Lifecycle=dict(sources=["controller","lifecycle"],realWindow=True,guardianCodeExact=True,
            isolatedRegistry=True,scienceSynthetic=True,originalExitConfirmedBeforeRelease=True),
        scmGap=dict(source="scm",winError=5,session=scm["session"],canonicalStopped=True,
            temporaryServiceQualificationRequiresElevatedConsole=True),
    )
    linked=set()
    for row in ledger["axes"]+ledger["ownerCriteria"]:
        key=row["id"]
        if key in LINKS:
            need("additionalEvidenceV294" not in row,"IMMUTABLE_LINK")
            row["additionalEvidenceV294"]=dict(references=LINKS[key],statusChanged=False)
            linked.add(key)
    need(linked==LINKS.keys(),"CRITERIA_SCOPE")
    knowledge=encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V294",baseVersion=parent["baseVersion"],
        parentSha256=sources["previousKnowledge"]["sha256"],delivery=parent["delivery"],additions=evidence,
        finalKnowledgeAccepted=False,scientificClosures=0))
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V294",previousLedgerSha256=sources["ledger"]["sha256"],
        knowledgeSha256=digest(knowledge),scientificClosuresAdded=0,
        reconciliationV294=dict(sources=sources,criteriaSupplemented=sorted(linked)))
    destination.mkdir()
    for name,raw in (("conoscenza-v294.json",knowledge),("rendiconto-v294.json",encode(ledger))):
        with (destination/name).open("xb") as stream:
            stream.write(raw)
        print(name,digest(raw))


if __name__=="__main__":
    consolidate(Path(sys.argv[1]),Path(sys.argv[2]))
