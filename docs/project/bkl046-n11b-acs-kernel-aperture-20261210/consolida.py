"""Reconcile the DECam diagnostic with the open BKL-046 knowledge ledger."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "ea8de42822be759aaf7bbddb7cc222f1e98a3cf4"
ARCHIVE = ("BKL046-MARS-MGC-Collinearita-20261210.zip",
           "f53fd33aafd3faa65c0e99dcad16f37461849cf05cc489a2039a9c9733a8feec")
EVIDENCE_SHA = "40d4ad8f9bca6112fff0b2bacfe8add576a2fda31e05a44ed17a6ac8ec724ad2"


def main():
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))

    def parent(name):
        return tools["fetch"]((PARENT, f"docs/project/bkl046-mars-mgc-collinearita-20261210/finali/{name}", ARCHIVE, name))

    _, knowledge_raw, knowledge_provenance = parent("conoscenza-v446.json")
    _, ledger_raw, ledger_provenance = parent("rendiconto-v446.json")
    knowledge, ledger = json.loads(knowledge_raw), json.loads(ledger_raw)
    if (ledger["knowledgeSha256"] != knowledge_provenance["sha256"]
            or knowledge["scientificClosures"] != 0 or ledger["scientificClosuresAdded"] != 0
            or knowledge["finalKnowledgeAccepted"] or ledger["completeGithubTransferVerified"]
            or len(ledger["axes"]) != 25 or not all(row["open"] for row in ledger["axes"])):
        raise ValueError("Unexpected parent completion state")

    measured = (ROOT / "riscontro.json").read_bytes()
    if sha256(measured).hexdigest() != EVIDENCE_SHA or measured != (ROOT / "replica-K.json").read_bytes():
        raise ValueError("Independent replay differs")
    report = json.loads(measured)
    if (report["scientificClosure"] or report["nativeExecutions"] != 0
            or len(report["rows"]) != 12 or report["scienceFluxQualified"]):
        raise ValueError("Diagnostic scope differs")
    evidence = {"reportSha256": EVIDENCE_SHA, "repeatFromPhysicalKIdentical": True,
                "reconcilesWithoutClosing": "FILTER_COLOR/3", "diagnostic": report}
    matching = [row for row in ledger["axes"] if row["id"] == "FILTER_COLOR/3"]
    if len(matching) != 1:
        raise ValueError("Chromatic PSF axis missing")
    matching[0]["additionalEvidenceV447"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V447", baseVersion=446,
                     parentSha256=knowledge_provenance["sha256"], incrementV447=evidence)
    encoded = tools["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V447", previousLedgerSha256=ledger_provenance["sha256"],
                  knowledgeSha256=tools["sha"](encoded), reconciliationV447=evidence)
    output = ROOT / "finali"
    output.mkdir()
    (output / "conoscenza-v447.json").write_bytes(encoded)
    (output / "rendiconto-v447.json").write_bytes(tools["encode"](ledger))


if __name__ == "__main__":
    main()
