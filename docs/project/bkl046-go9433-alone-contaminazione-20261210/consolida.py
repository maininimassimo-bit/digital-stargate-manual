"""Reconcile the source contamination around the trails in v479 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "fb98120d2345d2cf17c8cafdc6b4717d186dda4d"
ARCHIVE = ("BKL046-GO9433-Alone-Scie-20261210.zip",
           "5954182fad65b2bc58068ac83890bbc3fd58e1996e55cd640e989569a7575471")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-alone-scie-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v478.json")
    knowledge, knowledge_pin = previous("conoscenza-v478.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical replicas differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_A8_HALO_COMPETING_PEAKS_V1" or report["scientificClosures"] or
            report["nativeExecutions"] or report["physicalRecoveryValidated"] or report["contaminationExcluded"] or
            set(report["regions"]) != {"1071", "1079", "284", "1152"}):
        raise ValueError("Contamination screen scope differs")
    screening = {ordinal: {"nearbyPeaks": len(row["competingPeaks"]),
            "fractionOfHaloRemovedAtRadius5": 1-row["maskedCharge"]["5"]["measure"]["electrons"]/row["haloElectronsUnmasked"]}
            for ordinal,row in report["regions"].items()}
    evidence = {"reportSha256": sha256(raw).hexdigest(),
                "reconcilesWithoutClosing": "SATURATION_BLEND/1",
                "replayFromPhysicalKIdentical": True,
                "screening": screening,
                "contaminationExcluded": False, "physicalRecoveryValidated": False, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "SATURATION_BLEND/1"]
    axis["additionalEvidenceV479"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V479", baseVersion=478,
                     parentSha256=knowledge_pin, incrementV479=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V479", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV479=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v479.json", data), ("rendiconto-v479.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
