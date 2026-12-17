"""Reconcile the additional physical 340s registration and noise controls in v489 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "05911fb0bf648ed2f7dea6e2ede311319d71638d"
ARCHIVE = ("BKL046-GO9433-Rumore-Geometrie-20261210.zip",
           "fa8b710f292490e37ddf3bb26eb7155ff1b2c680dd581f374ed4c0b752f485fd")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-go9433-rumore-geometrie-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v488.json")
    knowledge, knowledge_pin = previous("conoscenza-v488.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    reports = {}
    for trial, stem in ((500, "riscontro"), (850, "riscontro-850")):
        raw = (ROOT / f"{stem}-0.json").read_bytes()
        if raw != (ROOT / f"{stem}-1.json").read_bytes():
            raise ValueError(f"Physical results differ for {trial}px")
        report = json.loads(raw)
        if (report["schema"] != "BKL046_GO9433_PHYSICAL_RESAMPLING_340S_V1" or
                report["scientificClosures"] or report["nativeExecutions"] or
                len(report["registrations"]) != 2 or
                report["status"] not in {"registration-refused", "coverage-refused", "diagnostic-counts"}):
            raise ValueError("Unexpected validation state")
        reports[str(trial)] = {"reportSha256": sha256(raw).hexdigest(),
                               "status": report["status"],
                               "registrations": [{key: value for key, value in row.items()
                                                   if key != "controls"} for row in report["registrations"]],
                               "regionsAccepted": report.get("regionsAccepted", 0),
                               "pooled": {
                                   mode: {sample: {shape: item["pooled"] for shape, item in shapes.items()}
                                          for sample, shapes in results.items()}
                                   for mode, results in report.get("modes", {}).items()}}
    if reports["500"]["status"] != "registration-refused":
        raise ValueError("Original refusal changed")
    evidence = {"reconcilesWithoutClosing": "NOISE_FLUX/3",
                "replayFromPhysicalKIdentical": True,
                "physicalExposures": ["j6mf01b1q", "j6mf95l4q"],
                "sharedReference": "j6mfa8v8q",
                "reportsByRegistrationRadiusPx": reports, "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "NOISE_FLUX/3"]
    axis["additionalEvidenceV489"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V489", baseVersion=488,
                     parentSha256=knowledge_pin, incrementV489=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V489", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV489=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v489.json", data), ("rendiconto-v489.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
