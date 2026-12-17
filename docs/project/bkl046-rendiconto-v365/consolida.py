"""Reconcile the v365 increment from exact published BKL-046 records."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys

TECHNICAL = ("inherit", "suspend", "custodian", "crash", "journal", "signed", "runtime", "acl")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(raw):
    return sha256(raw).hexdigest()


def encode(document):
    return (json.dumps(document, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)
            + "\n").encode()


def sources(root):
    pins = json.loads((root / "fonti.json").read_bytes())
    raw = {}
    for entry in pins:
        name = entry["name"]
        require(name not in raw and entry["file"] == name + ".json", name)
        contents = (root / "fonti" / entry["file"]).read_bytes()
        blob = sha1(f"blob {len(contents)}\0".encode() + contents).hexdigest()
        require((len(contents), sha(contents), blob) ==
                (entry["bytes"], entry["sha256"], entry["gitBlob"]), name)
        raw[name] = contents
    roster = {"knowledge", "ledger", "psf", "ia", "archive"}
    roster |= {f"{name}{suffix}" for name in TECHNICAL for suffix in ("", "-arb", "-rq")}
    require(raw.keys() == roster, "source coverage")
    return raw, {key: json.loads(value) for key, value in raw.items()}, pins


def review_chain(raw, docs):
    reviews = {}
    for name in TECHNICAL:
        a, q = docs[name + "-arb"], docs[name + "-rq"]
        report = sha(raw[name])
        for receipt in (a, q):
            require(receipt["decision"] == "APPROVED_TECHNICAL" and
                    receipt["independentReplayVerified"] and receipt["reportSha256"] == report and
                    not receipt["operationalAuthorization"], name)
        require(a["reviewer"] != q["reviewer"] and q["arbNoteSha256"] == sha(raw[name + "-arb"]), name)
        reviews[name] = dict(reportSha256=report, arbSha256=sha(raw[name + "-arb"]),
                             rqSha256=sha(raw[name + "-rq"]), operationalAuthorization=False)
    return reviews


def scientific_evidence(docs):
    psf, ia = docs["psf"], docs["ia"]
    require(psf["schema"] == "BKL046_WFC3_F606W_WINGS_SCALE_TRANSFER_V1" and psf["fields"] == 2,
            "PSF transfer")
    require(not psf["individualPeaksAreIndependentVisits"] and psf["scientificClosures"] == 0,
            "PSF support")
    selected = {}
    for direction, n in (("47TucToLMC", 6), ("LMCTo47Tuc", 16)):
        cell = psf["transfers"][direction]
        require(cell["heldPeaks"] == len(cell["rows"]) == n, direction)
        focus = cell["summary"]["focus"]
        ref = cell["summary"]["circular"]["raw"]
        absolute = [focus["raw"]["absIntegrated"], focus["transferred"]["absIntegrated"]]
        joint = sum(row["focus"]["transferred"]["pixelL2"] < row["circular"]["raw"]["pixelL2"] and
                    row["focus"]["transferred"]["absIntegrated"] < row["circular"]["raw"]["absIntegrated"]
                    for row in cell["rows"])
        require(ref["absIntegrated"] < absolute[1] < absolute[0], direction)
        selected[direction] = dict(heldPeaks=n, integratedErrorMedianBeforeAfter=absolute,
                                   circularIntegratedErrorMedian=ref["absIntegrated"], jointWins=joint)
    require(ia["caseCount"] == 12 and ia["comparedLabels"] == 216 and
            ia["independentConfirmatoryUnits"] == ia["actionsAuthorized"] == ia["newModelCalls"] == 0,
            "IA witness scope")
    majority = ia["summary"]["guarded_both_models_majority"]
    unanimity = ia["summary"]["guarded_both_models_unanimous"]
    require(majority["wrongExplicit"] == 1 and majority["abstentionsOnDecidable"] == 5 and
            unanimity["correctExplicit"] == 0 and unanimity["abstentionsOnDecidable"] == 8,
            "IA consensus outcomes")
    require(psf["nativeExecutions"] == ia["nativeExecutions"] == 0, "offline scope")
    return dict(
        psfWings=dict(axes=["PSF_PIXEL/3", "PSF_PIXEL/4"], transfers=selected, generalizationQualified=False),
        iaAgreement=dict(axes=["VERSION_BACKEND/2", "VERSION_BACKEND/3"], sourceCases=12,
                         historicalLabels=216, majority=majority, unanimity=unanimity,
                         independentConfirmatoryUnits=0, actionsAuthorized=0))


def technical_evidence(docs, reviews):
    for name in TECHNICAL:
        item = docs[name]
        require(not item["nativeAdmissionRequested"] and not item["pixInsightStarted"] and
                item["canonicalRegistryAccesses"] == 0, name)
    inherit = {row["case"]: row for row in docs["inherit"]["cases"]}
    require(inherit["explicit"]["exclusiveWhileWitnessAlone"] and
            not inherit["omitted"]["exclusiveWhileWitnessAlone"], "inherited exclusive handle")
    require(len(docs["suspend"]["cases"]) == len(docs["custodian"]["cases"]) == 4 and
            sum(row["witnessRan"] for row in docs["suspend"]["cases"]) ==
            sum(row["witnessRan"] for row in docs["custodian"]["cases"]) == 1, "resume controls")
    crashed = {row["case"]: row for row in docs["crash"]["cases"]}
    require(len(crashed) == 4 and all(row["separateProcessRecovery"]["sameRequestBlocked"] and
            row["separateProcessRecovery"]["alteredRequestBlocked"] for row in crashed.values()), "recovery guard")
    for mode in ("intent-before-call", "call-before-receipt"):
        require(crashed[mode]["separateProcessRecovery"]["state"] == "OUTCOME_UNKNOWN_NO_RETRY", mode)
    require(crashed["call-before-receipt"]["witnessRan"] and not crashed["intent-before-call"]["witnessRan"],
            "receipt ambiguity")
    journal = docs["journal"]["cases"]
    require(len(journal) == 13 and sum(row["readback"]["state"] == "RETURN_RECORDED" for row in journal) == 1,
            "journal classification")
    require(all(row["readback"]["holdReservation"] and not row["readback"]["resumeAllowed"] and
                not row["readback"]["releaseAllowed"] for row in journal), "journal scope")
    signed = docs["signed"]["cases"]
    require(len(signed) == 14 and sum(row["classifierStarts"] == 0 for row in signed) == 11 and
            not docs["signed"]["operationalTrustAttested"], "signed fixture scope")
    runtime, acl = docs["runtime"], docs["acl"]
    require(runtime["sourceReportSha256"] == reviews["signed"]["reportSha256"] and
            runtime["signedFixtureCases"] == 14 and runtime["runtimeFiles"] == acl["runtimeFiles"] == 782 and
            runtime["runtimeManifestSha256"] == acl["runtimeManifestSha256"], "runtime evidence binding")
    require(acl["runtimeDirectories"] == 57 and acl["installedObjectsWithWriteOrAdminAccess"] ==
            acl["unexpectedInstalledErrorCodes"] == 0 and
            acl["writableFixture"]["directory"]["addFile"] == 0 and not acl["serviceTokenQualified"],
            "ACL scope")
    return dict(reportAndReviewBindings=reviews, controlledRecoveryCases=4, ntfsJournalCases=13,
                signedJournalCases=14, signedRejectedBeforeNtfs=11, runtimeFilesVerified=782,
                runtimeDirectoriesProbed=57, ordinaryTokenWriteAccessOnRuntime=0,
                ordinaryTokenWriteAccessOnStaging=True, operationalTrustAttested=False,
                productionStagingQualified=False, scmTokenQualified=False,
                productionLauncherQualified=False, nativeAdmissionRequested=False)


def archival_evidence(archive):
    h, k = (archive["volumes"][key] for key in ("H", "K"))
    require(h == k and h["knowledgeBytes"] == 1153824341 and h["embeddedReports"] == 708 and
            h["knowledgeSections"] == 141 and h["directMembers"] == 32 and h["nestedMembers"] == 69,
            "Two volume readback")
    require(archive["uncompressedTemporaryFileBytes"] == 0 and not archive["publisherInvoked"] and
            not archive["completeGithubTransferVerified"] and not archive["distributionAuthorized"],
            "Historical custody scope")
    return dict(capsuleSha256=h["capsuleSha256"], knowledgeSha256=h["knowledgeSha256"],
                volumeEvidence=h, verifiedVolumes=["H", "K"], completeGithubTransferVerified=False)


def main(root, output):
    raw, docs, pins = sources(root)
    knowledge, ledger = docs["knowledge"], docs["ledger"]
    require(knowledge["schema"] == "BKL046_KNOWLEDGE_INCREMENT_V364" and
            ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V364" and
            sha(raw["knowledge"]) == ledger["knowledgeSha256"], "prior binding")
    require(ledger["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
            scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7), "prior coverage")
    require(len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"]) and
            len(ledger["ownerCriteria"]) == 19 and
            all(row["status"] == "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"]), "prior scope")
    require(not knowledge["finalKnowledgeAccepted"] and not ledger["finalKnowledgeAccepted"] and
            not ledger["completeGithubTransferVerified"], "prior acceptance")
    science = scientific_evidence(docs)
    require({axis for evidence in science.values() for axis in evidence["axes"]} <=
            {row["id"] for row in ledger["axes"]}, "Existing axes")
    evidence = dict(science, historicalCustody=archival_evidence(docs["archive"]),
                    r18Recovery=technical_evidence(docs, review_chain(raw, docs)))
    updated_knowledge = dict(knowledge, schema="BKL046_KNOWLEDGE_INCREMENT_V365", baseVersion=364,
                             parentSha256=sha(raw["knowledge"]), incrementV365=evidence, sourcePinsV365=pins)
    data = encode(updated_knowledge)
    updated_ledger = dict(ledger, schema="BKL046_RESIDUAL_LEDGER_V365", knowledgeSha256=sha(data),
                          previousLedgerSha256=sha(raw["ledger"]), reconciliationV365=dict(
                              allScientificAxesPreserved=True, allOwnerCriteriaPreserved=True,
                              evidence=evidence, sourcePins=pins))
    for key in ledger.keys() - {"schema", "knowledgeSha256", "previousLedgerSha256"}:
        require(updated_ledger[key] == ledger[key], key)
    output.mkdir()
    (output / "conoscenza-v365.json").write_bytes(data)
    (output / "rendiconto-v365.json").write_bytes(encode(updated_ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
