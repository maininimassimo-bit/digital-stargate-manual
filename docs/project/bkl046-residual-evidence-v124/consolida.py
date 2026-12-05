"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-ali-errore-spaziale-v1.zip"
base_name = "BKL046-GRW70-PSF-ali-v1.zip"
previous_archive = "01b3414af61ee09fb537edc08079b095068cc425f003c97c36be0ae302e78fbb"
previous_knowledge = "50ac672531cc6e418da0bdbab8c0941d8f8b0bd0d5b28cd0151df225d051d338"
previous_ledger = "c927d75d8ab87583ef2e4f576e7b0962e3f5fbd6661183a2f5915d694ddcbb43"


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
        assert digest(archive.read("conoscenza-v123.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v123.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v123.json").read_bytes()
ledger_raw = (previous / "rendiconto-v123.json").read_bytes()
assert digest(knowledge_raw) == previous_knowledge and digest(ledger_raw) == previous_ledger
base, ledger = json.loads(knowledge_raw), json.loads(ledger_raw)
assert all(axis["open"] for axis in ledger["axes"]) and len(ledger["axes"]) == 25
assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0

raw = (root / "riepilogo.json").read_bytes()
assert raw == (root / "replay" / "riepilogo.json").read_bytes()
report = json.loads(raw)
protocol_raw = (root / "protocollo.json").read_bytes()
assert digest(protocol_raw) == report["protocolSha256"]
assert len(report["exposures"]) == 44 and report["pixels"] == 11604
assert report["nativeExecutions"] == report["scientificClosures"] == 0
for visit in report["visits"]:
    rows = [row for row in report["exposures"] if all(row[key] == visit[key]
            for key in ("target", "chip", "band", "visit"))]
    assert len(rows) == visit["exposures"]
    for role, metrics in visit["metrics"].items():
        for field, value in metrics.items():
            assert value == median(row["metrics"][role][field] for row in rows)
summary = report["byTargetChipBand"]
rows = [row for row in summary if row["band"] == "F606W"]
assert sum(x["standardVersusCircular"]["pixelL2"]["lower"] for x in rows) == 11
assert sum(x["standardVersusCircular"]["absIntegrated"]["lower"] for x in rows) == 2
assert sum(x["visits"] for x in rows) == 12

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v124.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V124",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  exposures=44, targets=2, pixels=11604, scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV124"] = report_sha
        row["nextScientificStepV124"] = ("Use both pixel and aperture flux endpoints when validating transfer "
                                         "to new fields, with independent registration and uncertainty.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V124_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v124.json", ledger)
members = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
           "conoscenza-v124.json", "rendiconto-v124.json")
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
