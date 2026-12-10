"""Reconcile the DECam transfer between the two ramps during one night with BKL-046's frozen ledger."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "5c2dd394ad7b8bf735f284d635c47af41f583334"
ARCHIVE = ("BKL046-DECam-S12-Rampa-Inversa-20261210.zip",
           "97a3a1ef3351e7064cb368dec8a09fb77131fe0b240bfdec580eee0c967973e0")
PROTOCOL_SHA = "cc3cd303f9d9437cbeb5348f361dc0c077e9950559f9f52cac2318e3c48235ab"

EVIDENCE_SHA = "47f6f4c2d2025ad460e821f74aad7bfccb76f2ff0944b8a701ec18914aae03fb"


def main():
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))

    def parent(name):
        path = f"docs/project/bkl046-decam-s12-rampa-inversa-20261210/finali/{name}"
        return tools["fetch"]((PARENT, path, ARCHIVE, name))

    _, knowledge_raw, knowledge_provenance = parent("conoscenza-v454.json")
    _, ledger_raw, ledger_provenance = parent("rendiconto-v454.json")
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
    if (report["schema"] != "BKL046_S12_SAME_NIGHT_ORDER_TRANSFER_V1"
            or report["scientificClosure"] or report["nativeExecutions"] != 0
            or report["frames"] != 8 or not report["comparisonConditions"]["azimuthWithin0p1Degrees"]):
        raise ValueError("Diagnostic scope differs")
    evidence = {"reportSha256": sha256(measured).hexdigest(), "protocolSha256": PROTOCOL_SHA,
                "replayFromPhysicalKIdentical": True, "reconcilesWithoutClosing": "DIFFUSE_BACKGROUND/2",
                "diagnostic": report}
    matching = [row for row in ledger["axes"] if row["id"] == "DIFFUSE_BACKGROUND/2"]
    if len(matching) != 1:
        raise ValueError("Coverage axis missing")
    matching[0]["additionalEvidenceV455"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V455", baseVersion=454,
                     parentSha256=knowledge_provenance["sha256"], incrementV455=evidence)
    encoded = tools["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V455", previousLedgerSha256=ledger_provenance["sha256"],
                  knowledgeSha256=tools["sha"](encoded), reconciliationV455=evidence)
    output = ROOT / "finali"
    output.mkdir()
    (output / "conoscenza-v455.json").write_bytes(encoded)
    (output / "rendiconto-v455.json").write_bytes(tools["encode"](ledger))


if __name__ == "__main__":
    main()
