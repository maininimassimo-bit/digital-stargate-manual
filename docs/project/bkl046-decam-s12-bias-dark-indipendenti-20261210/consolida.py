"""Reconcile the DECam dark control into the published BKL-046 ledger."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "48d5713f9ba9694bc50b095b351baf263e6e7e72"
ARCHIVE = ("BKL046-DECam-S12-Bias-Stessa-Notte-20261210.zip",
           "85123558e837f09cc1f23886702498e4d287a02e5cf1f33b3cf171cb4c94974f")
REPORT_SHA = "a1cadd11b0cfb3b024d5da3bd47d745a8984f0a5a2edaaf756c172ce79a53990"


def main():
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))

    def parent(name):
        path = f"docs/project/bkl046-decam-s12-bias-stessa-notte-20261210/finali/{name}"
        return tools["fetch"]((PARENT, path, ARCHIVE, name))

    _, knowledge_raw, knowledge_provenance = parent("conoscenza-v456.json")
    _, ledger_raw, ledger_provenance = parent("rendiconto-v456.json")
    knowledge, ledger = json.loads(knowledge_raw), json.loads(ledger_raw)
    if (ledger["knowledgeSha256"] != knowledge_provenance["sha256"]
            or knowledge["scientificClosures"] != 0 or ledger["scientificClosuresAdded"] != 0
            or knowledge["finalKnowledgeAccepted"] or ledger["completeGithubTransferVerified"]
            or len(ledger["axes"]) != 25 or not all(row["open"] for row in ledger["axes"])):
        raise ValueError("Unexpected parent completion state")

    raw = (ROOT / "riscontro.json").read_bytes()
    if sha256(raw).hexdigest() != REPORT_SHA or raw != (ROOT / "replica.json").read_bytes():
        raise ValueError("Independent replay differs")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_S12_DARK_BIAS_HOLDOUT_V1"
            or report["scientificClosure"] or report["nativeExecutions"]
            or report["darkFrameCount"] != 6 or report["directionsMeetingFrozenCriterion"]):
        raise ValueError("Unexpected dark control outcome")
    evidence = {"reportSha256": REPORT_SHA, "protocolSha256": report["protocolSha256"],
                "replayFromPhysicalKIdentical": True, "reconcilesWithoutClosing": "DIFFUSE_BACKGROUND/2",
                "diagnostic": report}
    matching = [row for row in ledger["axes"] if row["id"] == "DIFFUSE_BACKGROUND/2"]
    if len(matching) != 1:
        raise ValueError("Coverage axis missing")
    matching[0]["additionalEvidenceV457"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V457", baseVersion=456,
                     parentSha256=knowledge_provenance["sha256"], incrementV457=evidence)
    encoded = tools["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V457", previousLedgerSha256=ledger_provenance["sha256"],
                  knowledgeSha256=tools["sha"](encoded), reconciliationV457=evidence)
    output = ROOT / "finali"
    output.mkdir()
    (output / "conoscenza-v457.json").write_bytes(encoded)
    (output / "rendiconto-v457.json").write_bytes(tools["encode"](ledger))


if __name__ == "__main__":
    main()
