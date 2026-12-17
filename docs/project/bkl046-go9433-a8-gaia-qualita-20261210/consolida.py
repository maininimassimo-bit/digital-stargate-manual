"""Reconcile the Gaia photometric quality in v484 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "eec33fd84ac99a7e8c686c68deac869c5493d4c9"
ARCHIVE = ("BKL046-GO9433-A8-CTE-20261210.zip",
           "7267c813ed2c22016d63b988739b22c2efdd25854ae33c0c51130836cb11e82b")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-a8-cte-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v483.json")
    knowledge, knowledge_pin = previous("conoscenza-v483.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro.json").read_bytes()
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_A8_GAIA_PHOTOMETRIC_QUALITY_V1" or
            report["scientificClosures"] or report["longExposureLinearityValidated"] or
            report["catalogueFluxCorrectionEstablished"] or report["epochVariabilityEstablished"] or
            len(report["rows"]) != 3):
        raise ValueError("Gaia quality evidence differs")
    if sha256((ROOT / "gaia-qualita.csv").read_bytes()).hexdigest() != report["gaiaCsvSha256"]:
        raise ValueError("Gaia response differs")
    comparison = [{"ordinals": row["ordinals"],"transitFractions": row["transitFractions"],
                   "flcToGaiaRatio": row["flcToGaiaRatio"]} for row in report["rows"]]
    evidence = {"reportSha256": sha256(raw).hexdigest(),
                "reconcilesWithoutClosing": "SATURATION_BLEND/1",
                "qualityAndA8FluxComparison": comparison,
                "catalogueFluxCorrectionEstablished": False,
                "longExposureLinearityValidated": False, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "SATURATION_BLEND/1"]
    axis["additionalEvidenceV484"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V484", baseVersion=483,
                     parentSha256=knowledge_pin, incrementV484=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V484", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV484=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v484.json", data), ("rendiconto-v484.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
