"""Reconcile the GO9018 guidance in v475 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "2578b1002b1ade0fdc2bd243e5b37771461bb95b"
ARCHIVE = ("BKL046-GO9433-Cinque-Secondi-Fotometria-20261210.zip",
           "f759982eb8ac46049cf6b95e6bc9b946188a36087776a2fb62a33d1b3e9a7e34")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-cinque-secondi-fotometria-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v474.json")
    knowledge, knowledge_pin = previous("conoscenza-v474.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical replicas differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9018_GUIDANCE_TELEMETRY_V1" or report["scientificClosures"] or
            report["absoluteSkyAlignmentVerified"] or len(report["observations"]) != 3):
        raise ValueError("Guidance observation state differs")
    members = [row for item in report["observations"] for row in item["members"]]
    five = [row for row in members if row["secondsIntegratedInScienceHeader"] == 5]
    if len(five) != 2 or any(row["telemetryGuideMode"] != "GYRO" or not row["guideStarFailure"] for row in five):
        raise ValueError("Five-second guidance evidence differs")
    evidence = {"reportSha256": sha256(raw).hexdigest(),
                "replayFromPhysicalKIdentical": True, "reconcilesWithoutClosing": "SATURATION_BLEND/1",
                "fiveSecondGuidance": five, "absoluteSkyAlignmentVerified": False, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "SATURATION_BLEND/1"]
    axis["additionalEvidenceV475"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V475", baseVersion=474,
                     parentSha256=knowledge_pin, incrementV475=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V475", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV475=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v475.json", data), ("rendiconto-v475.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
