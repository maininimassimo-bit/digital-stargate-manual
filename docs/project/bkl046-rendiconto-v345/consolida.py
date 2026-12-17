"""Preserve the full BKL-046 ledger and add the latest independently anchored evidence."""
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
    for source in pins:
        name = source["name"]
        assert name not in raw and source["file"] == name + ".json"
        data = (root / "fonti" / source["file"]).read_bytes()
        header = f"blob {len(data)}\0".encode()
        assert (len(data), digest(data), sha1(header + data).hexdigest()) == (
            source["bytes"], source["sha256"], source["gitBlob"]), name
        raw[name] = data
    rows = {name: json.loads(data) for name, data in raw.items()}
    assert set(rows) == {"knowledge", "ledger", "science", "nominal", "interrupts", "trust", "acl", "scmV5"}
    prior = rows["ledger"]
    assert rows["knowledge"]["schema"] == "BKL046_KNOWLEDGE_INCREMENT_V344"
    assert prior["schema"] == "BKL046_RESIDUAL_LEDGER_V344" and prior["knowledgeSha256"] == digest(raw["knowledge"])
    assert prior["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                                     scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    assert len(prior["axes"]) == 25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"]) == 19 and not prior["finalKnowledgeAccepted"]
    nominal, interrupts, acl, science, trust, latest = (rows[name] for name in
        ("nominal", "interrupts", "acl", "science", "trust", "scmV5"))
    assert nominal["status"] == "PASSED" and nominal["productionServicesUnchanged"]
    assert len(nominal["phases"]) == 8 and nominal["cleanupVerified"]
    verification = nominal["authorityReadback"]
    assert all(verification[name] for name in ("bridgeVerified", "crossRoleRefused", "alteredGrantRefused"))
    assert verification["stateCalls"] == 0 and not nominal["admissionRequested"] and not nominal["pixInsightStarted"]
    assert interrupts["status"] == "INCOMPLETE" and len(interrupts["checks"]) == 1
    assert len(acl["checks"]) == 8 and not acl["scmChanged"]
    scenarios = science["scenarios"]
    assert len(scenarios) == 37 and science["matchedRepeatMeasurements"] == 142
    assert science["catalogMeasurements"] == 287 and not science["nativeExecutions"] and not science["scientificClosures"]
    assert all(result["catalogMedianGain"] > 0 for scenario in scenarios for result in scenario["result"])
    assert not trust["matches"] and trust["checkedComments"] == 2
    assert latest["status"] in ("PASSED", "INCOMPLETE")
    checkpoints = [row["checkpoint"] for row in latest["checks"]]
    assert checkpoints == ["RegisterBeforeRecord", "SignImageBeforeRecord", "StartBeforeReturn"][:len(checkpoints)]
    assert all(row["serviceStartsDuringRecovery"] == 0 and row["replicaPreserved"] for row in latest["checks"])
    if latest["status"] == "PASSED":
        assert len(checkpoints) == 3 and latest["checks"][-1]["nativeStart"] == 0
    evidence = dict(
        marsZtfSigningReplica=dict(session0RestrictedRoles=4, nominalPhasesV4=8,
            verifiedByProbeAuthority=True, crossedRoleAndAlteredGrantRejected=True,
            candidateV5AclChecks=8, campaignV5Status=latest["status"], verifiedRecoveryCheckpoints=checkpoints,
            r4Admission=False, pixInsightStarted=False, productionSignatures=False,
            authenticOwnerAttestationObserved=False, attestationObservationUtc=trust["observedAtUtc"]),
        scienceM20=dict(sourcePairs=29, catalogMeasurements=287, matchedRepeatMeasurements=142,
            sensitivityScenarios=37, catalogGainPositiveInAllScenarios=True,
            repeatabilityDependsOnVisitBlock=True, scientificClosures=0, nativeExecutions=0),
        outstanding=["Authentic R3 attestation and canonical signed trust chain",
                     "Combined Session 0 issuer and R3 graphical witness",
                     "R4 admission and native orientation observations for Orion and M20",
                     "Scientific completion of all seven families, final knowledge and full GitHub transfer"])
    knowledge = dict(rows["knowledge"], schema="BKL046_KNOWLEDGE_INCREMENT_V345", baseVersion=344,
                     parentSha256=digest(raw["knowledge"]), scientificClosures=0, finalKnowledgeAccepted=False,
                     incrementV345=evidence, sourcePinsV345=pins)
    data = encode(knowledge)
    ledger = dict(prior, schema="BKL046_RESIDUAL_LEDGER_V345", knowledgeSha256=digest(data),
                  previousLedgerSha256=digest(raw["ledger"]), reconciliationV345=dict(
                      allScientificAxesPreserved=True, allOwnerCriteriaPreserved=True, evidence=evidence, sourcePins=pins))
    for key in prior.keys() - {"schema", "knowledgeSha256", "previousLedgerSha256"}:
        assert prior[key] == ledger[key], key
    output.mkdir()
    (output / "conoscenza-v345.json").write_bytes(data)
    (output / "rendiconto-v345.json").write_bytes(encode(ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
