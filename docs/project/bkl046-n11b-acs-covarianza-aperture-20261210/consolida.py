"""Reconcile the DECam diagnostic with the open BKL-046 knowledge ledger."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "e5ef1d392cab9f6265599f9d2d36f47542ba5881"
ARCHIVE = ("BKL046-N11B-ACS-Kernel-Aperture-20261210.zip",
           "f0e1d5035538d0c49ddfb71fabf1181137622165fbe150f46413bf0ebfcd78d9")
EVIDENCE_SHA = "fffdb24fd5f0c53d9294d56d7f68c8be91c5bc5e81189ee656ef548c567c68d6"


def main():
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))

    def parent(name):
        return tools["fetch"]((PARENT, f"docs/project/bkl046-n11b-acs-kernel-aperture-20261210/finali/{name}", ARCHIVE, name))

    _, knowledge_raw, knowledge_provenance = parent("conoscenza-v447.json")
    _, ledger_raw, ledger_provenance = parent("rendiconto-v447.json")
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
            or len(report["rows"]) != 8):
        raise ValueError("Diagnostic scope differs")
    evidence = {"reportSha256": EVIDENCE_SHA, "repeatFromPhysicalKIdentical": True,
                "reconcilesWithoutClosing": "NOISE_FLUX/3", "diagnostic": report}
    matching = [row for row in ledger["axes"] if row["id"] == "NOISE_FLUX/3"]
    if len(matching) != 1:
        raise ValueError("Resampled noise axis missing")
    matching[0]["additionalEvidenceV448"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V448", baseVersion=447,
                     parentSha256=knowledge_provenance["sha256"], incrementV448=evidence)
    encoded = tools["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V448", previousLedgerSha256=ledger_provenance["sha256"],
                  knowledgeSha256=tools["sha"](encoded), reconciliationV448=evidence)
    output = ROOT / "finali"
    output.mkdir()
    (output / "conoscenza-v448.json").write_bytes(encoded)
    (output / "rendiconto-v448.json").write_bytes(tools["encode"](ledger))


if __name__ == "__main__":
    main()
