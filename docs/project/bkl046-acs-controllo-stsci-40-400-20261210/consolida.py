"""Reconcile the the independent 40/400-second control in v480 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "ce60b849d836a57a4685923bed471e53e795100d"
ARCHIVE = ("BKL046-GO9433-Alone-Contaminazione-20261210.zip",
           "d474179cde277d86e1f75990158b6a60c08589cd906ea02c8be90cc1af79a174")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-alone-contaminazione-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v479.json")
    knowledge, knowledge_pin = previous("conoscenza-v479.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-wcs-0.json").read_bytes()
    if raw != (ROOT / "riscontro-wcs-1.json").read_bytes():
        raise ValueError("Physical replicas differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_ACS_STSCI_40_400_CONTROL_V1" or report["scientificClosures"] or
            report["nativeExecutions"] or report["go9433LinearityValidated"] or len(report["rows"]) != 3):
        raise ValueError("Independent control scope differs")
    controls = [{"center": row["centerLongXY"], "ratios": {key: value["ratioLongToShort"]
                for key,value in row["measurements"].items()},
                "shortSaturatedPixels": row["measurements"]["exact-256"]["shortSaturatedPixels"]}
                for row in report["rows"]]
    evidence = {"reportSha256": sha256(raw).hexdigest(),
                "reconcilesWithoutClosing": "SATURATION_BLEND/1",
                "replayFromPhysicalKIdentical": True,
                "independentControls": controls,
                "go9433LinearityValidated": False, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "SATURATION_BLEND/1"]
    axis["additionalEvidenceV480"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V480", baseVersion=479,
                     parentSha256=knowledge_pin, incrementV480=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V480", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV480=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v480.json", data), ("rendiconto-v480.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
