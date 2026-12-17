"""Reconcile the published ZTF and R18 observations into BKL-046 v366."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys

MANIFEST="11602b9108a0711063a54088c15a3aa1536a89c86ca6b179c926c83575348802"
ARCHIVES="950bd9df3d86125e352d170535e705762243aaa75fd0cf8c2dd2faaf100ca643"
TECHNICAL=("resume","persist","lock","handle","sender","preflight","issuer")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(raw):
    return sha256(raw).hexdigest()


def exact(path, digest):
    raw=path.read_bytes()
    require(sha(raw)==digest,path.name)
    return raw


def encode(obj):
    return (json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode()


def sources(root):
    manifest=json.loads(exact(root/"fonti.json", MANIFEST))
    raw={}
    for source in manifest["files"]:
        name=source["name"]
        require(name not in raw and source["file"]==name+".json",name)
        contents=exact(root/"fonti"/source["file"],source["sha256"])
        blob=sha1(f"blob {len(contents)}\0".encode()+contents).hexdigest()
        require(blob==source["gitBlob"] and len(contents)==source["bytes"],name)
        raw[name]=contents
    require(len(manifest["lineage"])==10 and len(raw)==32,"frozen source scope")
    require(manifest["lineage"][0]["parent"]==manifest["base"] and
            manifest["lineage"][-1]["commit"]==manifest["head"],"lineage boundaries")
    require(all(a["commit"]==b["parent"] for a,b in zip(manifest["lineage"],manifest["lineage"][1:])),
            "sequential ancestry")
    return raw,{name:json.loads(contents) for name,contents in raw.items()},manifest


def review_chains(raw, docs):
    chains={}
    for name in TECHNICAL:
        a,q=(docs[name+suffix] for suffix in ("-arb","-rq"))
        digest=sha(raw[name])
        for record in (a,q):
            if name=="resume":
                require(record["decision"]=="APPROVED_TECHNICAL" and record["independentReplayVerified"] and
                        not record["operationalAuthorization"],name)
            else:
                require(record["decision"].startswith("APPROVED_TECHNICAL_") and
                        record["independentReplayIdentical"] and not record["signedProductionAuthorization"],name)
            bound=record.get("reportSha256") or record["fileSha256"]["riscontro.json"]
            require(bound==digest,name+" review report")
        require(a["reviewer"]!=q["reviewer"] and q["arbNoteSha256"]==sha(raw[name+"-arb"]),name+" review order")
        chains[name]={"reportSha256":digest,"arbSha256":sha(raw[name+"-arb"]),
                      "rqSha256":sha(raw[name+"-rq"]),"operationalAuthorization":False}
    return chains


def scientific_evidence(docs):
    wide,summary=(docs[name] for name in ("wide-riscontro","wide-sintesi"))
    require(wide["historicalReplayExact"] and wide["visits"]==10 and wide["commonStars"]==27 and
            len(wide["folds"])==4 and wide["nativeExecutions"]==wide["scientificClosures"]==0,"wide science")
    require(summary["visitComparisons"]==40 and summary["pairComparisons"]==20 and
            sum(n for factor,n in summary["wideFactors"].items() if float(factor)<.9)==22,"wide summary")
    score=summary["photometry"]["absoluteMedian"]
    require(score["sharedPair_vs_nominal"]["lower"]==13 and score["wide_vs_nominal"]["lower"]==3,"wide result")
    original,exploratory=(docs[name] for name in ("epochs-riscontro-originale","epochs-riscontro-esplorativo"))
    require(original["pairsPlanned"]==exploratory["pairsPlanned"]==10 and
            original["ps1Selection"]==original["pairsScored"]==0 and
            exploratory["ps1Selection"]==65 and exploratory["pairsScored"]==3,"epochs scope")
    scored=[row for row in exploratory["pairs"] if "widths" in row]
    require(sorted(len_ for len_ in (row["sharedStars"] for row in scored))==[8,9,18] and
            sorted(row["visits"][0][:4] for row in scored)==["2021","2023","2025"] and
            all(row["group"]=="lunar" for row in scored),"epochs cohort")
    metrics=exploratory["comparison"]["1.1"]
    require(metrics["absoluteMedianMag"]["lower"]==metrics["centeredP90Mag"]["lower"]==3,"epoch transfer")
    expansion=docs["coverage-riscontro"]
    require(expansion["originalReportReplayed"] and expansion["pairsScored"]==3 and
            expansion["visitsExpanded"]==expansion["fullQuadrantsAvailable"]==0 and
            expansion["rangeResponsesWithFitsPrefix"]==3,"actual expanded footprint")
    footprint=expansion["visitDiagnostics"]["20250812211968"]["comparisonFootprint"]
    require(all(row["candidate"]==[475,475] and not row["containsOriginalCorners"] and not row["morePixels"]
                for row in footprint.values()),"geometry check")
    failures=[item["error"] for name in ("coverage-acquisizione","coverage-recupero")
              for visit in docs[name]["cutouts"] for item in visit["attempts"]]
    require(len(failures)==176 and all("503" in error for error in failures),"cutout attempts")
    require(all(doc["nativeExecutions"]==doc["scientificClosures"]==0
                for doc in (wide,original,exploratory,expansion)),"no scientific closures")
    return dict(axes=["PSF_PIXEL/3","PSF_PIXEL/4"], originalStars=30, matchedStars=27,
                evaluatedHeldSplitVisits=40, widerGridChoicesBelowOriginalFloor=22,
                sharedPairRepeatabilityImproved=13, perVisitWideRepeatabilityImproved=3,
                sharedPairComparisons=20, pairFactorUpperLimitSelections=13,
                originalIsolationRuleSupportedStarsInTransfer=0,
                transferExploratory=True, transferTrainingYear=2019, transferEvaluationYears=[2021,2023,2025],
                plannedIndependentPairs=10, supportedIndependentPairs=3, transferFixedFactor=1.1,
                transferPhotometricMedianDifference=metrics["absoluteMedianMag"]["medianDifference"],
                transferCenteredP90MedianDifference=metrics["centeredP90Mag"]["medianDifference"],
                expandedCoverageQualifiedVisits=0, archivalHttp503=176,
                fullQuadrantsRecovered=0, crowdedFieldQualified=False, absoluteCalibrationQualified=False,
                scientificClosures=0)


def technical_evidence(raw,docs,chains):
    resume=docs["resume"]
    require(len(resume["cases"])==4 and all(row["holdReservation"] and not row["released"]
                                            for row in resume["cases"]),"initial resume scope")
    for key in ("persist","lock","handle","sender"):
        doc=docs[key]
        require(doc["canonicalRegistryAccesses"]==0 and not doc["productionQualified"] and
                not doc["nativeAdmissionRequested"] and not doc["pixInsightStarted"],key)
        require(len(doc["cases"])==4 and doc["abruptCase"]["injectedControllerExitCode"]==74,key+" replay")
        recovery=doc["abruptCase"]["independentReadback"]
        require(recovery=={"state":"RETURN_RECORDED","holdReservation":True,
                           "resumeAllowed":False,"releaseAllowed":False},key+" retention")
    require(docs["persist"]["abruptCase"]["evidenceFilesUnchanged"] and
            docs["lock"]["abruptCase"]["originalLockHeldThroughoutReadback"] and
            docs["handle"]["abruptCase"]["metadataAliasUnderContentionRejected"] and
            docs["sender"]["abruptCase"]["independentOpenOfSameFileRejectedAsSenderSource"],
            "recovery progression")
    preflight,test,body,issuer=(docs[key] for key in ("preflight","preflight-test","preflight-body","issuer"))
    require(preflight["arbDraft"]==body and preflight["arbDraftSha256"]==sha(raw["preflight-body"]) and
            not preflight["arbDraftSigned"] and not preflight["rqDraftIssued"] and
            preflight["protectedEntryStatus"]=="R4_COMMON_REVIEW_TRUST_ANCHOR_REQUIRED","unsigned authority")
    require(test["unsignedArbDraftRejected"] and test["rqOverOtherSignedArbRejected"] and
            not test["productionAuthorityEstablished"],"common preflight test")
    require(len(issuer["rejectionCases"])==13 and issuer["idempotentWithoutSigning"] and
            issuer["assembledFilesInMemory"]==7 and issuer["rqVerifiedExactArb"] and
            not issuer["scmTouched"] and not issuer["productionTrustEstablished"],"issuer scope")
    require(preflight["subjectSha256"]==issuer["subjectSha256"]==body["subjectSha256"],"shared common subject")
    return dict(reviewBindings=chains, originalResumeCases=4, subsequentRecoveryCasesPerBank=5,
                lockCustodyDuringReadbackVerifiedInReplica=True,senderKernelObjectVerifiedInReplica=True,
                approvedServiceIdentityQualified=False, commonSubjectSha256=issuer["subjectSha256"],
                commonArbUnsignedSha256=preflight["arbDraftSha256"], commonTrustAttested=False,
                sequentialIssuerNegativeCases=13, concurrentIssuerQualified=False,
                productionCustodyQualified=False, canonicalDeploymentAuthorized=False,
                nativeAdmissionRequested=False)


def main(root,output):
    raw,docs,manifest=sources(root)
    knowledge,ledger=(docs[key] for key in ("knowledge","ledger"))
    require(knowledge["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V365" and
            ledger["schema"]=="BKL046_RESIDUAL_LEDGER_V365" and ledger["knowledgeSha256"]==sha(raw["knowledge"]),
            "v365 parent binding")
    require(ledger["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7),"unchanged coverage")
    require(len(ledger["axes"])==25 and all(row["open"] for row in ledger["axes"]) and
            len(ledger["ownerCriteria"])==19 and
            all(row["status"]=="NOT_YET_SATISFIED" for row in ledger["ownerCriteria"]) and
            not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],"open outcomes")
    archives=json.loads(exact(root/"archivi.json",ARCHIVES))
    require(len(archives)==10 and len({row["file"] for row in archives})==10 and
            all(row["bytes"]>0 and row["copies"]==["H","K"] for row in archives),"archive readback")
    science=scientific_evidence(docs)
    require(set(science["axes"])<={axis["id"] for axis in ledger["axes"]},"known axes")
    evidence=dict(ztfEmpiricalPSF=science,r18=technical_evidence(raw,docs,review_chains(raw,docs)),
                  sourceInterval=dict(base=manifest["base"],head=manifest["head"],commits=10),
                  pairedArchiveReadbackSha256=ARCHIVES,pairedArchivesVerified=10)
    new_knowledge=dict(knowledge,schema="BKL046_KNOWLEDGE_INCREMENT_V366",baseVersion=365,
                       parentSha256=sha(raw["knowledge"]),incrementV366=evidence,sourcePinsV366=manifest["files"])
    data=encode(new_knowledge)
    new_ledger=dict(ledger,schema="BKL046_RESIDUAL_LEDGER_V366",knowledgeSha256=sha(data),
                    previousLedgerSha256=sha(raw["ledger"]),reconciliationV366=dict(
                        allScientificAxesPreserved=True,allOwnerCriteriaPreserved=True,
                        evidence=evidence,sourcePins=manifest["files"]))
    for key in ledger.keys()-{"schema","knowledgeSha256","previousLedgerSha256"}:
        require(new_ledger[key]==ledger[key],key)
    for key in knowledge.keys()-{"schema","baseVersion","parentSha256"}:
        require(new_knowledge[key]==knowledge[key],key)
    output.mkdir()
    (output/"conoscenza-v366.json").write_bytes(data)
    (output/"rendiconto-v366.json").write_bytes(encode(new_ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))