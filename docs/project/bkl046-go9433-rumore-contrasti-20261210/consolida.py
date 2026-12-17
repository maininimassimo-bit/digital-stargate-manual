"""Reconcile the matched spatial contrast comparison in v492 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "e56f8acda1e78bf655d6dcecac7d202e84585692"
ARCHIVE = ("BKL046-GO9433-Rumore-Struttura-A8-20261210.zip",
           "373b6c2a6ab4c61ae735a27bac273defd9635a67b067e73866432b9c6b3dee04")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-rumore-struttura-a8-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v491.json")
    knowledge, knowledge_pin = previous("conoscenza-v491.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical results differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_PHYSICAL_RESAMPLING_CONTRASTS_V1" or
            report["scientificClosures"] or report["nativeExecutions"] or
            len(report["tileCentersXY"]) != 25 or
            set(report["modes"]) != {"nearest", "bilinear"}):
        raise ValueError("Unexpected validation state")
    baseline_raw = (ROOT / "riscontro-0-v489.json").read_bytes()
    if sha256(baseline_raw).hexdigest() != report["exactReplaySha256"]:
        raise ValueError("Physical baseline differs")
    baseline = json.loads(baseline_raw)
    pooled = {}
    for mode, shapes in report["modes"].items():
        pooled[mode] = {}
        for shape, patterns in shapes.items():
            pooled[mode][shape] = {pattern: item["pooled"] for pattern, item in patterns.items()}
            uniform = pooled[mode][shape]["sum"]
            old = baseline["modes"][mode]["allCompleteBlocks"][shape]["pooled"]
            if uniform != {"completeBlocks": old["blocks"], "diagonalMad": old["diagonalMad"],
                           "covarianceMad": old["reuseMad"],
                           "medianExpectedFactor": old["medianPredictedFactor"]}:
                raise ValueError("Uniform comparison differs")
            if any(item["completeBlocks"] != old["blocks"] for item in pooled[mode][shape].values()):
                raise ValueError("Contrast support differs")
    evidence = {"reconcilesWithoutClosing": "NOISE_FLUX/3",
                "replayFromPhysicalKIdentical": True,
                "exactPredecessorReplaySha256": report["exactReplaySha256"],
                "reportSha256": sha256(raw).hexdigest(),
                "regionsAccepted": len(report["tileCentersXY"]),
                "matchedSignedContrasts": pooled, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "NOISE_FLUX/3"]
    axis["additionalEvidenceV492"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V492", baseVersion=491,
                     parentSha256=knowledge_pin, incrementV492=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V492", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV492=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v492.json", data), ("rendiconto-v492.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
