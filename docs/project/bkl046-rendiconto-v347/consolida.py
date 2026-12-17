"""Preserve the complete BKL-046 ledger and reconcile the technical CPU and expiry evidence."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def main(root, output):
    pins = json.loads((root / "fonti.json").read_bytes())
    raw = {}
    for pin in pins:
        name = pin["name"]
        assert name not in raw and pin["file"] in {name + ".json", name + ".md"}
        blob = (root / "fonti" / pin["file"]).read_bytes()
        assert (len(blob), digest(blob), sha1(f"blob {len(blob)}\0".encode() + blob).hexdigest()) == (
            pin["bytes"], pin["sha256"], pin["gitBlob"]), name
        raw[name] = blob
    assert raw.keys() == {"knowledge", "ledger", "expiryFirst", "expirySecond",
                          "reviewFirst", "reviewSecond", "load", "reviewLoad"}
    knowledge, prior, first, second, load = (json.loads(raw[name]) for name in
        ("knowledge", "ledger", "expiryFirst", "expirySecond", "load"))
    assert knowledge["schema"] == "BKL046_KNOWLEDGE_INCREMENT_V346"
    assert prior["schema"] == "BKL046_RESIDUAL_LEDGER_V346" and prior["knowledgeSha256"] == digest(raw["knowledge"])
    assert prior["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                                     scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    assert len(prior["axes"]) == 25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"]) == 19 and not prior["finalKnowledgeAccepted"]
    assert not knowledge["finalKnowledgeAccepted"] and not prior["completeGithubTransferVerified"]
    for result, check in zip((first, second), (1, 2)):
        assert result["negativeResult"] == "PASSED_EXPECTED_REFUSAL" and result["refusalCheck"] == check
        assert result["startedPhaseAccepted"] and not result["releasePhaseReached"]
        assert result["productionServicesUnchanged"] and not (result["requestedNativeAdmission"] or result["pixInsightStarted"])
        evidence = result["evidence"]
        assert (evidence["outcome"], evidence["reason"]) == ("REFUSED", "ZTF_PROBE_OBSERVER_TIME")
        assert evidence["activePresent"] and not (evidence["exitProofPresent"] or evidence["releaseReceiptPresent"])
        assert evidence["servicesRemaining"] == evidence["pixInsightRunning"] == 0
        assert evidence["elapsed"][-1][:3] == [1, check, "node_time_refused"]
    assert second["closeFirstCheckAccepted"] and not second["closePermitEmitted"]
    assert load["replicaPassed"] and load["exposuresVerified"] and not load["scientificAdmission"]
    run = load["run"]
    assert run["host"] == "DSG-SHARED" and run["status"] == "PASSED" and run["logicalProcessors"] == 4
    assert run["daclProtectedVerified"] and not (run["forcedStops"] or run["cleanupErrors"])
    assert run["servicesRemaining"] == run["pixInsightRunning"] == 0
    assert len(load["workerExposure"]) == 2 and all(row["cpuShare"] >= .65 and
            max(row["startSlackMs"], row["endSlackMs"]) <= 500 for row in load["workerExposure"])
    assert len({first["evidence"]["nonce"], second["evidence"]["nonce"], run["replicaNonce"]}) == 3
    for name in ("reviewFirst", "reviewSecond", "reviewLoad"):
        assert "ARB e RQ hanno approvato" in raw[name].decode("utf-8-sig")
    evidence = dict(
        replicaCloseExpiry=dict(cases=2, independentlyReviewed=True,
            refusedAt=[first["refusalCheck"],second["refusalCheck"]], permitNotDeliveredSecondCheck=True,
            reservationsRetained=True, releaseReceiptsIssued=0, verifiedExits=0),
        replicaCpuLoad=dict(passed=True, independentlyReviewed=True, executions=1, logicalProcessors=4,
            measuredWorkerExposure=load["workerExposure"], coreShareTotal=sum(
                row["cpuShare"] for row in load["workerExposure"]),
            readyThroughTerminalMs=run["terminalMs"]-run["readyMs"],
            coversProductionLoad=False, coversIoOrRamPressure=False),
        outstanding=["Owner attestation of the exact R3 subject and trust on PR 659",
                     "Canonical signed trust chain and launcher permission for R4",
                     "Representative temporal robustness for production execution",
                     "Native Orion/M20 orientation, seven scientific families, final knowledge and full GitHub transfer"])
    next_knowledge = dict(knowledge, schema="BKL046_KNOWLEDGE_INCREMENT_V347", baseVersion=346,
                          parentSha256=digest(raw["knowledge"]), incrementV347=evidence, sourcePinsV347=pins)
    data = encode(next_knowledge)
    ledger = dict(prior, schema="BKL046_RESIDUAL_LEDGER_V347", knowledgeSha256=digest(data),
                  previousLedgerSha256=digest(raw["ledger"]), reconciliationV347=dict(
                      allScientificAxesPreserved=True, allOwnerCriteriaPreserved=True, evidence=evidence, sourcePins=pins))
    for key in prior.keys() - {"schema", "knowledgeSha256", "previousLedgerSha256"}:
        assert prior[key] == ledger[key], key
    output.mkdir()
    (output / "conoscenza-v347.json").write_bytes(data)
    (output / "rendiconto-v347.json").write_bytes(encode(ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))