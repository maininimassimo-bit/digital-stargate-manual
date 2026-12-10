"""Reconcile the DECam transfer experiment with an ascending ramp with BKL-046's frozen ledger."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "fe9c10b56aa90e50bb16e776a53d51b7ca0fd977"
ARCHIVE = ("BKL046-DECam-S12-Rampa-Trasferimento-20261210.zip",
           "765afb7f5d26b91764ed2f36517621cf241b76c943694ed56e0f98b1f893f84a")
PROTOCOL_SHA = "cfae277cc71b8adf162654464f8bba7744564fb6fab954e30683e4669fbbee82"

EVIDENCE_SHA = "7e910407dc89779d41aac262b27652d9f98688ac7da9432176847fae853050ec"


def main():
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))

    def parent(name):
        path = f"docs/project/bkl046-decam-s12-rampa-trasferimento-20261210/finali/{name}"
        return tools["fetch"]((PARENT, path, ARCHIVE, name))

    _, knowledge_raw, knowledge_provenance = parent("conoscenza-v453.json")
    _, ledger_raw, ledger_provenance = parent("rendiconto-v453.json")
    knowledge, ledger = json.loads(knowledge_raw), json.loads(ledger_raw)
    if (ledger["knowledgeSha256"] != knowledge_provenance["sha256"]
            or knowledge["scientificClosures"] != 0 or ledger["scientificClosuresAdded"] != 0
            or knowledge["finalKnowledgeAccepted"] or ledger["completeGithubTransferVerified"]
            or len(ledger["axes"]) != 25 or not all(row["open"] for row in ledger["axes"])):
        raise ValueError("Unexpected parent completion state")

    measured = (ROOT / "riscontro.json").read_bytes()
    if sha256(measured).hexdigest() != EVIDENCE_SHA or measured != (ROOT / "replica.json").read_bytes():
        raise ValueError("Replay differs")
    if sha256((ROOT / "PROTOCOLLO.md").read_bytes()).hexdigest() != PROTOCOL_SHA:
        raise ValueError("Protocol differs")
    report = json.loads(measured)
    if (report["schema"] != "BKL046_S12_INVERSE_ORDER_TRANSFER_V1"
            or report["scientificClosure"] or report["nativeExecutions"] != 0
            or report["frames"] != 18 or len(report["spanSeconds"]) != 3):
        raise ValueError("Diagnostic scope differs")
    evidence = {"reportSha256": sha256(measured).hexdigest(), "protocolSha256": PROTOCOL_SHA,
                "replayFromPhysicalKIdentical": True, "reconcilesWithoutClosing": "DIFFUSE_BACKGROUND/2",
                "diagnostic": report}
    matching = [row for row in ledger["axes"] if row["id"] == "DIFFUSE_BACKGROUND/2"]
    if len(matching) != 1:
        raise ValueError("Coverage axis missing")
    matching[0]["additionalEvidenceV454"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V454", baseVersion=453,
                     parentSha256=knowledge_provenance["sha256"], incrementV454=evidence)
    encoded = tools["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V454", previousLedgerSha256=ledger_provenance["sha256"],
                  knowledgeSha256=tools["sha"](encoded), reconciliationV454=evidence)
    output = ROOT / "finali"
    output.mkdir()
    (output / "conoscenza-v454.json").write_bytes(encoded)
    (output / "rendiconto-v454.json").write_bytes(tools["encode"](ledger))


if __name__ == "__main__":
    main()
