"""Append pair-level evidence while preserving the v109 milestone baseline."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parent
prior, prior_mirror, mirror = map(Path, sys.argv[1:])
OLD = "4de6159066d377a23faec924fb1c7abdf8cd1cf9aab3979754c78e215eea3ac5"
REPORT = "d2f54c5317bc5d7f861a0e7df7d08fa947de8bfd4578e52563f0fb9376ce1a80"


def pin(raw):
    return sha256(raw).hexdigest()


def encode(data):
    return (json.dumps(data, ensure_ascii=True, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def save(name,data):
    raw = encode(data)
    with (root / name).open("xb") as output:
        output.write(raw)
    assert (root / name).read_bytes() == raw
    return pin(raw)


plan = json.loads((root / "protocollo.json").read_bytes())
inputs = plan["inputs"]
for archive in (prior / prior_mirror.name, prior_mirror):
    content = archive.read_bytes()
    assert pin(content) == OLD
    with ZipFile(archive) as zipfile:
        assert all(pin(zipfile.read(name)) == digest for name,digest in inputs.items())
before = json.loads((prior / "conoscenza-v109.json").read_bytes())
ledger = json.loads((prior / "rendiconto-v109.json").read_bytes())
assert pin((prior / "conoscenza-v109.json").read_bytes()) == inputs["conoscenza-v109.json"]
assert pin((prior / "rendiconto-v109.json").read_bytes()) == inputs["rendiconto-v109.json"]
assert ledger["knowledgeSha256"] == inputs["conoscenza-v109.json"]
assert len(ledger["axes"]) == 25 and len(ledger["ownerCriteria"]) == 19
assert all(row["open"] for row in ledger["axes"])
assert not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"]
raw = (root / "riepilogo.json").read_bytes()
assert pin(raw) == REPORT and raw == (root / "replay" / "riepilogo.json").read_bytes()
report = json.loads(raw)
assert report["protocolSha256"] == pin((root / "protocollo.json").read_bytes())
assert report["overall"] == {"n":562,"within":{"1":390,"2":539,"3":559}}
assert not report["scientificClosure"] and not report["targetEpochRefit"] and report["newPairsObserved"] == 0
finding = dict(pairWeightedTwoSigma=report["pairWeightedCoverage"]["2"],
               trainingSensitivityTwoSigma=sorted({row["overall"]["within"]["2"]
                                                    for row in report["trainingSensitivity"]}),
               detector2=[row for row in report["exploratoryPairAndDetector"] if row["ccd"] == 2])
assert len(finding["detector2"]) == 4
assert all(row["medianSignedFractionalDifference"] < 0 for row in finding["detector2"])
saved = save("conoscenza-v110.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V110",
    parentSha256=inputs["conoscenza-v109.json"], baseVersion=before["baseVersion"],
    baseDeliverySha256=before["baseDeliverySha256"], axis="NOISE_FLUX/3", reportSha256=REPORT,
    findings=finding, scope="Descriptive pilot with four existing target pairs and no further training.",
    finalKnowledgeAccepted=False, scientificClosures=0))
axes = [dict(row,additionalEvidenceV110=REPORT,
             nextScientificStepV110="Freeze and evaluate a new pose-disjoint cohort with per-pair and signed CCD endpoints. Keep the exact native replay separate.")
        if row["id"] == "NOISE_FLUX/3" else row for row in ledger["axes"]]
assert sum("additionalEvidenceV110" in row for row in axes) == 1
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V110_ADDENDUM", axes=axes,
              previousLedgerSha256=inputs["rendiconto-v109.json"], knowledgeSha256=saved)
save("rendiconto-v110.json",ledger)
names = ("README.md","protocollo.json","analizza.py","riepilogo.json","replay/riepilogo.json",
         "prima-esecuzione/protocollo.json","prima-esecuzione/analizza.py",
         "prima-esecuzione/riepilogo.json","conoscenza-v110.json","rendiconto-v110.json","consolida.py")
files = {name:(root / name).read_bytes() for name in names}
local = root / mirror.name
with ZipFile(local,"x",ZIP_DEFLATED) as archive:
    for name, content in files.items():
        archive.writestr(name,content)
content = local.read_bytes()
with mirror.open("xb") as output:
    output.write(content)
assert mirror.read_bytes() == content
for target in (local,mirror):
    with ZipFile(target) as archive:
        assert archive.namelist() == list(files)
        assert all(archive.read(name) == raw for name,raw in files.items())
receipt = dict(sha256=pin(content), files=len(files), HReadback=True, KHostedVolumeReadback=True,
               scientificClosures=0, replayByteIdentical=True)
save("custodia.json", receipt)
print(json.dumps(receipt))
