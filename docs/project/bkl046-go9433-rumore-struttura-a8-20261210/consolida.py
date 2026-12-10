"""Reconcile the independent A8 structure stratification in v491 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "f12a435f753becaa8ea3c615df96738db7dae3ca"
ARCHIVE = ("BKL046-GO9433-Rumore-Fondo-20261210.zip",
           "e087c65d53b6e4050a27d82805ad18b0243bd62f0f18ecbf53d4add799205a57")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-rumore-fondo-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v490.json")
    knowledge, knowledge_pin = previous("conoscenza-v490.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical results differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_PHYSICAL_RESAMPLING_A8_STRUCTURE_V1" or
            report["scientificClosures"] or report["nativeExecutions"] or
            len(report["tileCentersXY"]) != 25 or
            set(report["modes"]) != {"nearest", "bilinear"}):
        raise ValueError("Unexpected validation state")
    pooled = {mode: {indicator: {key: value for key, value in item.items() if key != "byTile"}
                     for indicator, item in indicators.items()}
              for mode, indicators in report["modes"].items()}
    evidence = {"reconcilesWithoutClosing": "NOISE_FLUX/3",
                "replayFromPhysicalKIdentical": True,
                "exactPredecessorReplaySha256": report["exactReplaySha256"],
                "reportSha256": sha256(raw).hexdigest(),
                "regionsAccepted": len(report["tileCentersXY"]),
                "independentA8Strata": pooled, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "NOISE_FLUX/3"]
    axis["additionalEvidenceV491"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V491", baseVersion=490,
                     parentSha256=knowledge_pin, incrementV491=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V491", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV491=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v491.json", data), ("rendiconto-v491.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
