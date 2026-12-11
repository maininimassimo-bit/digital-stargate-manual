"""Reconcile the read-only IGAPS receipt verifier qualification in v494 without changing scientific acceptance."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
PARENT = "6cb6c16b42d96bd3ce4a7d0c95cb581041aefb23"
ARCHIVE = ("BKL046-IGAPS-v6-Preflight-Canonico-20261210.zip",
           "0168337eeb28ea394a8be43f898fa2d16a183020efbb27ba3965eef12240073e")
HELPER = ROOT.parent / "BKL046-Rendiconto-v392-Controlli-Indipendenti-M20-20261209/consolida.py"


def main():
    if sha256(HELPER.read_bytes()).hexdigest() != "0053c0956fc48e7d1c4d4d19e5ca0c081186616ec72059dc865c8e14faa4c95b":
        raise ValueError("Frozen publisher readback verifier changed")
    api = runpy.run_path(str(HELPER))

    def previous(leaf):
        remote = f"docs/project/bkl046-igaps-v6-preflight-canonico-20261210/finali/{leaf}"
        _, raw, provenance = api["fetch"]((PARENT, remote, ARCHIVE, leaf))
        return json.loads(raw), provenance["sha256"]

    ledger, ledger_pin = previous("rendiconto-v493.json")
    knowledge, knowledge_pin = previous("conoscenza-v493.json")
    if (ledger["knowledgeSha256"] != knowledge_pin or ledger["scientificClosuresAdded"] or
            knowledge["scientificClosures"] or len(ledger["axes"]) != 25 or
            not all(axis["open"] for axis in ledger["axes"]) or knowledge["finalKnowledgeAccepted"] or
            ledger["completeGithubTransferVerified"]):
        raise ValueError("Unexpected parent acceptance state")
    raw = (ROOT / "riscontro-0.json").read_bytes()
    if raw != (ROOT / "riscontro-1.json").read_bytes():
        raise ValueError("Receipt fixture results differ")
    report = json.loads(raw)
    if (report["schema"] != "BKL046_IGAPS_V6_RECEIPT_PREFLIGHT_FIXTURE_V1" or
            report["subjectSha256"] != "f5c1f361c236f0af355dae5bf4d401cb35ca4623ba31752b5c407e1cd29a6766" or
            not report["validTestReceiptsAccepted"] or
            set(report["refused"]) != {"different-trust-root", "different-arb-signature",
                                      "wrong-kit", "expired", "missing-rq"} or
            any(report[key] for key in ("supervisorPrivateKeyReadByVerifier", "enrollmentConsumed",
                                        "admissionRequested", "pixInsightStarted", "scientificClosures"))):
        raise ValueError("Unexpected fixture state")
    evidence = {"reconcilesWithoutClosing": "NOISE_FLUX/3",
                "duplicateFixtureReadbackIdentical": True,
                "reportSha256": sha256(raw).hexdigest(),
                "preflightFixture": report, "operationalReceiptsVerified": False,
                "nativeExecutions": 0}
    axis, = [axis for axis in ledger["axes"] if axis["id"] == "NOISE_FLUX/3"]
    axis["additionalEvidenceV494"] = evidence
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V494", baseVersion=493,
                     parentSha256=knowledge_pin, incrementV494=evidence)
    data = api["encode"](knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V494", previousLedgerSha256=ledger_pin,
                  knowledgeSha256=sha256(data).hexdigest(), reconciliationV494=evidence)
    out = ROOT / "finali"
    out.mkdir()
    for leaf, content in (("conoscenza-v494.json", data), ("rendiconto-v494.json", api["encode"](ledger))):
        with (out / leaf).open("xb") as file:
            file.write(content)


if __name__ == "__main__":
    main()
