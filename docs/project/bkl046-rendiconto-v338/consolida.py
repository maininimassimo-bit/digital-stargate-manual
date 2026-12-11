import copy
import hashlib
import json
from pathlib import Path
import sys


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(record):
    return (json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def main(root, output):
    pins = json.loads((root / "fonti.json").read_bytes())
    raw_sources = {}
    for pin in pins:
        raw = (root / "fonti" / pin["file"]).read_bytes()
        git_header = f"blob {len(raw)}\0".encode()
        need(len(raw) == pin["bytes"] and digest(raw) == pin["sha256"]
             and hashlib.sha1(git_header + raw).hexdigest() == pin["gitBlob"], pin["name"])
        raw_sources[pin["name"]] = raw
    need(len(raw_sources) == len(pins) == 9, "source count")

    ledger = json.loads(raw_sources["ledger"])
    old_knowledge = json.loads(raw_sources["knowledge"])
    need(ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V337", "parent ledger")
    need(ledger["knowledgeSha256"] == digest(raw_sources["knowledge"]), "parent knowledge")
    need(ledger["coverage"] == {
        "criteria": 14521, "ownerCriteriaOpen": 19, "requirements": 4920,
        "scientificAxesOpen": 25, "scientificClosures": 0, "scientificFamiliesOpen": 7,
    }, "coverage")
    need(len(ledger["axes"]) == 25 and len(ledger["ownerCriteria"]) == 19, "scope")

    cov, noise, candidate, rebind, roles = (
        json.loads(raw_sources[k]) for k in ("covariance", "noise", "candidate", "rebind", "roles")
    )
    need(cov["nativeExecutions"] == noise["nativeExecutions"] == 0, "scientific scope")
    need(cov["scientificClosures"] == noise["scientificClosures"] == 0, "closure scope")
    need(cov["previousMeasurementReplayedExactly"], "covariance replay")
    need(len(cov["pairs"]) == len(noise["pairs"]) == 19, "cohort")
    need(rebind["unsignedProductionRejected"] and rebind["sameInputsByteIdentical"]
         and rebind["probePins"] == 57 and rebind["files"] == 165, "rebind")
    need(roles["exactRecoveredReceiptsVerifiedByCommon"]
         and not roles["realVaultUsed"] and not roles["productionReceiptsIssued"], "receipt custody")
    need(not candidate["nativeAdmission"] and not candidate["productionSigned"], "candidate")

    observation_raw = (root / "osservazione.json").read_bytes()
    observation = json.loads(observation_raw)
    need(observation["host"].upper() == "DSG-SHARED", "host")
    lunar = cov["summaries"]["lunar"]["formats"]["primary"]
    control = cov["summaries"]["control"]["formats"]["primary"]
    additions = {
        "ztfM20": {
            "robustNoise": noise["summary"],
            "crossVisitCovariance": {
                "lunarPairs": 14, "darkPairs": 5,
                "lunarNominal": lunar["0"], "controlNominal": control["0"],
                "lunarSensitivityMedianDn2": sorted(v["residualMedianDn2"] for v in lunar.values()),
                "scientificScope": "Diagnostic on common support. PSF and subpixel differences remain.",
            },
        },
        "marsR18R2": {
            "orientationReplicaSource": next(p for p in pins if p["name"] == "orientation"),
            "candidateCases": candidate["cases"],
            "rebindReplica": rebind,
            "receiptCustodyReplica": roles,
            "liveObservation": observation,
            "remaining": [
                "Qualify SCM witness with elevated token in DSG-Shared.",
                "Verify authenticated Owner attestation for the common R18 R2 policy.",
                "Qualify real service token, ACL, vault and attestation reader.",
                "Verify signed production receipts, rebind exact inputs and review launcher.",
                "Use R4 admission for native MARS orientation and an independently reviewed scientific plan.",
            ],
        },
    }
    knowledge = copy.deepcopy(old_knowledge)
    knowledge.update({
        "schema": "BKL046_KNOWLEDGE_INCREMENT_V338", "baseVersion": 337,
        "parentSha256": digest(raw_sources["knowledge"]), "scientificClosures": 0,
        "finalKnowledgeAccepted": False, "incrementV338": additions,
        "sourcePinsV338": pins, "observationSha256V338": digest(observation_raw),
    })
    knowledge_raw = encode(knowledge)
    updated = copy.deepcopy(ledger)
    updated.update({
        "schema": "BKL046_RESIDUAL_LEDGER_V338",
        "knowledgeSha256": digest(knowledge_raw),
        "previousLedgerSha256": digest(raw_sources["ledger"]),
        "reconciliationV338": {
            "allScientificAxesPreserved": True, "allOwnerCriteriaPreserved": True,
            "evidence": additions, "sourcePins": pins, "observationSha256": digest(observation_raw),
        },
    })
    for key in ("axes", "ownerCriteria", "coverage", "executionMatrixSha256",
                "completeGithubTransferVerified", "finalKnowledgeAccepted", "scientificClosuresAdded"):
        need(updated[key] == ledger[key], key)
    output.mkdir()
    with (output / "conoscenza-v338.json").open("xb") as file:
        file.write(knowledge_raw)
    with (output / "rendiconto-v338.json").open("xb") as file:
        file.write(encode(updated))


if __name__ == "__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))