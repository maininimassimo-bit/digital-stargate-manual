"""Reconcile the the five-second registration failure in v474 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "52081df31aa131757b6d9abd433de25cc6e0681a"
ARCHIVE = ("BKL046-GO9433-A8-Trasferimento-20261210.zip",
           "d49e4b134805fb1faffacb837a2c2ae2e352cfb616d3eb7116e7e88be682bfc0")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-a8-trasferimento-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v473.json")
    knowledge, knowledge_pin = previous("conoscenza-v473.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical replicas differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_FIVE_SECOND_PHOTOMETRY_V1" or report["scientificClosures"] or
            report["nativeExecutions"] or report["absoluteLinearityValidated"] or len(report["observations"]) != 2 or
            any(row["registration"]["qualified"] or "photometry" in row
                for item in report["observations"] for row in item["rows"])):
        raise ValueError("Five-second observation state differs")
    controls = {item["exposure"]: {str(row["ordinal"]): [row["registration"]["training"],
                row["registration"]["heldOut"]] for row in item["rows"]} for item in report["observations"]}
    evidence = {"reportSha256": sha256(raw).hexdigest(), "protocolSha256": report["protocolSha256"],
                "replayFromPhysicalKIdentical": True, "reconcilesWithoutClosing": "SATURATION_BLEND/1",
                "trainedAndHeldOutControls": controls, "qualifiedRegistrations": 0, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "SATURATION_BLEND/1"]
    axis["additionalEvidenceV474"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V474", baseVersion=473,
                     parentSha256=knowledge_pin, incrementV474=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V474", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV474=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v474.json", data), ("rendiconto-v474.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
