"""Reconcile the DECam diagnostic with the open BKL-046 knowledge ledger."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "4e158daf168da37a89eb7c41d7d7d4952d067328"
ARCHIVE = ("BKL046-Rendiconto-v444-MGC-DECam-20261209.zip",
           "2ee989b5ce7e51863df1164f96739082d5c3fb3c2bd42a12e0875023a5ffe783")
EVIDENCE_SHA = "099df2edff11507be1e90f14f128bdadecfc9a54865e4a03de6ed6c75695ce0e"


def main():
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))

    def parent(name):
        return tools["fetch"]((PARENT, f"docs/project/bkl046-rendiconto-v444/finali/{name}", ARCHIVE, name))

    _, knowledge_raw, knowledge_provenance = parent("conoscenza-v444.json")
    _, ledger_raw, ledger_provenance = parent("rendiconto-v444.json")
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
            or set(report["results"]) != {"728257", "819787"}):
        raise ValueError("Diagnostic scope differs")
    evidence = {"reportSha256": EVIDENCE_SHA, "repeatFromPhysicalKIdentical": True,
                "reconcilesWithoutClosing": "DIFFUSE_BACKGROUND/2", "diagnostic": report}
    matching = [row for row in ledger["axes"] if row["id"] == "DIFFUSE_BACKGROUND/2"]
    if len(matching) != 1:
        raise ValueError("Diffuse background axis missing")
    matching[0]["additionalEvidenceV445"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V445", baseVersion=444,
                     parentSha256=knowledge_provenance["sha256"], incrementV445=evidence)
    encoded = tools["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V445", previousLedgerSha256=ledger_provenance["sha256"],
                  knowledgeSha256=tools["sha"](encoded), reconciliationV445=evidence)
    output = ROOT / "finali"
    output.mkdir()
    (output / "conoscenza-v445.json").write_bytes(encoded)
    (output / "rendiconto-v445.json").write_bytes(tools["encode"](ledger))


if __name__ == "__main__":
    main()
