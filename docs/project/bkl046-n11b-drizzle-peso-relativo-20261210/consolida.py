"""Reconcile the relative exposure weighting on ACS N11B in v503 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "9403ef937cd3734f8c29786c15aff16026cce52c"
ARCHIVE = ("BKL046-IGAPS-v7-Verifica-Revisioni-20261210.zip",
           "af200e41ad8398287ab4505abc730e73f3ccdf6fb99d91a70782dd59d381acdd")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-igaps-v7-verifica-revisioni-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v502.json")
    knowledge, knowledge_pin = previous("conoscenza-v502.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Physical results differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_N11B_DRIZZLE_RELATIVE_EXPOSURE_WEIGHTS_V1" or
            len(report["rows"]) != 96 or report["nativeExecutions"] or report["scientificClosures"] or
            set(report["summary"]) != {"equalOnErrSupport", "inverseVariance"}):
        raise ValueError("Unexpected N11B weight comparison state")
    evidence = {"reconcilesWithoutClosing": "CFA_DITHER_DRIZZLE/3",
                "reportSha256": sha256(raw).hexdigest(),
                "exactBaselineSha256": report["exactBaselineSha256"],
                "duplicatePhysicalReadbackIdentical": True,
                "weightSensitivity": report["summary"], "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "CFA_DITHER_DRIZZLE/3"]
    axis["additionalEvidenceV503"] = evidence
    noise_axis, = [item for item in ledger["axes"] if item["id"] == "NOISE_FLUX/3"]
    noise_axis["nextScientificStepV503"] = (
        "Obtain independent ARB and RQ Ed25519 receipts for IGAPS v7 subject "
        "6907e92810b69e55e7306e6ea8a854054600da480ef4d733a33e4a7efe718921, then verify "
        "deployment and signed enrollment before canonical R4 admission."
    )
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V503", baseVersion=502,
                     parentSha256=knowledge_pin, incrementV503=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V503", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV503=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v503.json", data), ("rendiconto-v503.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
