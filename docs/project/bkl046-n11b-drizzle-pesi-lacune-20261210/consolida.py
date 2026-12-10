"""Reconcile the DECam diagnostic with the open BKL-046 knowledge ledger."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "de4197cb0fc14d15cd52d1e13b29e891e7b59f1d"
ARCHIVE = ("BKL046-N11B-ACS-Covarianza-Aperture-20261210.zip",
           "ce86a3e0bce375b7ecdfcacbff0cafb0b98b42ceeffb235026e0d328001d1249")
EVIDENCE_SHA = "1ad59e392f2a3f5f2dc5e8b562c1bc9c6a67ab21938bf40518acb396d7afd4a7"


def main():
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))

    def parent(name):
        return tools["fetch"]((PARENT, f"docs/project/bkl046-n11b-acs-covarianza-aperture-20261210/finali/{name}", ARCHIVE, name))

    _, knowledge_raw, knowledge_provenance = parent("conoscenza-v448.json")
    _, ledger_raw, ledger_provenance = parent("rendiconto-v448.json")
    knowledge, ledger = json.loads(knowledge_raw), json.loads(ledger_raw)
    if (ledger["knowledgeSha256"] != knowledge_provenance["sha256"]
            or knowledge["scientificClosures"] != 0 or ledger["scientificClosuresAdded"] != 0
            or knowledge["finalKnowledgeAccepted"] or ledger["completeGithubTransferVerified"]
            or len(ledger["axes"]) != 25 or not all(row["open"] for row in ledger["axes"])):
        raise ValueError("Unexpected parent completion state")

    measured = (ROOT / "riscontro.json").read_bytes()
    if sha256(measured).hexdigest() != EVIDENCE_SHA or measured != (ROOT / "replica.json").read_bytes():
        raise ValueError("Independent replay differs")
    report = json.loads(measured)
    if (report["scientificClosure"] or report["nativeExecutions"] != 0
            or len(report["cases"]) != 384 or report["observedSources"] != 3):
        raise ValueError("Diagnostic scope differs")
    evidence = {"reportSha256": EVIDENCE_SHA, "independentReplayFromHIdentical": True,
                "reconcilesWithoutClosing": "CFA_DITHER_DRIZZLE/3", "diagnostic": {key:value for key,value in report.items() if key != "cases"}}
    matching = [row for row in ledger["axes"] if row["id"] == "CFA_DITHER_DRIZZLE/3"]
    if len(matching) != 1:
        raise ValueError("Coverage axis missing")
    matching[0]["additionalEvidenceV449"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V449", baseVersion=448,
                     parentSha256=knowledge_provenance["sha256"], incrementV449=evidence)
    encoded = tools["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V449", previousLedgerSha256=ledger_provenance["sha256"],
                  knowledgeSha256=tools["sha"](encoded), reconciliationV449=evidence)
    output = ROOT / "finali"
    output.mkdir()
    (output / "conoscenza-v449.json").write_bytes(encoded)
    (output / "rendiconto-v449.json").write_bytes(tools["encode"](ledger))


if __name__ == "__main__":
    main()
