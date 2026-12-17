"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-47Tuc-Gaia-centri-v1.zip"
base_name = "BKL046-WFC3-Stephan-Gaia-centri-v1.zip"
previous_archive = "dbb2b2909b02906c81227034a5a22294091f4da65e2db3b41a03a81f300b930a"
previous_knowledge = "49e215dca10666f8d4a8b7b471df287d905a1111708140b1bcf2d0db17618b00"
previous_ledger = "b84643f8deeafdadc81d6c96fee8fe76fffb5b39b2d7cc5c034a3d65e291951a"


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
        assert digest(archive.read("conoscenza-v125.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v125.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v125.json").read_bytes()
ledger_raw = (previous / "rendiconto-v125.json").read_bytes()
assert digest(knowledge_raw) == previous_knowledge and digest(ledger_raw) == previous_ledger
base, ledger = json.loads(knowledge_raw), json.loads(ledger_raw)
assert all(axis["open"] for axis in ledger["axes"]) and len(ledger["axes"]) == 25
assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0

raw = (root / "riepilogo.json").read_bytes()
assert raw == (root / "replay" / "riepilogo.json").read_bytes()
report = json.loads(raw)
protocol_raw = (root / "protocollo.json").read_bytes()
protocol = json.loads(protocol_raw)
assert digest(protocol_raw) == report["protocolSha256"]
assert digest((root / "gaia-dr3.csv").read_bytes()) == protocol["catalog"]
assert digest((root / "query.adql").read_bytes()) == protocol["querySha256"]
assert len(report["fields"]) == 4
assert report["nativeExecutions"] == report["scientificClosures"] == 0
assert not report["absoluteAstrometryCertified"]
verified = json.loads((root / "verifica.json").read_bytes())
assert verified["reportSha256"] == digest(raw)
assert verified["evaluatedCells"] == 4 and verified["byteIdenticalReplay"]
assert verified["independentOfTrainingBySource"] and verified["scientificClosures"] == 0
assert sum(cell["result"]["holdout"] for cell in report["fields"]) == 1048
assert sum(row["common"] for row in verified["pairedOnSameSource"].values()) == 424

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v126.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V126",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  exposures=2, chipExposureCells=4, heldOutOccurrences=1048, pairedSources=424, cellsEvaluated=4, scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV126"] = report_sha
        row["nextScientificStepV126"] = ("Quantify centroid and Gaia uncertainty on the same held-out sources, "
                                         "then test phase decisions with abstention and an independent pointing.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V126_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v126.json", ledger)
members = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
           "conoscenza-v126.json", "rendiconto-v126.json", "query.adql", "gaia-dr3.csv", "acquisisci.py", "verifica.py", "verifica.json")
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
