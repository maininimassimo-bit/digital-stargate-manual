"""Reconcile the signed live Drizzle readiness exchange in v505 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "60e005126fc752cc8ac0679aecf6281572e2f171"
ARCHIVE = ("BKL046-Drizzle-Provider-Computer-Use-Reale-20261210.zip",
           "1119c954f8d2fd1e09b3afdc81a94a498e13ad33d7225a520fbdaf0f36044b26")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-drizzle-provider-computer-use-reale-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v504.json")
    knowledge, knowledge_pin = previous("conoscenza-v504.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    reports = []
    for leaf in ("riscontro.json", "replica.json"):
        raw = (ROOT / leaf).read_bytes()
        report = json.loads(raw)
        positive = report["positive"]
        negative = report["negative"]
        if (report["schema"] != "BKL046_DRIZZLE_SIGNED_LIVE_PROVIDER_FIXTURE_V1" or
                report["candidateSha256"] != "204065407e021ab5ae3a302df9a5e0157a8db6fb35227fa0ebcdf8d9ea63a6b2" or
                report["session"] != 2 or not report["ephemeralKeys"] or
                not all(positive[key] for key in ("signedReadinessAccepted", "witnessExitedNormally",
                                                 "replayRejected", "distinctOwnerProcess")) or
                not 0 < positive["exchangeMs"] < 5000 or
                negative != {"case": "wrong-signed-session", "providerRejected": True,
                             "ownerRejected": True, "falseReadiness": False} or
                report["productionProviderEnrolled"] or report["admissionRequested"] or
                report["pixInsightStarted"] or report["scientificClosures"]):
            raise ValueError("Unexpected signed provider fixture")
        reports.append({"reportSha256": sha256(raw).hexdigest(),
                        "verifiedSignedExchangeMs": positive["exchangeMs"]})
    evidence = {"reconcilesWithoutClosing": "CFA_DITHER_DRIZZLE/3",
                "candidateSha256": report["candidateSha256"], "session": 2,
                "liveComputerUseSignedReadinessFixtures": reports,
                "wrongSignedSessionRejected": True, "requestReplayRejected": True,
                "operationalEnrollmentVerified": False, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "CFA_DITHER_DRIZZLE/3"]
    axis["additionalEvidenceV505"] = evidence
    backend, = [item for item in ledger["axes"] if item["id"] == "VERSION_BACKEND/2"]
    for row in (axis, backend):
        row["nextScientificStepV505"] = (
            "The exact Drizzle v5 signed readiness exchange works with the real Computer Use witness "
            "in session 2 and ephemeral fixture keys. Obtain exact ARB/RQ and authenticated deployment "
            "with the production provider enrollment, then ask R4 for native admission."
        )
    backend["additionalEvidenceV505"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V505", baseVersion=504,
                     parentSha256=knowledge_pin, incrementV505=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V505", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV505=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v505.json", data), ("rendiconto-v505.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
