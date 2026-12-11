"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import sha256
import json
from pathlib import Path
from collections import Counter
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-Stephan-Gaia-centri-v1.zip"
base_name = "BKL046-WFC3-ali-errore-spaziale-v1.zip"
previous_archive = "e66f19a691d8abd6985dccb4e1eda77e8e12e3bbfeb64bc4d72b832ea83e7b6e"
previous_knowledge = "c36d463110e8533dfe80f15dbbd373bb13300d4a8558cdf246f85666cacfdd72"
previous_ledger = "5c981b5e2899f8070315e7cdba3f5967fe5a1f1e7841bb9cc18e0975c2c7dcc1"


def digest(raw):
    return sha256(raw).hexdigest()


def write(name, data):
    raw = (json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    with (root / name).open("xb") as file:
        file.write(raw)
    assert (root / name).read_bytes() == raw
    return digest(raw)


for path in (previous / base_name, mirror / base_name):
    assert digest(path.read_bytes()) == previous_archive
    with ZipFile(path) as archive:
        assert digest(archive.read("conoscenza-v124.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v124.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v124.json").read_bytes()
ledger_raw = (previous / "rendiconto-v124.json").read_bytes()
assert digest(knowledge_raw) == previous_knowledge and digest(ledger_raw) == previous_ledger
base, ledger = json.loads(knowledge_raw), json.loads(ledger_raw)
assert all(axis["open"] for axis in ledger["axes"]) and len(ledger["axes"]) == 25
assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0

raw = (root / "riepilogo.json").read_bytes()
assert raw == (root / "replay" / "riepilogo.json").read_bytes()
report = json.loads(raw)
protocol_raw = (root / "protocollo.json").read_bytes()
assert digest(protocol_raw) == report["protocolSha256"]
assert len(report["fields"]) == 6 and len({(x["observation"], x["chip"]) for x in report["fields"]}) == 6
assert report["nativeExecutions"] == report["scientificClosures"] == 0
assert not report["absoluteAstrometryCertified"]
observed = {"MEASURED": 39, "DQ_OR_ERR_CORE": 35, "GAIA_QUALITY": 27, "HIGH_PEAK": 5, "EDGE": 2}
counts = Counter()
roles = {}
for cell in report["fields"]:
    counts.update(row["state"] for row in cell["rows"])
    assert dict(Counter(row["state"] for row in cell["rows"])) == cell["counts"]
    for row in cell["rows"]:
        role = ("training", "holdout")[sha256(row["sourceId"].encode()).digest()[0] % 2]
        assert roles.setdefault(row["sourceId"], role) == row["role"] == role
        assert "heldout" not in row
    valid = Counter(row["role"] for row in cell["rows"] if row["state"] == "MEASURED")
    assert cell["result"]["training"] == valid["training"] < 8
    assert cell["result"]["holdout"] == valid["holdout"]
    assert cell["result"]["state"] == "INSUFFICIENT_COUNTS" and "metrics" not in cell["result"]
assert counts == observed and sum(counts.values()) == 108

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v125.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V125",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  exposures=3, chipExposureCells=6, measuredCenterOccurrences=39, cellsEvaluated=0, scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV125"] = report_sha
        row["nextScientificStepV125"] = ("Repeat the frozen Gaia anchor and held-out center check on a denser WFC3 field, "
                                         "then include Gaia and detector measurement uncertainty before phase scoring.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V125_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v125.json", ledger)
members = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
           "conoscenza-v125.json", "rendiconto-v125.json")
files = {name: (root / name).read_bytes() for name in members}
path = root / output
with ZipFile(path, "x", ZIP_DEFLATED) as archive:
    for name, data in files.items():
        archive.writestr(name, data)
raw_archive = path.read_bytes()
with (mirror / output).open("xb") as file:
    file.write(raw_archive)
assert (mirror / output).read_bytes() == raw_archive
for path in (path, mirror / output):
    with ZipFile(path) as archive:
        assert archive.namelist() == list(files)
        assert all(archive.read(name) == data for name, data in files.items())
verified = dict(reportSha256=report_sha, archiveSha256=digest(raw_archive), files=len(files),
                HReadback=True, KHostedVolumeReadback=True, byteIdenticalReplay=True, scientificClosures=0)
write("custodia.json", verified)
print(json.dumps(verified))
