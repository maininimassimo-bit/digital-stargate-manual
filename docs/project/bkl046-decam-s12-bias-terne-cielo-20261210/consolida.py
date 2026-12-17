"""Reconcile the DECam sky photometry into the existing BKL-046 ledger."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "25c4789856969c43cbe1f57767537e0480f9ae95"
ARCHIVE = ("BKL046-DECam-S12-Bias-Fotometria-Cielo-20261210.zip",
           "6a284d327e0f7ce80f3f15e503b2af3b53b2ce01d2881d7d17323c62cda71ac6")
REPORT_SHA = "ee87916bce46d7163263f989c92470230867c4dda1ed21329dc878733cbd6023"


def main():
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))

    def parent(name):
        path = f"docs/project/bkl046-decam-s12-bias-fotometria-cielo-20261210/finali/{name}"
        return tools["fetch"]((PARENT, path, ARCHIVE, name))

    _, knowledge_raw, knowledge_provenance = parent("conoscenza-v458.json")
    _, ledger_raw, ledger_provenance = parent("rendiconto-v458.json")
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
    groups = report["results"]
    if (report["schema"] != "BKL046_DECAM_S12_BIAS_SKY_COMPLETE_TRIPLETS_V1"
            or report["scientificClosure"] or report["nativeExecutions"]
            or set(groups) != {"A-before", "A-after", "B-before", "B-after"}
            or min(row["completeTriplets"] for row in groups.values()) < 12):
        raise ValueError("Unexpected tested scope")
    evidence = {"reportSha256": REPORT_SHA, "protocolSha256": report["protocolSha256"],
                "replayFromPhysicalKIdentical": True, "reconcilesWithoutClosing": "DIFFUSE_BACKGROUND/2",
                "diagnostic": report}
    matching = [row for row in ledger["axes"] if row["id"] == "DIFFUSE_BACKGROUND/2"]
    if len(matching) != 1:
        raise ValueError("Coverage axis missing")
    matching[0]["additionalEvidenceV459"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V459", baseVersion=458,
                     parentSha256=knowledge_provenance["sha256"], incrementV459=evidence)
    encoded = tools["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V459", previousLedgerSha256=ledger_provenance["sha256"],
                  knowledgeSha256=tools["sha"](encoded), reconciliationV459=evidence)
    output = ROOT / "finali"
    output.mkdir()
    (output / "conoscenza-v459.json").write_bytes(encoded)
    (output / "rendiconto-v459.json").write_bytes(tools["encode"](ledger))


if __name__ == "__main__":
    main()
