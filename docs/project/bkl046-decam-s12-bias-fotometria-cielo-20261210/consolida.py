"""Reconcile the DECam sky photometry into the existing BKL-046 ledger."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "1ddcfa0a07e8c571d35839ca6d1cb606ce0a5a3c"
ARCHIVE = ("BKL046-DECam-S12-Bias-Dark-Indipendenti-20261210.zip",
           "11aeb6c2c5fea0baf5520ed33a535a5780b00698ae8795b2476a6e9bb9ae1071")
REPORT_SHA = "e91c7bcba726173a5750e06b56a983058edb1f14e99f5a8e1619df4f0d1c2ace"


def main():
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))

    def parent(name):
        path = f"docs/project/bkl046-decam-s12-bias-dark-indipendenti-20261210/finali/{name}"
        return tools["fetch"]((PARENT, path, ARCHIVE, name))

    _, knowledge_raw, knowledge_provenance = parent("conoscenza-v457.json")
    _, ledger_raw, ledger_provenance = parent("rendiconto-v457.json")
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
    pairs = [pair for result in report["results"].values() for group in result["pairs"].values() for pair in group]
    if (report["schema"] != "BKL046_S12_SKY_APERTURE_BIAS_SENSITIVITY_V1"
            or report["scientificClosure"] or report["nativeExecutions"]
            or report["frames"] != 6 or len(pairs) != 12 or min(row["matches"] for row in pairs) < 12):
        raise ValueError("Unexpected tested scope")
    evidence = {"reportSha256": REPORT_SHA, "protocolSha256": report["protocolSha256"],
                "replayFromPhysicalKIdentical": True, "reconcilesWithoutClosing": "DIFFUSE_BACKGROUND/2",
                "diagnostic": report}
    matching = [row for row in ledger["axes"] if row["id"] == "DIFFUSE_BACKGROUND/2"]
    if len(matching) != 1:
        raise ValueError("Coverage axis missing")
    matching[0]["additionalEvidenceV458"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V458", baseVersion=457,
                     parentSha256=knowledge_provenance["sha256"], incrementV458=evidence)
    encoded = tools["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V458", previousLedgerSha256=ledger_provenance["sha256"],
                  knowledgeSha256=tools["sha"](encoded), reconciliationV458=evidence)
    output = ROOT / "finali"
    output.mkdir()
    (output / "conoscenza-v458.json").write_bytes(encoded)
    (output / "rendiconto-v458.json").write_bytes(tools["encode"](ledger))


if __name__ == "__main__":
    main()
