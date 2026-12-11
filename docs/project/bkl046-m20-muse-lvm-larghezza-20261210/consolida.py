"""Reconcile the spectral width control on M20 in v497 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "f019208cd58ad4d8e7a46aa45d617e4155d288d4"
ARCHIVE = ("BKL046-M20-MUSE-LVM-Doppietto-20261210.zip",
           "999034c9497206b1b500cd0bf75e5106e637f7ce855b9612fe10f8b9b739382b")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-m20-muse-lvm-doppietto-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v496.json")
    knowledge, knowledge_pin = previous("conoscenza-v496.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical results differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_M20_MUSE_LVM_SPECTRAL_WIDTH_V1" or
            len(report["apertures"]) != 7 or report["scientificClosures"] or report["nativeExecutions"]):
        raise ValueError("Unexpected M20 spectral width state")
    outcomes = [row["resolutionCheck"]["status"] for row in report["apertures"]]
    if not set(outcomes) <= {"width-matched", "width-mismatch", "spectral-support-refused"}:
        raise ValueError("Unexpected width control status")
    evidence = {"reconcilesWithoutClosing": "FILTER_COLOR/4",
                "duplicatePhysicalReadbackIdentical": True,
                "reportSha256": sha256(raw).hexdigest(),
                "exactPredecessorReplaySha256": report["exactReplaySha256"],
                "qualifiedWidthMatches": outcomes.count("width-matched"),
                "pairedApertures": report["apertures"], "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "FILTER_COLOR/4"]
    axis["additionalEvidenceV497"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V497", baseVersion=496,
                     parentSha256=knowledge_pin, incrementV497=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V497", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV497=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v497.json", data), ("rendiconto-v497.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
