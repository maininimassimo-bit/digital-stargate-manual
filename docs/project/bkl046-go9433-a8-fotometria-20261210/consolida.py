"""Reconcile the A8 photometry in v472 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "8e349d6b3a2c5006f329903ca71b5a6ef338eb1a"
ARCHIVE = ("BKL046-GO9433-A8-Registrazione-20261210.zip",
           "365ada83ca80cf9f0e885340ba6cabf26de11f50fd991204aa59261e5949267f")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-a8-astrometria-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v471.json")
    knowledge, knowledge_pin = previous("conoscenza-v471.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical replicas differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_A8_APERTURE_PHOTOMETRY_V1" or report["scientificClosures"] or
            not report["sameA8Peak1079And1152"] or report["fluxRecoveryValidated"] or
            {row["ordinal"] for row in report["rows"]} != {1071, 1079, 284, 1152} or
            not all(row["apertures"]["5"]["status"] == "measured" for row in report["rows"])):
        raise ValueError("A8 photometry differs")
    measurements = {str(row["ordinal"]): row["apertures"]["5"] for row in report["rows"]}
    evidence = {"reportSha256": sha256(raw).hexdigest(), "protocolSha256": report["protocolSha256"],
                "replayFromPhysicalKIdentical": True, "reconcilesWithoutClosing": "SATURATION_BLEND/1",
                "sameA8Peak1079And1152": True, "aperturesRadius5": measurements,
                "fluxRecoveryValidated": False, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "SATURATION_BLEND/1"]
    axis["additionalEvidenceV472"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V472", baseVersion=471,
                     parentSha256=knowledge_pin, incrementV472=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V472", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV472=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v472.json", data), ("rendiconto-v472.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
