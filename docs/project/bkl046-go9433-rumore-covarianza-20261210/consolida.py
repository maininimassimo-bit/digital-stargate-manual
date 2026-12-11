"""Reconcile the the physical resampling noise comparison in v487 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "0a4147aa03fb54594096a3f63f671363f65df75e"
ARCHIVE = ("BKL046-GO9433-A8-Ali-Dieci-Secondi-20261210.zip",
           "ce1ac022ce9c6fb3601bd1eb7561019b6eb3d11da942dc8dd198e1c7daf238d1")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-a8-ali-dieci-secondi-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v486.json")
    knowledge, knowledge_pin = previous("conoscenza-v486.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical results differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_GO9433_PHYSICAL_RESAMPLING_NOISE_V1" or
            report["scientificClosures"] or report["nativeExecutions"] or
            len(report["rows"]) != 25 or not report["regionsAccepted"]):
        raise ValueError("Resampling noise evidence differs")
    evidence = {"reportSha256": sha256(raw).hexdigest(),
                "reconcilesWithoutClosing": "NOISE_FLUX/3",
                "replayFromPhysicalKIdentical": True,
                "regionsAccepted": report["regionsAccepted"],
                "independentPhysicalExposures": 2,
                "summary": report["summary"], "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "NOISE_FLUX/3"]
    axis["additionalEvidenceV487"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V487", baseVersion=486,
                     parentSha256=knowledge_pin, incrementV487=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V487", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV487=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v487.json", data), ("rendiconto-v487.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
