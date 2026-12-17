"""Reconcile the DECam ramp transfer between nights with BKL-046's frozen ledger."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "3fcb9e6a8a1ef85411d0ef2ce00db058bb9335a8"
ARCHIVE = ("BKL046-DECam-S12-Ricerca-Livelli-20261210.zip",
           "367867d0af27837b14834274bf782407ed4ade79810df36acab65c7f3338826a")
PROTOCOL_SHA = "182b7bbede5e5f98a00c418759d5f92eb03222cfa214b1ebeac2ce1cde841318"

EVIDENCE_SHA = "8410243643e251e9556068dec1b27c6bf8214a0d6c736f38322a4d4db9f1e215"


def main():
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))

    def parent(name):
        path = f"docs/project/bkl046-decam-s12-ricerca-livelli-20261210/finali/{name}"
        return tools["fetch"]((PARENT, path, ARCHIVE, name))

    _, knowledge_raw, knowledge_provenance = parent("conoscenza-v452.json")
    _, ledger_raw, ledger_provenance = parent("rendiconto-v452.json")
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
    if (report["schema"] != "BKL046_S12_RAMP_CROSS_NIGHT_TRANSFER_V1"
            or report["scientificClosure"] or report["nativeExecutions"] != 0
            or report["frames"] != 16 or len(report["spanSeconds"]) != 2):
        raise ValueError("Diagnostic scope differs")
    evidence = {"reportSha256": sha256(measured).hexdigest(), "protocolSha256": PROTOCOL_SHA,
                "replayFromPhysicalKIdentical": True, "reconcilesWithoutClosing": "DIFFUSE_BACKGROUND/2",
                "diagnostic": report}
    matching = [row for row in ledger["axes"] if row["id"] == "DIFFUSE_BACKGROUND/2"]
    if len(matching) != 1:
        raise ValueError("Coverage axis missing")
    matching[0]["additionalEvidenceV453"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V453", baseVersion=452,
                     parentSha256=knowledge_provenance["sha256"], incrementV453=evidence)
    encoded = tools["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V453", previousLedgerSha256=ledger_provenance["sha256"],
                  knowledgeSha256=tools["sha"](encoded), reconciliationV453=evidence)
    output = ROOT / "finali"
    output.mkdir()
    (output / "conoscenza-v453.json").write_bytes(encoded)
    (output / "rendiconto-v453.json").write_bytes(tools["encode"](ledger))


if __name__ == "__main__":
    main()
