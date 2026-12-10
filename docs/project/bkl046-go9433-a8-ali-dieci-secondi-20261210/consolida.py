"""Reconcile the the paired wing transfer in v486 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "fe3d5ea4035dd6617c7294982a539dfa78aa37fd"
ARCHIVE = ("BKL046-GO9433-Lunghe-CTE-20261210.zip",
           "8615c21676a1d9211150def99073f611c3506b3c910bbb5b6539bb2406699b55")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-lunghe-cte-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v485.json")
    knowledge, knowledge_pin = previous("conoscenza-v485.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical results differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_A8_TEN_SECOND_WING_TRANSFER_V1" or
            report["scientificClosures"] or report["longExposureLinearityValidated"] or
            report["saturatedCoreLinearityValidated"] or report["nativeExecutions"] or
            {row["ordinal"] for row in report["rows"]} != {1071, 1079, 284, 1152}):
        raise ValueError("Wing transfer evidence differs")
    comparison = {str(row["ordinal"]): [ring["full"] for ring in row["rings"]] for row in report["rows"]}
    evidence = {"reportSha256": sha256(raw).hexdigest(),
                "reconcilesWithoutClosing": "SATURATION_BLEND/1",
                "replayFromPhysicalKIdentical": True,
                "pairedWingTransfer": comparison,
                "saturatedCoreLinearityValidated": False,
                "longExposureLinearityValidated": False, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "SATURATION_BLEND/1"]
    axis["additionalEvidenceV486"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V486", baseVersion=485,
                     parentSha256=knowledge_pin, incrementV486=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V486", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV486=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v486.json", data), ("rendiconto-v486.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
