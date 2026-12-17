"""Reconcile the Gaia ACS/WFC F606W comparison in v482 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "733cee62c160f7caf25ab9374e09428670d28fd9"
ARCHIVE = ("BKL046-GO9433-A8-Gaia-20261210.zip",
           "2719128764cdd7cf5cffecfbdbde176b31c832ee45acc0972a8945982d8ebff3")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-a8-gaia-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v481.json")
    knowledge, knowledge_pin = previous("conoscenza-v481.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical results differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_A8_GAIA_F606W_FLUX_CHECK_V1" or
            report["scientificClosures"] or report["longExposureLinearityValidated"] or len(report["rows"]) != 3):
        raise ValueError("Gaia F606W evidence differs")
    if sha256((ROOT / "gaia-f606w.csv").read_bytes()).hexdigest() != report["gaiaCsvSha256"]:
        raise ValueError("Gaia response differs")
    comparisons = [{"ordinals": row["ordinals"], "status": row["status"],
                    "ratios": {key: value["hstToGaiaRatio"] for key,value in row.get("apertures",{}).items()}}
                   for row in report["rows"]]
    evidence = {"reportSha256": sha256(raw).hexdigest(),
                "reconcilesWithoutClosing": "SATURATION_BLEND/1",
                "replayFromPhysicalKIdentical": True,
                "catalogueF606WComparisons": comparisons,
                "longExposureLinearityValidated": False, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "SATURATION_BLEND/1"]
    axis["additionalEvidenceV482"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V482", baseVersion=481,
                     parentSha256=knowledge_pin, incrementV482=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V482", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV482=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v482.json", data), ("rendiconto-v482.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
