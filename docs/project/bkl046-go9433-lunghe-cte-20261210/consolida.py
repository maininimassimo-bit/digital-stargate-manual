"""Reconcile the long-exposure CTE comparison in v485 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "c061301ce2e5e62c5418106c189a6f0136bfca6d"
ARCHIVE = ("BKL046-GO9433-A8-Gaia-Qualita-20261210.zip",
           "ccab6c75ebf2999d0849cc15ff4921d8ba4f1c8e99e20b5aa0d23700a1c989c3")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-a8-gaia-qualita-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v484.json")
    knowledge, knowledge_pin = previous("conoscenza-v484.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical results differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_LONG_FLT_FLC_COMPARISON_V1" or
            report["scientificClosures"] or report["longExposureLinearityValidated"] or
            report["nativeExecutions"] or set(report["regions"]) != {"1071", "1079", "284", "1152"} or
            any(row["status"] != "diagnostic-counts" for row in report["regions"].values())):
        raise ValueError("Long FLC comparison differs")
    comparison = {key: {"unionFlcToFlt": row["models"]["median"]["unionFlcToFlt"],
                        "haloFlcToFlt": row["haloFlcToFlt"]} for key,row in report["regions"].items()}
    evidence = {"reportSha256": sha256(raw).hexdigest(),
                "reconcilesWithoutClosing": "SATURATION_BLEND/1",
                "replayFromPhysicalKIdentical": True,
                "sameMaskLongFltFlcComparison": comparison,
                "longExposureLinearityValidated": False, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "SATURATION_BLEND/1"]
    axis["additionalEvidenceV485"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V485", baseVersion=484,
                     parentSha256=knowledge_pin, incrementV485=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V485", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV485=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v485.json", data), ("rendiconto-v485.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
