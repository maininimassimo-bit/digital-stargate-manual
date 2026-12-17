"""Reconcile the integrated IGAPS v7 launcher fixture in v501 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "823bede9b06189da058b0c0927b7cce21af5c579"
ARCHIVE = ("BKL046-IGAPS-v7-Rilettura-Rilascio-20261210.zip",
           "c1c222aefb4b77a9465a2584d2ef08d4815e4bebee97aff359f881125478e251")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-igaps-v7-rilettura-rilascio-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v500.json")
    knowledge, knowledge_pin = previous("conoscenza-v500.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Integrated launcher fixture differs between runs")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_IGAPS_V7_LAUNCHER_FIXTURE_V1" or
            report["subjectSha256"] != "6907e92810b69e55e7306e6ea8a854054600da480ef4d733a33e4a7efe718921" or
            not report["distinctArchiveVolumes"] or
            report["liveAdmission"] or report["nativeExecutions"] or report["scientificClosures"]):
        raise ValueError("Unexpected IGAPS v7 fixture state")
    expected = ["admit", "archive", "finish", "release", "readback"]
    if {row["scenario"]: row["calls"] for row in report["results"]} != {
            "normal": expected, "lost-ack": expected, "missing-durable": expected,
            "numerical-rejection": ["admit", "rejection", "retained"]} or not all(
                row["replayRejected"] for row in report["results"]):
        raise ValueError("Unexpected integrated launcher transitions")
    evidence = {"reconcilesWithoutClosing": "NOISE_FLUX/3",
                "reportSha256": sha256(raw).hexdigest(),
                "identicalFixtureRuns": 2, "integratedFixture": report,
                "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "NOISE_FLUX/3"]
    axis["additionalEvidenceV501"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V501", baseVersion=500,
                     parentSha256=knowledge_pin, incrementV501=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V501", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV501=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v501.json", data), ("rendiconto-v501.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
