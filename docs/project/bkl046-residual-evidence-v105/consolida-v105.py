"""Append verified sparse-calibration evidence to the BKL-046 ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

ANCHORS = {
    "rendiconto-v104.json": "ae7fbe7f49f2c9d20ab9f5e90869eedfe57a2871b1039c996f475b4a77a78572",
    "conoscenza-v104.json": "55e6fec7e5c5509d5bdf9fc404b6472c59e4278620644b228d4c0fb42aca67ee",
}
IGAPS = "8aaa0f1a7ab615c64fcf8ef78b68fbb8c424ac52ca02705d99ac64407d165520"
COVERAGE = {"criteria": 14521, "ownerCriteriaOpen": 19, "requirements": 4920,
            "scientificAxesOpen": 25, "scientificClosures": 0, "scientificFamiliesOpen": 7}
AXIS = "NOISE_FLUX/3"


def sha(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def write(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes() == raw


def main(current, prior, h_previous, review):
    for path in (prior / "BKL046-rendiconto-v104.zip", h_previous):
        with ZipFile(path) as archive:
            for name, pin in ANCHORS.items():
                assert sha(archive.read(name)) == pin
    loaded = {}
    for name, pin in ANCHORS.items():
        raw = (prior / name).read_bytes()
        assert sha(raw) == pin
        loaded[name] = json.loads(raw)
    ledger = loaded["rendiconto-v104.json"]
    previous = loaded["conoscenza-v104.json"]
    assert ledger["knowledgeSha256"] == ANCHORS["conoscenza-v104.json"]
    assert ledger["coverage"] == COVERAGE and not ledger["finalKnowledgeAccepted"]
    assert not ledger["completeGithubTransferVerified"]
    assert len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"])
    assert len(ledger["ownerCriteria"]) == 19
    assert all(row["status"] == "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
    capsule = (review / "launcher-subject.json").read_bytes()
    assert sha(capsule) == IGAPS and json.loads(capsule)["windowProfile"]["nativeQualificationCompleted"] is False
    summary_raw = (current / "riepilogo.json").read_bytes()
    summary = json.loads(summary_raw)
    assert summary["axis"] == AXIS and summary["scientificClosure"] is False
    assert sha((current / "protocollo.json").read_bytes()) == summary["protocolSha256"]
    subset = [row for row in summary["rows"] if row["aperture"] == 7 and row["budget"] == 4]
    assert sorted(row["scored"] for row in subset) == [25, 30, 211]
    evidence = {"protocolSha256": summary["protocolSha256"], "summarySha256": sha(summary_raw),
                "detailsSha256": sha((current / "riscontro.json").read_bytes()),
                "completedNativeRuns": 0, "scienceClosures": 0}
    transition = {"subjectSha256": IGAPS, "scope": "IGAPS complete launcher",
                  "qualification": "WINFORMS_AND_R4_REPLICA_ONLY",
                  "required": ["Authenticate independent ARB and RQ decisions for the exact subject.",
                               "Obtain operating authorization and canonical R4 admission.",
                               "Observe PixInsight on the same original process and verify native results."],
                  "scienceClosure": False}
    addendum = {"schema": "BKL046_KNOWLEDGE_ADDENDUM_V105",
                "parentSha256": ANCHORS["conoscenza-v104.json"],
                "baseVersion": previous["baseVersion"], "baseDeliverySha256": previous["baseDeliverySha256"],
                "axis": AXIS, "evidence": evidence, "fourLocalTiles7x7": subset, "nativeTransition": transition,
                "limitation": "Retrospective three-field result, without Gaia masking or application-image acceptance.",
                "scientificClosures": 0, "finalKnowledgeAccepted": False}
    raw = encode(addendum)
    axes = [dict(row, additionalEvidenceV105=evidence,
                 nextScientificStepV105="Freeze a prospective field-level validation with common source masking and untouched target fields.")
            if row["id"] == AXIS else row for row in ledger["axes"]]
    assert sum("additionalEvidenceV105" in row for row in axes) == 1
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V105_ADDENDUM",
                  previousLedgerSha256=ANCHORS["rendiconto-v104.json"],
                  knowledgeSha256=sha(raw), axes=axes)
    write(current / "conoscenza-v105.json", raw)
    write(current / "rendiconto-v105.json", encode(ledger))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
