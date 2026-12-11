"""Reconcile the IGAPS v7 review intake fixture in v502 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "0515b247becc29adbd9fe84fbf095740f91a189a"
ARCHIVE = ("BKL046-IGAPS-v7-Collaudo-Integrato-20261210.zip",
           "487e76e962f2ae7ad697696cd39bf663a8a49bd50f4f4d7e973fc935057bbab0")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-igaps-v7-collaudo-integrato-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v501.json")
    knowledge, knowledge_pin = previous("conoscenza-v501.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Review intake fixture differs between runs")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_IGAPS_V7_REVIEW_INTAKE_FIXTURE_V1" or
            report["subjectSha256"] != "6907e92810b69e55e7306e6ea8a854054600da480ef4d733a33e4a7efe718921" or
            report["acceptedTestStages"] != ["ARB_VERIFIED_RQ_PENDING", "ARB_AND_RQ_VERIFIED"] or
            not report["commandLineVerified"] or
            set(report["refused"]) != {"different-trust-root", "old-v6-subject", "unlinked-rq",
                                       "foreign-rq-signature", "reused-role-key", "missing-rq"} or
            report["productionReviewsVerified"] or report["admissionRequested"] or
            report["nativeExecutions"] or report["scientificClosures"]):
        raise ValueError("Unexpected IGAPS v7 review intake state")
    evidence = {"reconcilesWithoutClosing": "NOISE_FLUX/3",
                "reportSha256": sha256(raw).hexdigest(),
                "identicalFixtureRuns": 2, "stagedReviewFixture": report,
                "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "NOISE_FLUX/3"]
    axis["additionalEvidenceV502"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V502", baseVersion=501,
                     parentSha256=knowledge_pin, incrementV502=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V502", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV502=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v502.json", data), ("rendiconto-v502.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
