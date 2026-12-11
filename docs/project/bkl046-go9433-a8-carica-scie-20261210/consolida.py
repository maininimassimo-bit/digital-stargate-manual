"""Reconcile the conditional trail charges in v476 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "b1d4476f1c5b4cbe41c1ca516b150b4b232a2cbe"
ARCHIVE = ("BKL046-GO9433-GO9018-Guida-20261210.zip",
           "f9516d782eb390eec5bf6a606ad794bb27f51641f5bea738b4cbe977a5a8c68c")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-go9018-guida-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v475.json")
    knowledge, knowledge_pin = previous("conoscenza-v475.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro.json").read_bytes()
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_A8_TRAIL_CHARGE_CONDITIONAL_V1" or report["scientificClosures"] or
            report["nativeExecutions"] or report["physicalRecoveryValidated"] or
            {row["ordinal"] for row in report["rows"]} != {1071, 1079, 284, 1152}):
        raise ValueError("Trail charge scope differs")
    evidence = {"reportSha256": sha256(raw).hexdigest(),
                "reconcilesWithoutClosing": "SATURATION_BLEND/1",
                "conditionalInputs": {"trailSha256": report["trailSha256"], "a8Sha256": report["a8PhotometrySha256"]},
                "ratiosByOrdinal": {str(row["ordinal"]): row["apertures"]["5"]["countToScaledA8"]["primary"]
                                   for row in report["rows"]},
                "sameA8PeakSecondVisitToFirstCounts": report["sameA8PeakSecondVisitToFirstCounts"],
                "physicalRecoveryValidated": False, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "SATURATION_BLEND/1"]
    axis["additionalEvidenceV476"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V476", baseVersion=475,
                     parentSha256=knowledge_pin, incrementV476=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V476", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV476=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v476.json", data), ("rendiconto-v476.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
