"""Reconcile the matched FLT/FLC noise comparison in v495 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "ad4c7dc4d4cf542fb26861ff5edd0c44c4b263bf"
ARCHIVE = ("BKL046-IGAPS-v6-Verifica-Ricevute-20261210.zip",
           "bc7a3330d567a643182dde2e62ede32e6e2eea0c4edf79f28954faa9b6c43ab9")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-igaps-v6-verifica-ricevute-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v494.json")
    knowledge, knowledge_pin = previous("conoscenza-v494.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical results differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_PHYSICAL_RESAMPLING_CTE_V1" or
            len(report["tileCentersXY"]) != 25 or
            report["wcsPairCheck"]["mapsCompared"] != 50 or
            report["wcsPairCheck"]["maximumWeightDifference"] >= .00001 or
            report["scientificClosures"] or report["nativeExecutions"] or
            set(report["modes"]) != {"nearest", "bilinear"}):
        raise ValueError("Unexpected CTE comparison state")
    pooled = {mode: {shape: {name: item["pooled"] for name, item in measures.items()}
                     for shape, measures in shapes.items()}
              for mode, shapes in report["modes"].items()}
    evidence = {"reconcilesWithoutClosing": "NOISE_FLUX/3",
                "duplicatePhysicalReadbackIdentical": True,
                "reportSha256": sha256(raw).hexdigest(),
                "exactPredecessorReplaySha256": report["exactReplaySha256"],
                "wcsPairCheck": report["wcsPairCheck"],
                "pairedCteComparisons": pooled, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "NOISE_FLUX/3"]
    axis["additionalEvidenceV495"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V495", baseVersion=494,
                     parentSha256=knowledge_pin, incrementV495=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V495", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV495=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v495.json", data), ("rendiconto-v495.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
