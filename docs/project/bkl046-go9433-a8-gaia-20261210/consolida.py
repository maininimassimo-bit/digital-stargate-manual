"""Reconcile the the Gaia DR3 geometric matches in v481 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "d0ac746cf7e8bf4656a9f001c2829f993ad0fc9c"
ARCHIVE = ("BKL046-ACS-Controllo-STScI-40-400-20261210.zip",
           "190f0153ed3e041163172d6986315c8e8f4c80270b3f0b740e2a3b66924ad6ce")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-acs-controllo-stsci-40-400-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v480.json")
    knowledge, knowledge_pin = previous("conoscenza-v480.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro.json").read_bytes()
    coords = (ROOT / "coordinate-0.json").read_bytes()
    if coords != (ROOT / "coordinate-1.json").read_bytes():
        raise ValueError("Physical positions differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_A8_GAIA_DR3_GEOMETRIC_MATCH_V1" or
            report["scientificClosures"] or report["photometricMatchValidated"] or len(report["rows"]) != 3):
        raise ValueError("Gaia geometric evidence differs")
    if sha256((ROOT / "gaia-dr3.csv").read_bytes()).hexdigest() != report["gaiaCsvSha256"]:
        raise ValueError("Gaia response differs")
    controls = [{"ordinals": row["ordinals"], "uniqueGeometricCandidate": row["uniqueGeometricCandidate"]}
                for row in report["rows"]]
    evidence = {"reportSha256": sha256(raw).hexdigest(),
                "reconcilesWithoutClosing": "SATURATION_BLEND/1",
                "positionsFromPhysicalKIdentical": True,
                "catalogueGeometricMatches": controls,
                "photometricMatchValidated": False, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "SATURATION_BLEND/1"]
    axis["additionalEvidenceV481"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V481", baseVersion=480,
                     parentSha256=knowledge_pin, incrementV481=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V481", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV481=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v481.json", data), ("rendiconto-v481.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
