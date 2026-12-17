"""Reconcile the A8 transfer limits in v473 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "a92b86763e6ea3368a3126f788c4ff9cfced1f73"
ARCHIVE = ("BKL046-GO9433-A8-Fotometria-20261210.zip",
           "00309571fb277edfcef82f7151c793f522040a7748c9f8746091bbdfbe0cf27b")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-a8-fotometria-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v472.json")
    knowledge, knowledge_pin = previous("conoscenza-v472.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical replicas differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_A8_TEN_SECOND_TRANSFER_V1" or report["scientificClosures"] or
            report["nativeExecutions"] or report["transferTo340SecondsVerified"] or
            set(report["targetsToBrightestControl"]) != {"1071", "1079", "284", "1152"} or
            report["pooled"]["accepted"] < 1):
        raise ValueError("A8 transfer scope differs")
    evidence = {"reportSha256": sha256(raw).hexdigest(), "protocolSha256": report["protocolSha256"],
                "replayFromPhysicalKIdentical": True, "reconcilesWithoutClosing": "SATURATION_BLEND/1",
                "targetsToBrightestControl": report["targetsToBrightestControl"], "matched": report["pooled"],
                "transferTo340SecondsVerified": False, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "SATURATION_BLEND/1"]
    axis["additionalEvidenceV473"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V473", baseVersion=472,
                     parentSha256=knowledge_pin, incrementV473=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V473", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV473=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v473.json", data), ("rendiconto-v473.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
