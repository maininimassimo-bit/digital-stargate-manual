"""Reconcile the the aperture-trail union in v477 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "c5cf332668bbcb388601a78a642f119194fc7f5b"
ARCHIVE = ("BKL046-GO9433-A8-Carica-Scie-20261210.zip",
           "fef8b87b3876f1a409dd9f7748df7a29f5e2e4123f2d324d50bd47d84c0468ad")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-a8-carica-scie-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v476.json")
    knowledge, knowledge_pin = previous("conoscenza-v476.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical replicas differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_A8_TRAIL_APERTURE_UNION_V1" or report["scientificClosures"] or
            report["nativeExecutions"] or report["physicalRecoveryValidated"] or
            {row["ordinal"] for row in report["rows"]} != {1071, 1079, 284, 1152} or
            not all(row["status"] == "diagnostic-counts" for row in report["rows"])):
        raise ValueError("Union charge scope differs")
    evidence = {"reportSha256": sha256(raw).hexdigest(),
                "reconcilesWithoutClosing": "SATURATION_BLEND/1",
                "replayFromPhysicalKIdentical": True,
                "unionRatiosByOrdinal": {str(row["ordinal"]):
                    row["models"]["median"]["unionWithoutFlaggedApertureToScaledA8"] for row in report["rows"]},
                "physicalRecoveryValidated": False, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "SATURATION_BLEND/1"]
    axis["additionalEvidenceV477"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V477", baseVersion=476,
                     parentSha256=knowledge_pin, incrementV477=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V477", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV477=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v477.json", data), ("rendiconto-v477.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
