"""Reconcile the matched-aperture experiment with BKL-046's frozen ledger."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "df16e7f77efa8340e0e9fe1a77b4a7b1f11a7eea"
ARCHIVE = ("BKL046-N11B-Drizzle-Pesi-Lacune-20261210.zip",
           "45a680f7d7a7a37c808cde6bd3dd279db61983dd700e6b27156fd749020eb5ff")
PROTOCOL_SHA = "797558c9fd9793af3cb01a9dd54e5cf5da3709dd237f5f0ca218295389940667"


def main():
    helper = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"
    if sha256(helper.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Evidence verifier differs")
    tools = runpy.run_path(str(helper))

    def parent(name):
        path = f"docs/project/bkl046-n11b-drizzle-pesi-lacune-20261210/finali/{name}"
        return tools["fetch"]((PARENT, path, ARCHIVE, name))

    _, knowledge_raw, knowledge_provenance = parent("conoscenza-v449.json")
    _, ledger_raw, ledger_provenance = parent("rendiconto-v449.json")
    knowledge, ledger = json.loads(knowledge_raw), json.loads(ledger_raw)
    if (ledger["knowledgeSha256"] != knowledge_provenance["sha256"]
            or knowledge["scientificClosures"] != 0 or ledger["scientificClosuresAdded"] != 0
            or knowledge["finalKnowledgeAccepted"] or ledger["completeGithubTransferVerified"]
            or len(ledger["axes"]) != 25 or not all(row["open"] for row in ledger["axes"])):
        raise ValueError("Unexpected parent completion state")

    measured = (ROOT / "riscontro.json").read_bytes()
    if measured != (ROOT / "replica.json").read_bytes():
        raise ValueError("Replay differs")
    if sha256((ROOT / "PROTOCOLLO.md").read_bytes()).hexdigest() != PROTOCOL_SHA:
        raise ValueError("Protocol differs")
    report = json.loads(measured)
    if (report["schema"] != "BKL046_N11B_GAPS_MATCHED_APERTURE_V1"
            or report["scientificClosure"] or report["nativeExecutions"] != 0
            or len(report["cases"]) != 384):
        raise ValueError("Diagnostic scope differs")
    evidence = {"reportSha256": sha256(measured).hexdigest(), "protocolSha256": PROTOCOL_SHA,
                "replayFromHIdentical": True, "reconcilesWithoutClosing": "CFA_DITHER_DRIZZLE/3",
                "diagnostic": {key: value for key, value in report.items() if key != "cases"}}
    matching = [row for row in ledger["axes"] if row["id"] == "CFA_DITHER_DRIZZLE/3"]
    if len(matching) != 1:
        raise ValueError("Coverage axis missing")
    matching[0]["additionalEvidenceV450"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V450", baseVersion=449,
                     parentSha256=knowledge_provenance["sha256"], incrementV450=evidence)
    encoded = tools["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V450", previousLedgerSha256=ledger_provenance["sha256"],
                  knowledgeSha256=tools["sha"](encoded), reconciliationV450=evidence)
    output = ROOT / "finali"
    output.mkdir()
    (output / "conoscenza-v450.json").write_bytes(encoded)
    (output / "rendiconto-v450.json").write_bytes(tools["encode"](ledger))


if __name__ == "__main__":
    main()
