"""Reconcile the qualified IGAPS v7 release readback candidate in v500 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "32d6eb9afa9e358a1a6c2e4404573963dcac67ce"
ARCHIVE = ("BKL046-M20-MUSE-LVM-Centratura-20261210.zip",
           "ea855b95aa7045fe09fc1a8fc9eec0b638deb6da85bbe42dbdc1f98943d5f28b")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-m20-muse-lvm-centratura-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v499.json")
    knowledge, knowledge_pin = previous("conoscenza-v499.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro.json").read_bytes()
    report = json.loads(raw)
    fixture_raw = (ROOT / "riscontro-registro.json").read_bytes()
    canonical = json.loads(fixture_raw)
    if (report["schema"] != "BKL046_IGAPS_V7_CANDIDATE_RELEASE_READBACK_V1" or
            report["identicalBuilds"] != 2 or report["pinnedMembers"] != 57 or
            report["subjectSha256"] != "6907e92810b69e55e7306e6ea8a854054600da480ef4d733a33e4a7efe718921" or
            report["archiveSha256"] != sha256((ROOT / "candidata-igaps-v7.zip").read_bytes()).hexdigest() or
            report["fixture"]["explicitReleaseRetries"] or not canonical["qualifiedFixture"] or
            canonical["realCoordinatorTouched"] or canonical["nativeExecutions"] or
            report["independentReviewCompleted"] or report["admissionRequested"] or report["nativeExecutions"]):
        raise ValueError("Unexpected IGAPS v7 candidate state")
    evidence = {"reconcilesWithoutClosing": "NOISE_FLUX/3",
                "reportSha256": sha256(raw).hexdigest(),
                "canonicalFixtureSha256": sha256(fixture_raw).hexdigest(),
                "candidate": report, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "NOISE_FLUX/3"]
    axis["additionalEvidenceV500"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V500", baseVersion=499,
                     parentSha256=knowledge_pin, incrementV500=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V500", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV500=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v500.json", data), ("rendiconto-v500.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
