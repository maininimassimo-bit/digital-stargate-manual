"""Reconcile pinned R4 and ZTF evidence without promoting scientific closure."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(record):
    return (json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def verified_sources(root):
    pins = json.loads((root / "fonti.json").read_bytes())
    raw_sources = {}
    for pin in pins:
        name = pin["name"]
        need(name not in raw_sources and pin["file"] == name + ".json", "Duplicate or ambiguous input")
        raw = (root / "fonti" / pin["file"]).read_bytes()
        header = f"blob {len(raw)}\0".encode()
        need((len(raw), digest(raw), sha1(header + raw).hexdigest()) ==
             (pin["bytes"], pin["sha256"], pin["gitBlob"]), name)
        raw_sources[name] = raw
    need(set(raw_sources) == {"knowledge", "ledger", "arb", "permit", "launch", "release",
                              "nodeRelease", "reviews", "attestation", "m20"}, "Source roster")
    return pins, raw_sources, {name: json.loads(raw) for name, raw in raw_sources.items()}


def custody_facts(s):
    arb = s["arb"]
    need(arb["status"] == "BLOCKED" and not arb["signed"] and not arb["rqRequested"], "ARB decision")
    permit = s["permit"]["cases"]
    need(permit == {
        "original":"ARCHIVED", "absent":"REFUSED", "substituted":"REFUSED",
        "same_bytes_replacement":"REFUSED", "after_retention":"REFUSED", "directory_replacement":"REFUSED",
        "collision":"REFUSED_ORIGINAL_KEPT", "primary_error":"CUSTODY_PRIMARY_CLOSE_RECORDED",
        "close_after_rename_error":"FINAL_PRESERVED_ERROR_PROPAGATED",
    }, "Permit regression roster")
    launch = s["launch"]["cases"]
    need({name: (row["childCreated"],row["effectObserved"]) for name,row in launch.items()} ==
         {"carrier_live":(True,True),"carrier_lost_before_call":(False,False),
          "carrier_lost_with_child":(True,True)}, "Launch boundary")
    common = {"BKL-046", "BKL-049", "BKL-051"}
    for mode, row in launch.items():
        expected = ("HOST_BUSY_OR_LOCK_UNAVAILABLE" if mode == "carrier_live" else
                    "UNRESOLVED_PREVIOUS_RESERVATION_NO_AUTOMATIC_RECOVERY")
        need(row["contenderVerdicts"] == dict.fromkeys(common, expected) and row["originalRecordsIntact"]
             and row["releaseReceiptAbsent"], "Concurrent admission")

    release = s["release"]["cases"]
    changes = {slot + ":" + kind for slot in ("active", "acquired", "original")
               for kind in ("edited", "same_bytes")}
    expected_release = dict.fromkeys(changes, (True,False,False))
    expected_release.update(valid=(False,True,True),response_lost=(False,True,False),
                            disposition_failed=(True,True,False))
    need({name:(row["activePresent"],row["receiptPresent"],row["acknowledgement"])
          for name,row in release.items()} == expected_release, "Release observations")
    node = s["nodeRelease"]
    need(node["formalParentCompletionSimulated"], "Node scope")
    need({name:(row["retained"],row["receiptPresent"],row["releasedConfirmed"]) for name,row in
          node["cases"].items()} == {"valid":(False,True,True), "response-lost":(False,True,False),
                                       "disposition-failed":(True,True,False)}, "Node observations")
    need(all(row["releaseWrites"] == 1 and row["repeatedReleaseRefused"] for row in node["cases"].values()),
         "Node no resend")
    return dict(blockedReview=arb, permitCorrectionReplicaCases=len(permit), colocatedLaunch=launch,
                guardianReleaseCases=len(release), nodeRelease=node["cases"],
                nodeFormalCompletionSimulated=True)


def review_facts(s):
    reviews = s["reviews"]
    need(reviews["ephemeralCommonAndScientificReviews"] and not reviews["productionPolicyInstalled"],
         "Review key provenance")
    need(reviews["descriptorRows"] == 78 and len(reviews["results"]) == 2, "Review scope")
    expected = {"outsider","other-subject","other-operation","other-arb","wrong-scope",
                "negative-arb","changed-after-install"}
    for experiment in reviews["results"]:
        cases = experiment["cases"]
        need(set(cases) == expected | {"valid"} and cases["valid"]["leaseFilePresent"] and
             cases["valid"]["childCount"] == 3, "Review controls")
        need(all(cases[name]["childCount"] == 0 and not cases[name]["leaseFilePresent"] for name in expected)
             and cases["changed-after-install"]["restoredBytesStillRefused"], "Review rejection before lease")
    attestation = s["attestation"]
    need(not attestation["ownerAttestationCandidateFound"] and attestation["pr"].endswith("/pull/659"),
         "Attestation scope must be reviewed again if changed")
    return dict(rejectedBeforeAdmission=14, controlsReplicaOnly=2,
                ownerCommonScopeAttestationFound=False, attestationObservation=attestation)


def science_facts(source):
    need(source["nativeExecutions"] == source["scientificClosures"] == 0, "ZTF offline result")
    results = source["results"]
    need({key: (row["maximumMatches"],row["assignmentCount"]) for key,row in results.items()} ==
         {"strict":(1,1),"wide":(5,14),"sameYearOnly":(5,576)}, "Maximum coverage")
    facts = {}
    for key, row in results.items():
        metrics = {}
        for name, values in row["outcomes"].items():
            low, high, positives = (values[k] for k in ("minimumMedian","maximumMedian","positiveMedians"))
            need(low <= values["originalSelectedMedian"] <= high and
                 positives + values["negativeMedians"] + values["zeroMedians"] == row["assignmentCount"],
                 "ZTF bounds and counts")
            metrics[name] = dict(minimum=low, maximum=high, positiveAssignments=positives)
        need(metrics["localIntensityDn"]["positiveAssignments"] == row["assignmentCount"], "Intensity sign")
        facts[key] = dict(assignments=row["assignmentCount"], maximumMatches=row["maximumMatches"],
                          metrics=metrics)
    wide = facts["wide"]["metrics"]["robustNoiseDn2"]
    need(wide["minimum"] < 0 < wide["maximum"] and wide["positiveAssignments"] == 6, "Noise sign changes")
    return dict(frozenVisits=56, eligibleMaximumMatchings=facts, observationalAssociationOnly=True)


def main(root, output):
    pins, raw, sources = verified_sources(root)
    previous_ledger, previous_knowledge = sources["ledger"], sources["knowledge"]
    need(previous_ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V341" and
         previous_knowledge["schema"] == "BKL046_KNOWLEDGE_INCREMENT_V341" and
         previous_ledger["knowledgeSha256"] == digest(raw["knowledge"]), "v341 lineage")
    coverage = dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                    scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    need(previous_ledger["coverage"] == coverage and len(previous_ledger["axes"]) == 25 and
         all(axis["open"] for axis in previous_ledger["axes"]) and
         len(previous_ledger["ownerCriteria"]) == 19, "Ledger coverage")
    need(not previous_ledger["completeGithubTransferVerified"] and
         not previous_ledger["finalKnowledgeAccepted"], "Final acceptance state")
    for name in ("launch", "release", "nodeRelease", "reviews"):
        row = sources[name]
        need(row["canonicalRegistryAccesses"] == 0 and not row["nativeAdmissionRequested"] and
             not row["pixInsightStarted"], name)
    need(not sources["permit"]["admissionRequested"] and not sources["permit"]["pixInsightStarted"],
         "Permit replica scope")
    observation_raw = (root / "osservazione.json").read_bytes()
    observation = json.loads(observation_raw)
    need(observation["host"] == "DSG-SHARED" and observation["pixInsightProcesses"] == 0 and
         observation["marsService"] == {"status":"Stopped","startType":"Disabled"} and
         observation["branchHead"] == next(pin["commit"] for pin in pins if pin["name"] == "m20"), "VM observation")
    evidence = dict(
        r4=custody_facts(sources), reviews=review_facts(sources), ztfM20=science_facts(sources["m20"]),
        productionObservation=observation, approvedProductionDecision=None,
        openBoundaries=[
            "Permission after custodian loss still requires an accepted plan and integrated R17-01 proof.",
            "R17-02 replica results do not replace review and canonical R4 admission.",
            "Common scope attestation and operational ARB/RQ signatures remain outstanding.",
            "ZTF results do not identify a causal effect or close an axis.",
        ])
    knowledge = dict(previous_knowledge, schema="BKL046_KNOWLEDGE_INCREMENT_V342", baseVersion=341,
                     parentSha256=digest(raw["knowledge"]), scientificClosures=0, finalKnowledgeAccepted=False,
                     incrementV342=evidence, sourcePinsV342=pins, observationSha256V342=digest(observation_raw))
    knowledge_raw = encode(knowledge)
    ledger = dict(previous_ledger, schema="BKL046_RESIDUAL_LEDGER_V342", knowledgeSha256=digest(knowledge_raw),
                  previousLedgerSha256=digest(raw["ledger"]),
                  reconciliationV342=dict(allScientificAxesPreserved=True, allOwnerCriteriaPreserved=True,
                                          evidence=evidence, sourcePins=pins))
    for k in previous_ledger.keys() - {"schema","knowledgeSha256","previousLedgerSha256"}:
        need(previous_ledger[k] == ledger[k], "Preserve prior ledger attribute " + k)
    output.mkdir()
    with (output / "conoscenza-v342.json").open("xb") as file:
        file.write(knowledge_raw)
    with (output / "rendiconto-v342.json").open("xb") as file:
        file.write(encode(ledger))


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
