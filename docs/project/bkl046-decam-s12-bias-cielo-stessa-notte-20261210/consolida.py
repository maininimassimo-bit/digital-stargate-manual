"""Reconcile the DECam sky photometry into the existing BKL-046 ledger."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "3c54679485bb9d489ae8810bfb992bee97fdb7d9"
ARCHIVE = ("BKL046-DECam-S12-Bias-Terne-Cielo-20261210.zip",
           "5a5d46c3f9a9e4e23628d2cc77bc17cabbbcda49b7da522c6e3f4358cc449a21")
REPORT_SHA = "888a25778d0db61a821d0ae28ed88a8686de1e053a3a798bade15a9461318e3a"


def main():
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))

    def parent(name):
        path = f"docs/project/bkl046-decam-s12-bias-terne-cielo-20261210/finali/{name}"
        return tools["fetch"]((PARENT, path, ARCHIVE, name))

    _, knowledge_raw, knowledge_provenance = parent("conoscenza-v459.json")
    _, ledger_raw, ledger_provenance = parent("rendiconto-v459.json")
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
    if (report["schema"] != "BKL046_DECAM_S12_SAME_NIGHT_SKY_BIAS_V1"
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
    matching[0]["additionalEvidenceV460"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V460", baseVersion=459,
                     parentSha256=knowledge_provenance["sha256"], incrementV460=evidence)
    encoded = tools["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V460", previousLedgerSha256=ledger_provenance["sha256"],
                  knowledgeSha256=tools["sha"](encoded), reconciliationV460=evidence)
    output = ROOT / "finali"
    output.mkdir()
    (output / "conoscenza-v460.json").write_bytes(encoded)
    (output / "rendiconto-v460.json").write_bytes(tools["encode"](ledger))


if __name__ == "__main__":
    main()
