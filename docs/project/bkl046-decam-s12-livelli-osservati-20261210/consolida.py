"""Reconcile the observed DECam illumination experiment with BKL-046's frozen ledger."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "53ed13031b9fbbe72b2ca812103b3ffccc1d6c64"
ARCHIVE = ("BKL046-N11B-Drizzle-Apertura-Comune-20261210.zip",
           "d43414f60eac41b4f81bcec3f1182a51f3e999ea455a689ab90cd8a77eb286d0")
PROTOCOL_SHA = "bba0ab94b8c22aa165fc813a033e293d44ca43de09b6c732253390af0805de50"

EVIDENCE_SHA = "57cc441b0c08f5ede7c86324e345423d6da1aa30e29262c4d6e4106ca5cb23d4"


def main():
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))

    def parent(name):
        path = f"docs/project/bkl046-n11b-drizzle-apertura-comune-20261210/finali/{name}"
        return tools["fetch"]((PARENT, path, ARCHIVE, name))

    _, knowledge_raw, knowledge_provenance = parent("conoscenza-v450.json")
    _, ledger_raw, ledger_provenance = parent("rendiconto-v450.json")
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
    if (report["schema"] != "BKL046_DECAM_S12_REAL_ILLUMINATION_TRANSFER_V1"
            or report["scientificClosure"] or report["nativeExecutions"] != 0
            or report["observedFrames"] != 6 or report["observedNights"] != 3):
        raise ValueError("Diagnostic scope differs")
    evidence = {"reportSha256": sha256(measured).hexdigest(), "protocolSha256": PROTOCOL_SHA,
                "replayFromPhysicalKIdentical": True, "reconcilesWithoutClosing": "DIFFUSE_BACKGROUND/2",
                "diagnostic": report}
    matching = [row for row in ledger["axes"] if row["id"] == "DIFFUSE_BACKGROUND/2"]
    if len(matching) != 1:
        raise ValueError("Coverage axis missing")
    matching[0]["additionalEvidenceV451"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V451", baseVersion=450,
                     parentSha256=knowledge_provenance["sha256"], incrementV451=evidence)
    encoded = tools["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V451", previousLedgerSha256=ledger_provenance["sha256"],
                  knowledgeSha256=tools["sha"](encoded), reconciliationV451=evidence)
    output = ROOT / "finali"
    output.mkdir()
    (output / "conoscenza-v451.json").write_bytes(encoded)
    (output / "rendiconto-v451.json").write_bytes(tools["encode"](ledger))


if __name__ == "__main__":
    main()
