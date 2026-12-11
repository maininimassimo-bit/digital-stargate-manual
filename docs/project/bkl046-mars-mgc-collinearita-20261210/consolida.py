"""Reconcile the DECam diagnostic with the open BKL-046 knowledge ledger."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "769590dbab296f2f848b7f74817966da9bb64e29"
ARCHIVE = ("BKL046-MARS-MGC-Additivo-Moltiplicativo-20261210.zip",
           "b703c3fbe1137f5a1470d0129e97f0993d5c6054cd77b7a3bc21f4937adf91ef")
EVIDENCE_SHA = "c4c682a19be9e63aaba0f0908accacc41bc114965cc8df1d317f87d508e6baf3"


def main():
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))

    def parent(name):
        return tools["fetch"]((PARENT, f"docs/project/bkl046-mars-mgc-additivo-moltiplicativo-20261210/finali/{name}", ARCHIVE, name))

    _, knowledge_raw, knowledge_provenance = parent("conoscenza-v445.json")
    _, ledger_raw, ledger_provenance = parent("rendiconto-v445.json")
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
            or set(report["exposures"]) != {"728257", "819787"}):
        raise ValueError("Diagnostic scope differs")
    evidence = {"reportSha256": EVIDENCE_SHA, "repeatFromPhysicalKIdentical": True,
                "reconcilesWithoutClosing": "DIFFUSE_BACKGROUND/2", "diagnostic": report}
    matching = [row for row in ledger["axes"] if row["id"] == "DIFFUSE_BACKGROUND/2"]
    if len(matching) != 1:
        raise ValueError("Diffuse background axis missing")
    matching[0]["additionalEvidenceV446"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V446", baseVersion=445,
                     parentSha256=knowledge_provenance["sha256"], incrementV446=evidence)
    encoded = tools["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V446", previousLedgerSha256=ledger_provenance["sha256"],
                  knowledgeSha256=tools["sha"](encoded), reconciliationV446=evidence)
    output = ROOT / "finali"
    output.mkdir()
    (output / "conoscenza-v446.json").write_bytes(encoded)
    (output / "rendiconto-v446.json").write_bytes(tools["encode"](ledger))


if __name__ == "__main__":
    main()
