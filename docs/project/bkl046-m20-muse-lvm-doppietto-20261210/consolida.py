"""Reconcile the paired M20 nitrogen doublet in v496 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "1163ebe3167d61bde93e467b3223c07ede2812f1"
ARCHIVE = ("BKL046-GO9433-Rumore-CTE-20261210.zip",
           "124d5a3852768e407de9e6f65c701b98473bc0f78b8731feecaf30013ec00783")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-rumore-cte-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v495.json")
    knowledge, knowledge_pin = previous("conoscenza-v495.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical results differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_M20_MUSE_LVM_DOUBLET_PAIRED_V1" or
            len(report["apertures"]) != 7 or report["matchedPerturbationsPerAperture"] != 18 or
            not report["exactBaselineReproduced"] or report["scientificClosures"] or report["nativeExecutions"]):
        raise ValueError("Unexpected M20 doublet comparison state")
    evidence = {"reconcilesWithoutClosing": "FILTER_COLOR/4",
                "duplicatePhysicalReadbackIdentical": True,
                "reportSha256": sha256(raw).hexdigest(),
                "exactPredecessorReplaySha256": report["baselineSha256"],
                "pairedApertures": report["apertures"], "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "FILTER_COLOR/4"]
    axis["additionalEvidenceV496"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V496", baseVersion=495,
                     parentSha256=knowledge_pin, incrementV496=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V496", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV496=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v496.json", data), ("rendiconto-v496.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
