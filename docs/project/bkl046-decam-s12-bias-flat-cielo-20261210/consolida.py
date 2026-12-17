"""Reconcile the DECam sky photometry into the existing BKL-046 ledger."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "5cae9a264985d1d15c927a884004be764ff2aed6"
ARCHIVE = ("BKL046-DECam-S12-Bias-Cielo-Stessa-Notte-20261210.zip",
           "fa9a54927c7616b7294b67bd009ffb722e56bedbcc511b102a266c2f173b239b")
REPORT_SHA = "658bd3366b7439f85578c4a7f72ae71b4f6d2d8a7660e0255afc9d47925d779e"


def main():
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))

    def parent(name):
        path = f"docs/project/bkl046-decam-s12-bias-cielo-stessa-notte-20261210/finali/{name}"
        return tools["fetch"]((PARENT, path, ARCHIVE, name))

    _, knowledge_raw, knowledge_provenance = parent("conoscenza-v460.json")
    _, ledger_raw, ledger_provenance = parent("rendiconto-v460.json")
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
    groups = report["comparisons"]
    if (report["schema"] != "BKL046_DECAM_S12_BIAS_WITH_NIGHTLY_FLAT_V1"
            or report["scientificClosure"] or report["nativeExecutions"]
            or set(groups) != {"A-before", "A-after", "B-before", "B-after"}
            or min(row["sources"] for row in groups.values()) < 12):
        raise ValueError("Unexpected tested scope")
    evidence = {"reportSha256": REPORT_SHA, "protocolSha256": report["protocolSha256"],
                "replayFromPhysicalKIdentical": True, "reconcilesWithoutClosing": "DIFFUSE_BACKGROUND/2",
                "diagnostic": report}
    matching = [row for row in ledger["axes"] if row["id"] == "DIFFUSE_BACKGROUND/2"]
    if len(matching) != 1:
        raise ValueError("Coverage axis missing")
    matching[0]["additionalEvidenceV461"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V461", baseVersion=460,
                     parentSha256=knowledge_provenance["sha256"], incrementV461=evidence)
    encoded = tools["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V461", previousLedgerSha256=ledger_provenance["sha256"],
                  knowledgeSha256=tools["sha"](encoded), reconciliationV461=evidence)
    output = ROOT / "finali"
    output.mkdir()
    (output / "conoscenza-v461.json").write_bytes(encoded)
    (output / "rendiconto-v461.json").write_bytes(tools["encode"](ledger))


if __name__ == "__main__":
    main()
