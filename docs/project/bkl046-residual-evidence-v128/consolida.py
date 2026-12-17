"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import sha256
import json
from math import hypot
from statistics import median
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-47Tuc-finestre-fisse-v1.zip"
base_name = "BKL046-WFC3-47Tuc-centri-appaiati-v1.zip"
previous_archive = "6081cfaf5e588bdcb9a58264b58fa4a198940132f06725bda6bbfad0f2f524f5"
previous_knowledge = "04bb52ba5e05cf4e9685375bbdeb7153c232ba4b674cbb37cccebd60335dd36e"
previous_ledger = "7cbda1a863d8b453ee6d63b58c2c0a3e888af7503f0bd9687020dc22118cda27"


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
        assert digest(archive.read("conoscenza-v127.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v127.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v127.json").read_bytes()
ledger_raw = (previous / "rendiconto-v127.json").read_bytes()
assert digest(knowledge_raw) == previous_knowledge and digest(ledger_raw) == previous_ledger
base, ledger = json.loads(knowledge_raw), json.loads(ledger_raw)
assert all(axis["open"] for axis in ledger["axes"]) and len(ledger["axes"]) == 25
assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0

raw = (root / "riepilogo.json").read_bytes()
assert raw == (root / "replay" / "riepilogo.json").read_bytes()
report = json.loads(raw)
protocol_raw = (root / "protocollo.json").read_bytes()
assert digest(protocol_raw) == report["protocolSha256"]
assert len(report["tables"]) == 4 and sum(x["requested"] for x in report["tables"]) == 848
assert report["nativeExecutions"] == report["scientificClosures"] == 0
assert report["samePointingOnly"] and not report["absoluteAstrometricTruth"]
known = {(1,5):(229,21,1), (2,5):(194,12,2), (1,7):(224,20,2), (2,7):(191,12,3)}
for cell in report["tables"]:
    good = [r for r in cell["rows"] if r["shortState"]==r["longState"]=="MEASURED"]
    assert len(cell["rows"]) == cell["requested"] == len({r["sourceId"] for r in cell["rows"]})
    assert len(good) == cell["admitted"]
    for metric,field in (("oldPaired","oldPairedVector"),("fixedPaired","pairedVector"),
                         ("oldGaia","oldGaiaVector"),("fixedGaia","gaiaVector")):
        v = sorted(hypot(*row[field]) for row in good)
        position = (len(v)-1)*.9
        idx = int(position)
        observed = cell[metric]
        assert observed["aboveQuarter"] == sum(x>.25 for x in v)
        assert abs(observed["median"]-median(v)) < 1e-12
        assert abs(observed["p90"]-(v[idx]+(position-idx)*(v[idx+1]-v[idx]))) < 1e-12
    assert (len(good),cell["oldPaired"]["aboveQuarter"],cell["fixedPaired"]["aboveQuarter"]) == known[cell["chip"],cell["size"]]

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2"}
report_sha = digest(raw)
knowledge = write("conoscenza-v128.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V128",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  exposures=2, pairedSources=424, fixedWindows=[5,7], scope="same pointing", scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV128"] = report_sha
        row["nextScientificStepV128"] = ("Run the same-source comparison on genuinely displaced WFC3 exposures, "
                                         "including centroid bias from a catalogue-centered window and validation on independent stars.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V128_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v128.json", ledger)
members = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
           "conoscenza-v128.json", "rendiconto-v128.json")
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
