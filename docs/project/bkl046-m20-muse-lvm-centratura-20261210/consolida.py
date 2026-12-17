"""Reconcile the centering and radial weighting control on M20 in v499 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "75ff7f554a4bc186179f1b68929c73c36200f3a9"
ARCHIVE = ("BKL046-M20-MUSE-LVM-Raggi-20261210.zip",
           "9d53e4a80d278bbe676994cd0c38e898f14c4e91cd55e38e16d56eca0312cd52")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-m20-muse-lvm-raggi-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v498.json")
    knowledge, knowledge_pin = previous("conoscenza-v498.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical results differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_M20_MUSE_LVM_CENTERING_V1" or
            len(report["apertures"]) != 7 or report["scientificClosures"] or report["nativeExecutions"]):
        raise ValueError("Unexpected M20 centering state")
    outcomes = [variant["status"] for row in report["apertures"] for variant in row["offsets"]]
    if len(outcomes) != 175 or not set(outcomes) <= {"measured", "coverage-refused", "spectral-refused"}:
        raise ValueError("Unexpected offset variant state")
    evidence = {"reconcilesWithoutClosing": "FILTER_COLOR/4",
                "duplicatePhysicalReadbackIdentical": True,
                "reportSha256": sha256(raw).hexdigest(),
                "exactPredecessorReplaySha256": report["exactReplaySha256"],
                "qualifiedVariants": outcomes.count("measured"),
                "pairedApertures": [{key: value for key, value in row.items() if key != "offsets"}
                                    for row in report["apertures"]], "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "FILTER_COLOR/4"]
    axis["additionalEvidenceV499"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V499", baseVersion=498,
                     parentSha256=knowledge_pin, incrementV499=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V499", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV499=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v499.json", data), ("rendiconto-v499.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
