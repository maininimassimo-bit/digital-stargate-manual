"""Reconcile the A8 registration in v471 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "6dce55448993e6f6140c901b132085d4049aa1b5"
ARCHIVE = ("BKL046-GO9433-Scie-Maschere-Appaiate-20261210.zip",
           "de4dd9bd486e71b6620a7ccc04fa5a945606c0c0f5e9a8321495c2439406cc1b")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-scie-maschere-appaiate-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v470.json")
    knowledge, knowledge_pin = previous("conoscenza-v470.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical replicas differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_A8_ASTROMETRIC_REGISTRATION_V1" or report["scientificClosures"] or
            {row["ordinal"] for row in report["rows"]} != {1071, 1079, 284, 1152} or
            not all(row["qualified"] and not any(row["registeredFlags"]) and
                    not any(row["nearbySaturationCounts"]) for row in report["rows"])):
        raise ValueError("Registration or DQ flags differ")
    evidence = {"reportSha256": sha256(raw).hexdigest(), "protocolSha256": report["protocolSha256"],
                "replayFromPhysicalKIdentical": True, "reconcilesWithoutClosing": "SATURATION_BLEND/1",
                "heldOutP90Pixels": {str(row["ordinal"]): row["heldOutP90Px"] for row in report["rows"]},
                "distance1079To1152Pixels": report["distance1079To1152Pixels"],
                "sourcePhysicallyIdentified": False, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "SATURATION_BLEND/1"]
    axis["additionalEvidenceV471"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V471", baseVersion=470,
                     parentSha256=knowledge_pin, incrementV471=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V471", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV471=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v471.json", data), ("rendiconto-v471.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
