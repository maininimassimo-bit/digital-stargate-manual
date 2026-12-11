"""Reconcile the DECam transfer with an independent offset map with BKL-046's frozen ledger."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "4f002bf9e4e5119b7676ff8d1e4e187b43a133e8"
ARCHIVE = ("BKL046-DECam-S12-Inversione-Stessa-Notte-20261210.zip",
           "2bec386e885ed8a7168e39f1b76299b48ff705e60fc653093d24eb33ee456a2e")
PROTOCOL_SHA = "fa86805f5a3f05cc160332f3534a43953b29e54eadb76e57e5663169c304f5b3"

EVIDENCE_SHA = "b94744f8d06af17237e7cb44b0976013a383389e6de74ada37d8c0f2d74f2e17"


def main():
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))

    def parent(name):
        path = f"docs/project/bkl046-decam-s12-inversione-stessa-notte-20261210/finali/{name}"
        return tools["fetch"]((PARENT, path, ARCHIVE, name))

    _, knowledge_raw, knowledge_provenance = parent("conoscenza-v455.json")
    _, ledger_raw, ledger_provenance = parent("rendiconto-v455.json")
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
    if (report["schema"] != "BKL046_S12_ZERO_OFFSET_TRANSFER_V1"
            or report["scientificClosure"] or report["nativeExecutions"] != 0
            or report["flatFrames"] != 8 or report["zeroFrames"] != 8 or not report["v455Reproduced"]):
        raise ValueError("Diagnostic scope differs")
    evidence = {"reportSha256": sha256(measured).hexdigest(), "protocolSha256": PROTOCOL_SHA,
                "replayFromPhysicalKIdentical": True, "reconcilesWithoutClosing": "DIFFUSE_BACKGROUND/2",
                "diagnostic": report}
    matching = [row for row in ledger["axes"] if row["id"] == "DIFFUSE_BACKGROUND/2"]
    if len(matching) != 1:
        raise ValueError("Coverage axis missing")
    matching[0]["additionalEvidenceV456"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V456", baseVersion=455,
                     parentSha256=knowledge_provenance["sha256"], incrementV456=evidence)
    encoded = tools["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V456", previousLedgerSha256=ledger_provenance["sha256"],
                  knowledgeSha256=tools["sha"](encoded), reconciliationV456=evidence)
    output = ROOT / "finali"
    output.mkdir()
    (output / "conoscenza-v456.json").write_bytes(encoded)
    (output / "rendiconto-v456.json").write_bytes(tools["encode"](ledger))


if __name__ == "__main__":
    main()
