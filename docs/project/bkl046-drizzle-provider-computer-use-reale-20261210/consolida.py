"""Reconcile the live Computer Use witness for Drizzle in v504 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "2b6f98efd47f2883e775f0cc3527aee7d886f5b5"
ARCHIVE = ("BKL046-N11B-Drizzle-Peso-Relativo-20261210.zip",
           "498b1fb09620776a28009acd5c35f6ef952cb3b48d58d81101f6732a5cd3cc57")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-n11b-drizzle-peso-relativo-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v503.json")
    knowledge, knowledge_pin = previous("conoscenza-v503.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    reports = []
    for leaf in ("riscontro.json", "replica.json"):
        raw = (ROOT / leaf).read_bytes()
        report = json.loads(raw)
        if (report["schema"] != "BKL046_DRIZZLE_REAL_COMPUTER_USE_WITNESS_V1" or
                report["candidateSha256"] != "204065407e021ab5ae3a302df9a5e0157a8db6fb35227fa0ebcdf8d9ea63a6b2" or
                report["session"] != 2 or not report["initialBinding"]["normalExit"] or
                report["initialBinding"]["captures"] != 1 or
                not all(report["initialBinding"][key] for key in ("sameWindow", "sameTitle",
                        "hasAccessibility", "appIdStable")) or len(report["results"]) != 2 or
                not all(row["observed"] and row["error"] is None and 0 <= row["elapsedMs"] <= 3000
                        for row in report["results"]) or report["productionProviderEnrolled"] or
                report["admissionRequested"] or report["pixInsightStarted"]):
            raise ValueError("Unexpected Computer Use witness state")
        reports.append({"reportSha256": sha256(raw).hexdigest(),
                        "verifiedObservationMs": [row["elapsedMs"] for row in report["results"]]})
    evidence = {"reconcilesWithoutClosing": "CFA_DITHER_DRIZZLE/3",
                "candidateSha256": report["candidateSha256"], "session": 2,
                "liveComputerUseWitnessObservations": reports,
                "operationalEnrollmentVerified": False, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "CFA_DITHER_DRIZZLE/3"]
    axis["additionalEvidenceV504"] = evidence
    backend, = [item for item in ledger["axes"] if item["id"] == "VERSION_BACKEND/2"]
    for row in (axis, backend):
        row["nextScientificStepV504"] = (
            "The pinned Drizzle v5 Computer Use witness works in session 2. Obtain exact ARB/RQ, "
            "bind the observed provider to the signed deployment and enrollment, then ask R4 for native admission."
        )
    backend["additionalEvidenceV504"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V504", baseVersion=503,
                     parentSha256=knowledge_pin, incrementV504=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V504", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV504=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v504.json", data), ("rendiconto-v504.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
