"""Join verified BKL-046 offline and replica evidence without promoting science status."""
from hashlib import sha256
import json
from pathlib import Path
import sys

LINKS = {
    "DIFFUSE_BACKGROUND/2": ["orionM20Candidates", "r4AndEntryReplica"],
    "FILTER_COLOR/1": ["launcherMaterial", "xspdResponse"],
    "FILTER_COLOR/2": ["xspdResponse", "r4AndEntryReplica"],
    "PSF_PIXEL/2": ["orionM20Candidates"],
    "VERSION_BACKEND/1": ["launcherMaterial", "xspdResponse"],
    "VERSION_BACKEND/2": ["r4AndEntryReplica", "apiProbeChildLifecycle", "scmNativeGap"],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03": ["orionM20Candidates", "r4AndEntryReplica"],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04": ["launcherMaterial", "r4AndEntryReplica", "scmNativeGap"],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05": ["apiProbeChildLifecycle", "r4AndEntryReplica"],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_08": ["orionM20Candidates", "xspdResponse", "r4AndEntryReplica"],
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03": ["apiProbeChildLifecycle", "r4AndEntryReplica", "publisherDelivery"],
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value,ensure_ascii=False,allow_nan=False,sort_keys=True,indent=2)+"\n").encode()


def main(index, inputs, destination):
    sources = json.loads(index.read_bytes())
    documents = {}
    for key, source in sources.items():
        raw = (inputs/source["file"]).read_bytes()
        require(digest(raw)==source["sha256"],f"Source differs: {key}")
        documents[key] = json.loads(raw)
    ledger, parent = (documents[k] for k in ("ledger","previousKnowledge"))
    require(ledger["schema"]=="BKL046_RESIDUAL_LEDGER_V292" and
            parent["schema"]=="BKL046_KNOWLEDGE_ADDENDUM_V292" and
            ledger["knowledgeSha256"]==sources["previousKnowledge"]["sha256"],"Parent differs")
    require(ledger["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7) and
            len(ledger["axes"])==25 and all(row["open"] for row in ledger["axes"]) and
            len({row["id"].partition("/")[0] for row in ledger["axes"]})==7 and
            len(ledger["ownerCriteria"])==19 and
            all(row["status"]=="NOT_YET_SATISFIED" for row in ledger["ownerCriteria"]) and
            not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "Unexpected change to residual scope")
    candidate,material,r4,entry,probe,xspd,scm,publisher=(documents[k] for k in (
        "candidateEvidence","launcherInputs","r4Replay","entryV8","apiProbe","spectra","scm","publisher"))
    require(not any((candidate["approvalGranted"],candidate["admissionRequested"],material["nativeCatalogConfigurationVerified"],
        material["nativeFilterAndQeObserved"],r4["canonicalAdmissionRequested"],entry["nativeAdmission"],
        xspd["canonicalAdmissionRequested"],probe["admissionRequested"],scm["admissionRequested"])) and
        all(row["scientificClosures"]==0 for row in (candidate,material,r4,entry,xspd,publisher)), "Scope promoted")
    require(candidate["offlineCatalog"]["sha256"]==material["mars"]["sha256"] and
            len(material["gaia"])==4 and material["gaiaBytes"]==11931608848, "Input lineage differs")
    require(len(r4["cases"])==18 and r4["canonicalStateIdentical"] and r4["actualOriginalParentExit"] and
            r4["cases"]["normal"]["releaseReceiptVerified"] and r4["cases"]["nonZeroExit"]["replicaReservationRetained"] and
            r4["cases"]["normal"]["verifiedSpectralExports"]==["Orion:before","Orion:after","M20:before","M20:after"],
            "R4 replay result differs")
    require(entry["localNamedPipe"] and entry["kernelPeerIdentityChecked"] and entry["filterManagerSimulated"] and
            {row["case"]:row["verified"] for row in entry["cases"]}==
            {"ordinary":4,"qeDrift":3,"changedBeforeCustody":3,"foreignPeer":0}, "Entry result differs")
    require(probe["finding"]=="ARB-APIOP-R4-001" and probe["exactDescriptorsVerified"]==2
            and len(probe["failedStarts"])==len(probe["controlledProcesses"])==2 and probe["canonicalHostIoCalls"]==0,
            "API probe finding differs")
    require(scm["scmConnectCode"]==0 and scm["scmCreateServiceHandleCode"]==5 and
            not scm["scmCreateServiceInvoked"] and publisher["localPublisherTerminalVerified"]
            and not publisher["githubDeliveryVerified"], "Deployment boundary differs")
    additions={
        "orionM20Candidates":dict(references=["candidateEvidence"],inputsRead=candidate["inputReceiptFiles"],
            observationsStillRequired=candidate["nativeObservationsStillRequired"],
            independentApprovalGranted=False,scientificClosures=0),
        "launcherMaterial":dict(references=["launcherInputs"],
            gaiaCount=len(material["gaia"]),gaiaBytes=material["gaiaBytes"],
            marsSha256=material["mars"]["sha256"],pixInsightSha256=material["pixInsight"]["sha256"],
            runtimeGaiaAndEffectiveQeObserved=False),
        "xspdResponse":dict(references=["spectra"],stockFilters=xspd["factoryEntries"],
            ztfSamples=xspd["curveSamples"],controls=xspd["effectiveCheckCases"],filterManagerSimulated=True),
        "r4AndEntryReplica":dict(references=["r4Replay","entryV8"],isolatedCases=len(r4["cases"]),
            nominalExports=r4["cases"]["normal"]["verifiedSpectralExports"],
            retainedOnNonzeroExit=True,entryCases=entry["cases"],canonicalAdmissionRequested=False,
            limitation="Process, pipe and NTFS custody exercised. Scientific operations and installed FilterManager remain unobserved."),
        "apiProbeChildLifecycle":dict(references=["apiProbe"],finding=probe["finding"],
            exactDescriptorsVerified=probe["exactDescriptorsVerified"],actualFailedChildren=len(probe["failedStarts"]),
            actualControlledChildren=len(probe["controlledProcesses"]),nativeLaunchChainQualified=False),
        "scmNativeGap":dict(references=["scm"],error=5,needsElevatedConsoleForIsolatedQualification=True,
            requiresExactLauncherReviewAndR4Admission=True),
        "publisherDelivery":dict(references=["publisher"],localTerminalVerified=True,completeGithubTransferVerified=False,
            knowledgeSha256=publisher["knowledge"]["sha256"],
            requiredForFullRemoteReadback=parent["delivery"]["requiredForFullRemoteReadback"]),
    }
    linked=set()
    for row in ledger["axes"]+ledger["ownerCriteria"]:
        key=row["id"]
        if key in LINKS:
            row["additionalEvidenceV293"]=dict(references=LINKS[key],statusChanged=False)
            linked.add(key)
    require(linked==set(LINKS),"Unresolved criteria links")
    knowledge=encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V293",baseVersion=parent["baseVersion"],
        parentSha256=sources["previousKnowledge"]["sha256"],delivery=parent["delivery"],additions=additions,
        finalKnowledgeAccepted=False,scientificClosures=0))
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V293",previousLedgerSha256=sources["ledger"]["sha256"],
        knowledgeSha256=digest(knowledge),scientificClosuresAdded=0,
        reconciliationV293=dict(sources=sources,criteriaSupplemented=sorted(linked)))
    destination.mkdir()
    for name,payload in (("conoscenza-v293.json",knowledge),("rendiconto-v293.json",encode(ledger))):
        with (destination/name).open("xb") as stream:
            stream.write(payload)
        print(name,digest(payload))


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
