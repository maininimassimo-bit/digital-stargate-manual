"""Reconcile technical custody evidence without changing the scientific closure ledger."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(record):
    return (json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def main(root, dest):
    pins = json.loads((root / "fonti.json").read_bytes())
    raw_sources = {}
    for pin in pins:
        raw = (root / "fonti" / pin["file"]).read_bytes()
        header = f"blob {len(raw)}\0".encode()
        require((len(raw), digest(raw), sha1(header + raw).hexdigest()) ==
                (pin["bytes"], pin["sha256"], pin["gitBlob"]), pin["name"])
        require(pin["name"] not in raw_sources, "duplicate source")
        raw_sources[pin["name"]] = raw
    source = {name: json.loads(raw) for name, raw in raw_sources.items()}
    require(set(source) == {"knowledge", "ledger", "transit", "suspended", "second", "permit"}, "scope")
    ledger, knowledge = source["ledger"], source["knowledge"]
    require(ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V340" and
            knowledge["schema"] == "BKL046_KNOWLEDGE_INCREMENT_V340" and
            ledger["knowledgeSha256"] == digest(raw_sources["knowledge"]), "chain")
    require(ledger["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
            scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7), "coverage")
    require(len(ledger["axes"]) == 25 and all(a["open"] for a in ledger["axes"]) and
            len(ledger["ownerCriteria"]) == 19, "criteria")
    require(not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "delivery state")
    for name in ("transit", "suspended", "second", "permit"):
        row = source[name]
        require(not row["pixInsightStarted"] and not row["nativeAdmissionRequested"] and
                row["canonicalRegistryAccesses"] == 0, name)

    transit = source["transit"]["loss"]
    require(len(transit) == 1 and transit[0]["startInTransitRefusedAtCustodyBoundary"] and
            transit[0]["nativeCallbackNotReached"] and transit[0]["afterGuardianExitWin32"] == 32,
            "original in-transit case")
    suspended = source["suspended"]["cases"]
    require(suspended["live"]["childCodeExecuted"] and suspended["afterRecheck"]["childCodeExecuted"] and
            not suspended["beforeRecheck"]["childCodeExecuted"], "Windows suspend boundary")
    milestones = {"BKL-046", "BKL-049", "BKL-051"}
    second = source["second"]
    require(second["controls"] == {m: "LEASE_READY" for m in milestones}, "clean controls")
    stages = second["loss"]["stages"]
    busy = {"childExitedParentLive", "custodianGoneBeforeChild", "originalChildLive"}
    require(set(stages) == busy | {"parentExitedActiveRetained"}, "second admission stages")
    for stage, decisions in stages.items():
        expected = ("HOST_BUSY_OR_LOCK_UNAVAILABLE" if stage in busy else
                    "UNRESOLVED_PREVIOUS_RESERVATION_NO_AUTOMATIC_RECOVERY")
        require(decisions == {m: expected for m in milestones}, stage)
    require(second["loss"]["retainedOriginalRecords"] == 3 and
            second["loss"]["releaseReceiptAbsent"], "retained records")
    permit = source["permit"]["cases"]
    expected = {"live": (True, 1), "lostAfterPermit": (True, 1),
                "lostBeforePermit": (False, 0), "wrongOriginal": (False, 0)}
    require({key: (row["permitPublished"], row["sourceEffects"]) for key, row in permit.items()} ==
            expected, "publication boundary")
    require(all(row["originalNodeExitVerified"] and row["retainedFixtureRecords"] == 3
                and row["releaseReceiptAbsent"] for row in permit.values()), "original exits")
    observation_raw = (root / "osservazione.json").read_bytes()
    observation = json.loads(observation_raw)
    require(observation["host"].upper() == "DSG-SHARED" and
            observation["branchHead"] == next(p["commit"] for p in pins if p["name"] == "permit") and
            observation["matchingOwnerAttestationComments"] == 0 and
            observation["scm"]["pixInsightClosed"] and observation["scm"]["receipts"] == 0,
            "live VM and GitHub observation")

    evidence = {
        "originalInTransit": transit[0],
        "suspendedStartup": suspended,
        "secondAdmission": {"controls": second["controls"], "stages": stages, "refusals": 12},
        "boundPreEffectsPermit": permit,
        "acceptedProductionDecision": None,
        "openTechnicalBoundaries": [
            "The original Windows process can start after custodian loss following the last live check.",
            "A published permit remains usable after custodian loss. Review the required revocation semantics.",
            "The approved common source and full scientific launcher need operational trust, signed review and native admission.",
            "The pre-effects gate was exercised in Node and requires verification in the admitted PJSR runtime.",
        ],
        "productionObservation": observation,
    }
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V341", baseVersion=340,
                     parentSha256=digest(raw_sources["knowledge"]), scientificClosures=0,
                     finalKnowledgeAccepted=False, incrementV341=evidence,
                     sourcePinsV341=pins, observationSha256V341=digest(observation_raw))
    knowledge_raw = encode(knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V341", knowledgeSha256=digest(knowledge_raw),
                  previousLedgerSha256=digest(raw_sources["ledger"]),
                  reconciliationV341=dict(allScientificAxesPreserved=True, allOwnerCriteriaPreserved=True,
                                          evidence=evidence, sourcePins=pins))
    previous = json.loads(raw_sources["ledger"])
    for key in ("axes", "ownerCriteria", "coverage", "executionMatrixSha256",
                "completeGithubTransferVerified", "finalKnowledgeAccepted", "scientificClosuresAdded"):
        require(ledger[key] == previous[key], key)
    dest.mkdir()
    with (dest / "conoscenza-v341.json").open("xb") as file:
        file.write(knowledge_raw)
    with (dest / "rendiconto-v341.json").open("xb") as file:
        file.write(encode(ledger))


if __name__ == "__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
