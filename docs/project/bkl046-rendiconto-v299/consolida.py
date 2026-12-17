"""Bind v299 evidence and remaining dependency order to the full BKL-046 ledger."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def consolidate(base, destination):
    sources = json.loads((base/"fonti.json").read_bytes())
    documents = {}
    for key, (_, _, expected) in sources.items():
        raw = (base/"fonti"/(key+".json")).read_bytes()
        require(digest(raw)==expected,"SOURCE_PIN:"+key)
        documents[key] = json.loads(raw)
    parent = documents["knowledge"]
    previous = documents["ledger"]
    ledger = deepcopy(previous)
    coverage = dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                    scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    axes = {row["id"]:row for row in ledger["axes"]}
    owners = {row["id"]:row for row in ledger["ownerCriteria"]}
    require(parent["schema"]=="BKL046_KNOWLEDGE_ADDENDUM_V298"
            and ledger["schema"]=="BKL046_RESIDUAL_LEDGER_V298"
            and ledger["knowledgeSha256"]==sources["knowledge"][2]
            and ledger["coverage"]==coverage and len(axes)==len(ledger["axes"])==25
            and len({key.split("/")[0] for key in axes})==7 and all(row["open"] for row in axes.values())
            and len(owners)==len(ledger["ownerCriteria"])==19
            and all(row["status"]=="NOT_YET_SATISFIED" for row in owners.values())
            and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "PARENT_SCOPE")
    dem,muse,con,scm,signer=(documents[k] for k in ("demcels","muse","continuum","scm","signer"))
    require(all(x["nativeExecutions"]==x["scientificClosures"]==0 for x in (dem,muse,con,scm,signer)),
            "NATIVE_SCOPE")
    require(dem["previousGeometryReplayedExactly"] and dem["linearChecksVerified"]
            and muse["previousGeometryReplayedExactly"] and not muse["interFieldScaleFitted"]
            and con["entirePreviousLineReportReplayed"] and con["commonApertureAndAnnulusUnchanged"]
            and not any(x["psfMatchingQualified"] for x in (dem,muse,con)),"ASTRONOMY_SCOPE")
    sign_counts = Counter()
    h_alpha_stability = {}
    for radius, phase in dem["results"].items():
        require(phase["candidateIndex"]==muse["results"][radius]["candidateIndex"]==
                con["byAperture"][radius]["sourceCandidateIndex"],"APERTURE_ROSTER")
        for label,row in phase["scenarios"].items():
            require(row["sameSupport"] and row["passes"] and len(row["tiles"])==2,"DEMCELS_SHARED_SUPPORT")
            paired = muse["results"][radius]["scenarios"][label]
            require(paired["A_pair"]["passes"] and not paired["C_pair"]["passes"]
                    and paired["C_pair"]["supportFractions"]==[0.,0.]
                    and paired["A_pair"]["supportFractions"]==row["supportFractions"],"MUSE_SHARED_SUPPORT")
            for tile,products in row["tiles"].items():
                for model,scores in products.items():
                    if model=="linearTerms":
                        continue
                    keys = ("rawN662","rUnit","N673.t060","N673.t400")
                    for key in keys:
                        sign_counts[model,key] += (scores[key]>0)==(scores["published"]>0)
                for field in ("contrastMedianRing","contrastMeanRing"):
                    v = paired["A_pair"][field]
                    require(v["A785"]>0 and v["A818"]>0 and v["LMC_c47_T08"]<0,"SHORT_MUSE_T08_SIGN")
    require(dict(sign_counts)=={(kind,key):(4 if key=="rawN662" else 8)
                                for kind in ("medianRingContrast","meanRingContrast")
                                for key in ("rawN662","rUnit","N673.t060","N673.t400")},"DEMCELS_SIGNS")
    for radius, aperture in con["byAperture"].items():
        d = []
        outside = []
        positives = 0
        for scenario in aperture["scenarios"].values():
            for exposure in scenario.values():
                affine = exposure["affine"]["full"]["signedContrast"]
                for model in exposure.values():
                    full = model["full"]["signedContrast"]
                    d.extend(abs(a/b-1) for a,b in zip(full,affine,strict=True))
                    for leaf,item in model.items():
                        scores = item["signedContrastPerChannel"]
                        if leaf.startswith("heldOut"):
                            outside.extend(abs(a/b) for a,b in zip(scores,model["full"]["signedContrastPerChannel"],
                                                                   strict=True))
                        else:
                            require(min(scores)>0,"MUSE_LINE_SIGN_CONTROL")
                            positives += len(scores)
        require(positives==280 and len(outside)==32 and max(d)<.007 and max(outside)<.0031,"MUSE_CONTROLS")
        h_alpha_stability[radius] = dict(positiveLineContrasts=positives,maximumRelativeContinuumChange=max(d),
                                maximumAbsoluteOutsideLineFractionPerChannel=max(outside))
    restore = documents["restore"]
    require(restore["originalCapsuleSha256"]==parent["delivery"]["historicalV1146"]["sha256"]
            and restore["reconstructedZipBytes"]==parent["delivery"]["historicalV1146"]["bytes"]
            and restore["remoteDirectMembers"]==22 and restore["localCompressedStreams"]==10
            and restore["memberFramingRecovered"] and not restore["completeFromRemoteOnly"]
            and not restore["publisherInvoked"] and not restore["uploadPerformed"],"RECOVERY_SCOPE")
    live = scm["liveReadOnly"]
    require(scm["absentActualServiceOpenError"]==1060 and len(scm["negativeFixtures"])==14
            and scm["positiveSyntheticReceiptAccepted"] and not scm["productionScmExchangeObserved"]
            and live["canonicalDisabled"] and live["pixInsightClosed"] and live["receipts"]==0
            and not live["nativeAdmissionRequested"],"SCM_SCOPE")
    require(signer["realIsolatedVerifierChild"] and signer["replicaLayoutAndEvidenceMatchedExactly"]
            and signer["fixtureDistributionRejectedByProductionDigest"]
            and signer["productionRefusedMissingCanonicalReservation"] and signer["extraDistributionMemberRejected"]
            and signer["sealedProductionReads"]==0 and not signer["canonicalWrites"]
            and not signer["scienceAdmission"] and not signer["pixInsightStarted"],"SIGNER_SCOPE")
    dependencies = {
        "nativeExecution": [
            {"pending":"Obtain the real elevated test-service receipt on DSG-Shared in Session 0.",
             "evidence":"SCM witness receipt plus its independent cleanup and canonical-state readback.",
             "dependency":"Windows administrative context"},
            {"pending":"Qualify the complete launcher through the attested signer and observer.",
             "evidence":"Actual restricted-token channels and role-bound observer evidence, then ARB and RQ on exact complete bytes.",
             "dependency":"Session 0 qualification"},
            {"pending":"Obtain coordinator admission before the PixInsight orientation probe.",
             "evidence":"Recorded live R4 admission, native window/output/exit and the authenticated release.",
             "dependency":"Exact approved launch chain"},
            {"pending":"Bind the released orientation layout to the separate reviewed science plan.",
             "evidence":"Approved orientation provenance, exact signed plan, new R4 decision, reproducible scientific outcomes.",
             "dependency":"Verified native orientation"},
        ],
        "githubDelivery": [
            {"pending":"Confirm destination, recipients and permitted use for mixed contents.",
             "evidence":"Authenticated Owner decision with scope and rights that match the original capsule.",
             "dependency":"Owner and applicable source conditions"},
            {"pending":"Transfer approved bytes and reconstruct them with only remotely supplied inputs.",
             "evidence":"Fresh download with original ZIP digest and independent knowledge-file verification.",
             "dependency":"Approved distribution scope"},
        ],
    }
    knowledge = encode(dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V299",baseVersion=parent["baseVersion"],
        parentSha256=sources["knowledge"][2],delivery=parent["delivery"],
        finalKnowledgeAccepted=False,scientificClosures=0,dependencies=dependencies,
        additions=dict(
            continuumDiagnostics=dict(deMcelsN662SignMatches=4,deMcelsSubtractionSignMatches=8,
                 comparisonsPerEstimator=8,positiveShortMuseA=True,shortMuseCNotCovered=True,
                 hAlphaStabilityByRadius=h_alpha_stability),
            exactHistoricalRestore=dict(remoteDirectMembers=22,localCompressedStreams=10,
                 capsuleSha256=restore["originalCapsuleSha256"],remoteOnly=False),
            scmWitnessReadback=dict(fixtureRejections=14,missingActualServiceWin32=1060,
                 actualElevatedReceiptFound=False),
            orientationSigner=dict(independentFixtureVerifierReturned=True,
                 nativeReceiptRequired=True,canonicalRefusalBeforeKeyRead=True))))
    links = {
        "DIFFUSE_BACKGROUND/2": ["demcels","muse","continuum"],
        "DIFFUSE_BACKGROUND/3": ["demcels","continuum"],
        "FILTER_COLOR/1": ["demcels","muse"],
        "VERSION_BACKEND/1": ["signer","scm"],
        "VERSION_BACKEND/2": ["signer","scm"],
        "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04": ["signer","scm"],
        "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_01": ["restore"],
        "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_05": ["restore"],
        "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_06": ["restore"],
        "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_07": ["restore"],
        "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_08": ["restore"],
    }
    table = axes | owners
    for key, refs in links.items():
        require("additionalEvidenceV299" not in table[key],"IMMUTABLE_LINK")
        table[key]["additionalEvidenceV299"] = dict(references=refs,statusChanged=False)
    keys = ("schema","previousLedgerSha256","knowledgeSha256","scientificClosuresAdded")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V299",previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge),scientificClosuresAdded=0,
                  reconciliationV299=dict(sources=sources,criteriaSupplemented=sorted(links),dependencies=dependencies))
    reverse = deepcopy(ledger)
    for row in reverse["axes"]+reverse["ownerCriteria"]:
        row.pop("additionalEvidenceV299",None)
    del reverse["reconciliationV299"]
    for key in keys:
        reverse[key]=previous[key]
    require(reverse==previous,"UNSCOPED_CHANGE")
    destination.mkdir()
    for name,value in (("conoscenza-v299.json",knowledge),("rendiconto-v299.json",encode(ledger))):
        with (destination/name).open("xb") as stream:
            stream.write(value)
        print(name,digest(value))


if __name__=="__main__":
    consolidate(Path(sys.argv[1]),Path(sys.argv[2]))