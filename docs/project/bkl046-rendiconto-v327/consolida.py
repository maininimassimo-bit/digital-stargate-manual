"""Append API probe qualification evidence without altering scientific status."""

from hashlib import sha256
import json
from pathlib import Path
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def main(root, destination):
    pins = json.loads((root / "fonti.json").read_bytes())
    inputs = {}
    for key, pin in pins.items():
        raw = (root / "fonti" / f"{key}.json").read_bytes()
        require(sha256(raw).hexdigest() == pin["sha256"], f"Different input: {key}")
        inputs[key] = json.loads(raw)

    knowledge, ledger, custody, release, replay, manifest = (
        inputs[key] for key in ("knowledge", "ledger", "custody", "release", "replay", "replayManifest")
    )
    require(knowledge["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V326"
            and ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V326"
            and ledger["knowledgeSha256"] == pins["knowledge"]["sha256"], "Unexpected parent")
    require(ledger["coverage"] == dict(criteria=14521, requirements=4920,
            ownerCriteriaOpen=19, scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
            and not ledger["completeGithubTransferVerified"]
            and not ledger["finalKnowledgeAccepted"], "Unexpected coverage or delivery status")
    require(custody["finding"] == "ARB-APIOP-R4-001" and custody["actualNodeChildren"]
            and custody["coordinatorStateSimulated"] and custody["identityCreationTimeFixture"]
            and len(custody["cases"]) == 9 and custody["descriptorsVerified"] == 2, "Custody evidence")
    require(release["baselineReproduced"] and release["baselineCaseCount"] == len(custody["cases"]),
            "Custody baseline was not reproduced")
    expected = {
        "terminalRejected": (1, 0, 0, False),
        "activeChanged": (2, 0, 0, False),
        "negativeReleaseAck": (2, 1, 0, False),
        "guardExitAfterAck": (2, 1, 0, False),
        "receiptMismatch": (2, 1, 1, False),
        "releaseReplay": (2, 1, 1, True),
    }
    observed = {
        row["kind"]: (row["memoryActiveReads"], row["releaseCommandsObserved"],
                      row["memoryReceiptReads"], row["firstReleaseVerified"])
        for row in release["releaseCases"]
    }
    require(len(release["releaseCases"]) == len(expected) and observed == expected
            and all(row["firstErrorPreserved"] and row["repeatOrFailureRejected"]
                    for row in release["releaseCases"]), "Different release evidence")
    require(len(manifest) == len({row["path"] for row in manifest}) == 15
            and sum(row["origin"] == "github" for row in manifest) == replay["githubInputs"] == 4
            and sum(row["origin"] == "pinned-vm-input" for row in manifest) == replay["vmInputsInVerifiedBundle"] == 11
            and replay["runs"] == [pins["release"]["sha256"]] * 2
            and replay["baselineCases"] == 9 and replay["releaseCases"] == 6
            and replay["physicalCopiesVerified"] == ["H", "K"], "Different archive replay evidence")
    require(custody["authoritativeRegistryAccesses"] == release["authoritativeRegistryAccesses"]
            == replay["authoritativeRegistryAccessesDuringReplay"] == 0
            and all(not row["admissionRequested"] and not row["pixInsightStarted"]
                    for row in (custody, release, replay)), "Evidence is outside fixture scope")

    evidence = dict(
        finding=custody["finding"], references=["custody", "release", "replay", "replayManifest"],
        state="OFFLINE_FIXTURE_QUALIFIED_CANONICAL_ADMISSION_PENDING",
        originalParentCases=9, releaseCases=release["releaseCases"], replay=replay,
        remainingChecks=["exact launcher and descriptors on DSG-Shared", "elevated SCM witness receipt",
                         "applicable independent ARB and RQ reviews", "canonical R4 admission",
                         "reproducible native scientific evidence"],
    )
    knowledge_bytes = encode(dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V327", baseVersion=knowledge["baseVersion"],
        parentSha256=pins["knowledge"]["sha256"], delivery=knowledge["delivery"],
        dependencies=knowledge["dependencies"], scientificClosures=0, finalKnowledgeAccepted=False,
        additions=dict(apiProbeR4=evidence),
    ))
    metadata = dict(schema="BKL046_RESIDUAL_LEDGER_V327", previousLedgerSha256=pins["ledger"]["sha256"],
                    knowledgeSha256=sha256(knowledge_bytes).hexdigest(), scientificClosuresAdded=0)
    require("reconciliationV327" not in ledger, "Ledger is already reconciled")
    result = dict(ledger, **metadata, reconciliationV327=dict(
        sources=pins, operationalEvidence=evidence["state"], criteriaSupplemented=[],
    ))
    require({key: value for key, value in result.items() if key not in metadata and key != "reconciliationV327"}
            == {key: value for key, value in ledger.items() if key not in metadata}, "Unrelated ledger changes")
    destination.mkdir()
    for name, raw in (("conoscenza-v327.json", knowledge_bytes), ("rendiconto-v327.json", encode(result))):
        with (destination / name).open("xb") as stream:
            stream.write(raw)
        print(name, sha256(raw).hexdigest())


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))