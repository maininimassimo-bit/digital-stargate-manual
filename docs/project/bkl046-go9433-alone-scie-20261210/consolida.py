"""Reconcile the neighbouring trail charges in v478 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "103861f4a2c2476b0f573608e781f4a95a0564ef"
ARCHIVE = ("BKL046-GO9433-Unione-Apertura-Scia-20261210.zip",
           "51fe683e20b6d46a120b34c806501dd20e1ba986c391d84920128656f48708d9")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-unione-apertura-scia-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v477.json")
    knowledge, knowledge_pin = previous("conoscenza-v477.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-distanti-0.json").read_bytes()
    if raw != (ROOT / "riscontro-distanti-1.json").read_bytes():
        raise ValueError("Physical replicas differ")
    initial = (ROOT / "riscontro-0.json").read_bytes()
    if initial != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Initial physical replicas differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_A8_TRAIL_HALO_V1" or report["scientificClosures"] or
            report["nativeExecutions"] or report["physicalRecoveryValidated"] or
            set(report["regions"]) != {"1071", "1079", "284", "1152"}):
        raise ValueError("Halo measure scope differs")
    extended = {ordinal: {item["axis"]: [sample["toScaledA8"] for sample in item["samples"]]
                           for item in rows if item["radius"] == 3} for ordinal,rows in report["regions"].items()}
    evidence = {"reportSha256": sha256(raw).hexdigest(), "initialReportSha256": sha256(initial).hexdigest(),
                "reconcilesWithoutClosing": "SATURATION_BLEND/1",
                "replayFromPhysicalKIdentical": True,
                "threePixelHaloAndShiftedControlsToScaledA8": extended,
                "physicalRecoveryValidated": False, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "SATURATION_BLEND/1"]
    axis["additionalEvidenceV478"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V478", baseVersion=477,
                     parentSha256=knowledge_pin, incrementV478=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V478", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV478=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v478.json", data), ("rendiconto-v478.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
