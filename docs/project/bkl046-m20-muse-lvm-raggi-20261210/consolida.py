"""Reconcile the radial aperture control on M20 in v498 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "4f7c257c58a770ea8867437767dc24cd994732ac"
ARCHIVE = ("BKL046-M20-MUSE-LVM-Larghezza-20261210.zip",
           "38ca3f13135ac70c934737031d0fc88ef1b1015cd0370570af1913725a712d18")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-m20-muse-lvm-larghezza-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v497.json")
    knowledge, knowledge_pin = previous("conoscenza-v497.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical results differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_M20_MUSE_LVM_RADIAL_APERTURE_V1" or
            len(report["apertures"]) != 7 or report["scientificClosures"] or report["nativeExecutions"]):
        raise ValueError("Unexpected M20 radial aperture state")
    outcomes = [variant["status"] for row in report["apertures"] for variant in row["radialVariants"]]
    if len(outcomes) != 28 or not set(outcomes) <= {"measured", "coverage-refused", "spectral-refused"}:
        raise ValueError("Unexpected aperture variant state")
    evidence = {"reconcilesWithoutClosing": "FILTER_COLOR/4",
                "duplicatePhysicalReadbackIdentical": True,
                "reportSha256": sha256(raw).hexdigest(),
                "exactPredecessorReplaySha256": report["exactReplaySha256"],
                "qualifiedVariants": outcomes.count("measured"),
                "pairedApertures": report["apertures"], "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "FILTER_COLOR/4"]
    axis["additionalEvidenceV498"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V498", baseVersion=497,
                     parentSha256=knowledge_pin, incrementV498=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V498", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV498=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v498.json", data), ("rendiconto-v498.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
