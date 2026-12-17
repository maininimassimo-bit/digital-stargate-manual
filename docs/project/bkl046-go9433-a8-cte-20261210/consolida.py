"""Reconcile the A8 FLT/FLC comparison in v483 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "390c268415f64bc4770d3ebb29833a77c1dca952"
ARCHIVE = ("BKL046-GO9433-A8-Gaia-F606W-20261210.zip",
           "ea2583cd2c1a9893200184234ecf77bd830a47d5ea471cf69c9a7875d66d067b")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-a8-gaia-f606w-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v482.json")
    knowledge, knowledge_pin = previous("conoscenza-v482.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-centro-fisso-0.json").read_bytes()
    if raw != (ROOT / "riscontro-centro-fisso-1.json").read_bytes():
        raise ValueError("Physical results differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_A8_FLT_FLC_COMPARISON_V1" or
            report["scientificClosures"] or report["longExposureLinearityValidated"] or len(report["rows"]) != 4):
        raise ValueError("A8 FLC evidence differs")
    comparison = {str(row["ordinal"]): row["comparisons"].get("5") or row["fixedFltCenter"]["apertures"]["5"]
                  for row in report["rows"]}
    evidence = {"reportSha256": sha256(raw).hexdigest(),
                "reconcilesWithoutClosing": "SATURATION_BLEND/1",
                "replayFromPhysicalKIdentical": True,
                "sameCenterFltFlcComparisonAtFivePixels": comparison,
                "longExposureLinearityValidated": False, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "SATURATION_BLEND/1"]
    axis["additionalEvidenceV483"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V483", baseVersion=482,
                     parentSha256=knowledge_pin, incrementV483=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V483", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV483=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v483.json", data), ("rendiconto-v483.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
