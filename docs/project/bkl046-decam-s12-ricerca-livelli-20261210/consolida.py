"""Reconcile the observed DECam exposure ramp with BKL-046's frozen ledger."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "e18b044a3110feaf7474925d75beef1d4149a5da"
ARCHIVE = ("BKL046-DECam-S12-Livelli-Osservati-20261210.zip",
           "d502e9f169d408e9479739c566c37492aac8722ed29ec7bcb8efaa3561e6ce7a")
PROTOCOL_SHA = "50f35273915240129802ad4fce2aa094794474944c3bbdd44bdb59b8a7615131"

EVIDENCE_SHA = "d3aa3ba12ef1cd79210487aefe015eace97c8a45143d118835b41928ebc6ae0f"


def main():
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))

    def parent(name):
        path = f"docs/project/bkl046-decam-s12-livelli-osservati-20261210/finali/{name}"
        return tools["fetch"]((PARENT, path, ARCHIVE, name))

    _, knowledge_raw, knowledge_provenance = parent("conoscenza-v451.json")
    _, ledger_raw, ledger_provenance = parent("rendiconto-v451.json")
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
    if (report["schema"] != "BKL046_DECAM_S12_RAMP_LEVELS_V1"
            or report["scientificClosure"] or report["nativeExecutions"] != 0
            or report["observedFrames"] != 20 or len(report["nights"]) != 2):
        raise ValueError("Diagnostic scope differs")
    evidence = {"reportSha256": sha256(measured).hexdigest(), "protocolSha256": PROTOCOL_SHA,
                "replayFromPhysicalKIdentical": True, "reconcilesWithoutClosing": "DIFFUSE_BACKGROUND/2",
                "diagnostic": {key: value for key, value in report.items() if key != "readouts"}}
    matching = [row for row in ledger["axes"] if row["id"] == "DIFFUSE_BACKGROUND/2"]
    if len(matching) != 1:
        raise ValueError("Coverage axis missing")
    matching[0]["additionalEvidenceV452"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V452", baseVersion=451,
                     parentSha256=knowledge_provenance["sha256"], incrementV452=evidence)
    encoded = tools["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V452", previousLedgerSha256=ledger_provenance["sha256"],
                  knowledgeSha256=tools["sha"](encoded), reconciliationV452=evidence)
    output = ROOT / "finali"
    output.mkdir()
    (output / "conoscenza-v452.json").write_bytes(encoded)
    (output / "rendiconto-v452.json").write_bytes(tools["encode"](ledger))


if __name__ == "__main__":
    main()
