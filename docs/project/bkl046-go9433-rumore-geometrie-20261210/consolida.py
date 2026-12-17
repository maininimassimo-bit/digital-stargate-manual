"""Reconcile the physical block geometry comparison in v488 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "61a41af2fcb64742ae3c510a657e2f40d065552b"
ARCHIVE = ("BKL046-GO9433-Rumore-Covarianza-20261210.zip",
           "e3e040920fec9b6daa61096cc1d8bab43ea6708671638412664ab11cf348f70a")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-rumore-covarianza-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v487.json")
    knowledge, knowledge_pin = previous("conoscenza-v487.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical results differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_PHYSICAL_RESAMPLING_GEOMETRIES_V1" or
            report["scientificClosures"] or report["nativeExecutions"] or
            len(report["tileCentersXY"]) != 25 or
            set(report["modes"]) != {"nearest", "bilinear"}):
        raise ValueError("Block geometry evidence differs")
    pooled = {mode: {sample: {shape: item["pooled"] for shape, item in shapes.items()}
                     for sample, shapes in results.items()}
              for mode, results in report["modes"].items()}
    evidence = {"reportSha256": sha256(raw).hexdigest(),
                "exactPredecessorReplaySha256": report["exactReplaySha256"],
                "reconcilesWithoutClosing": "NOISE_FLUX/3",
                "replayFromPhysicalKIdentical": True,
                "regionsAccepted": len(report["tileCentersXY"]),
                "independentPhysicalExposures": 2,
                "pooled": pooled, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "NOISE_FLUX/3"]
    axis["additionalEvidenceV488"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V488", baseVersion=487,
                     parentSha256=knowledge_pin, incrementV488=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V488", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV488=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v488.json", data), ("rendiconto-v488.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
