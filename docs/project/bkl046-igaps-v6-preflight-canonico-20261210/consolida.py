"""Reconcile the live canonical IGAPS loader verification in v493 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "9e98e501c40970ef8549ffa2a4d44fc07523a53d"
ARCHIVE = ("BKL046-GO9433-Rumore-Contrasti-20261210.zip",
           "b4774532e9e2c98e252c88782a0d3c3945799b16f1fa0137e657bad552fc93d5")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-rumore-contrasti-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v492.json")
    knowledge, knowledge_pin = previous("conoscenza-v492.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Canonical preflight results differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_IGAPS_V6_CANONICAL_LOADER_PREFLIGHT_V1" or
            report["subjectSha256"] != "f5c1f361c236f0af355dae5bf4d401cb35ca4623ba31752b5c407e1cd29a6766" or
            report["buildsVerified"] != 2 or report["pinnedMembers"] != 57 or
            not report["wrongSubjectRejected"] or
            any(report[key] for key in ("bootstrappedModules", "reviewAuthenticityVerified",
                                        "enrollmentConsumed", "admissionRequested",
                                        "pixInsightStarted", "scientificClosures"))):
        raise ValueError("Unexpected preflight state")
    evidence = {"reconcilesWithoutClosing": "NOISE_FLUX/3",
                "duplicateLiveReadbackIdentical": True,
                "reportSha256": sha256(raw).hexdigest(),
                "preflight": report, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "NOISE_FLUX/3"]
    axis["additionalEvidenceV493"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V493", baseVersion=492,
                     parentSha256=knowledge_pin, incrementV493=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V493", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV493=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v493.json", data), ("rendiconto-v493.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
