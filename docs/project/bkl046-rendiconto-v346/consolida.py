"""Preserve the complete BKL-046 ledger and incorporate the v7 replica evidence."""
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
    assert raw.keys() == {"knowledge", "ledger", "nominal", "reviews", "replication"}
    knowledge, prior, nominal, repetition = (json.loads(raw[name]) for name in
                                             ("knowledge", "ledger", "nominal", "replication"))
    assert knowledge["schema"] == "BKL046_KNOWLEDGE_INCREMENT_V345"
    assert prior["schema"] == "BKL046_RESIDUAL_LEDGER_V345" and prior["knowledgeSha256"] == digest(raw["knowledge"])
    assert prior["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                                     scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    assert len(prior["axes"]) == 25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"]) == 19 and not prior["finalKnowledgeAccepted"]
    assert not knowledge["finalKnowledgeAccepted"] and not prior["completeGithubTransferVerified"]
    assert "ARB e RQ hanno approvato il solo riscontro tecnico di replica" in raw["reviews"].decode("utf-8-sig")
    for result in (nominal, repetition):
        assert result["status"] == "PASSED" and result["releaseVerified"] and result["cleanupVerified"]
        assert result["productionServicesUnchanged"] and not (result["requestedNativeAdmission"] or result["pixInsightStarted"])
        assert result["serviceSession"] == 0 and result["restricted"] and result["vaultReads"] == 3
        assert len(result["scmPhases"]) == 8 and all(
            row["start"] == row["exit"] == row["serviceExit"] == 0 for row in result["scmPhases"])
        assert [row["action"] for row in result["permitTiming"]] == ["START", "CLOSE", "RELEASE"]
        assert all(row["nodeChecks"] == 2 for row in result["permitTiming"])
        records = result["disk"]
        assert records["activeAbsent"] and result["nonce"] == records["nonce"]
        assert records["testServicesRemaining"] == 0 and records["pixInsightRunning"] == 0
    assert nominal["nonce"] != repetition["nonce"]
    assert nominal["disk"]["reservation"] != repetition["disk"]["reservation"]
    evidence = dict(replica=dict(nominalPasses=2, independentlyReviewedFirstPass=True,
                                 independentSecondPassReview=False, graphicalWitness=True,
                                 restrictedSession0=True, twoVerificationRoundsPerPermit=True,
                                 releaseVerifiedAgainstDistinctReservations=True,
                                 permitTiming=[result["permitTiming"] for result in (nominal, repetition)],
                                 previousObserverTimeRefusalClosed=False, reviewScope="nominal fixture",
                                 canonicalAdmission=False, pixInsightStarted=False),
        outstanding=["Owner attestation of the exact R3 subject and trust on PR 659",
                     "Canonical signed trust chain and launcher permission for R4",
                     "Timing robustness under controlled load and expiry refusal on replica",
                     "Native Orion/M20 orientation, seven scientific families, final knowledge and full GitHub transfer"])
    next_knowledge = dict(knowledge, schema="BKL046_KNOWLEDGE_INCREMENT_V346", baseVersion=345,
                          parentSha256=digest(raw["knowledge"]), incrementV346=evidence, sourcePinsV346=pins)
    data = encode(next_knowledge)
    ledger = dict(prior, schema="BKL046_RESIDUAL_LEDGER_V346", knowledgeSha256=digest(data),
                  previousLedgerSha256=digest(raw["ledger"]), reconciliationV346=dict(
                      allScientificAxesPreserved=True, allOwnerCriteriaPreserved=True, evidence=evidence, sourcePins=pins))
    for key in prior.keys() - {"schema", "knowledgeSha256", "previousLedgerSha256"}:
        assert prior[key] == ledger[key], key
    output.mkdir()
    (output / "conoscenza-v346.json").write_bytes(data)
    (output / "rendiconto-v346.json").write_bytes(encode(ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))