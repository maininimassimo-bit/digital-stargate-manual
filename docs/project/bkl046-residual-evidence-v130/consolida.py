"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import file_digest, sha256
import json
from math import hypot
from statistics import median
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-47Tuc-WCS-offset-v1.zip"
base_name = "BKL046-WFC3-47Tuc-dither-Gaia-v1.zip"
previous_archive = "8349957553e69f9cb478268ea9eed8b98c26d2428bebd85371bfe73fb5e1ac2f"
previous_knowledge = "e54c06f650c1b6b719d49dbf42c3b33e000baa28728d0f47a5199431cea27d7f"
previous_ledger = "1a12c03383ead1dd583bb393ac1fe4103d63aaffced20b14db4611459b16010b"


def digest(raw):
    return sha256(raw).hexdigest()


def write(name, data):
    raw = (json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    with (root / name).open("xb") as file:
        file.write(raw)
    assert (root / name).read_bytes() == raw
    return digest(raw)


for path in (previous / base_name, mirror / base_name):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==previous_archive
    with ZipFile(path) as archive:
        assert digest(archive.read("conoscenza-v129.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v129.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v129.json").read_bytes()
ledger_raw = (previous / "rendiconto-v129.json").read_bytes()
assert digest(knowledge_raw) == previous_knowledge and digest(ledger_raw) == previous_ledger
base, ledger = json.loads(knowledge_raw), json.loads(ledger_raw)
assert all(axis["open"] for axis in ledger["axes"]) and len(ledger["axes"]) == 25
assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0

raw=(root/"riepilogo.json").read_bytes()
assert raw==(root/"replay"/"riepilogo.json").read_bytes()
report=json.loads(raw)
protocol_raw=(root/"protocollo.json").read_bytes()
assert digest(protocol_raw)==report["protocolSha256"]
verified=json.loads((root/"verifica.json").read_bytes())
assert verified["reportSha256"]==digest(raw) and verified["byteIdenticalReplay"]
assert not verified["upstreamGaiaOverlapKnown"] and len(verified["fitsHeaders"])==4
assert len(verified["comparison"])==6 and sum(row["state"]=="EVALUATED" for row in verified["comparison"])==2
assert all(row["matchedTranslation"]["fixed7"]["after"]["p90"]>row["matchedTranslation"]["fixed7"]["before"]["p90"]
           for row in verified["comparison"] if row["state"]=="EVALUATED")
assert report["scientificClosures"]==report["nativeExecutions"]==0

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v130.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V130",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  exposures=4, comparisonCells=6, evaluatedCells=2, upstreamGaiaOverlapKnown=False, scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV130"] = report_sha
        row["nextScientificStepV130"] = ("Compare an archive WCS variant with known independence or calibrate a separate reference, "
                                         "then repeat the matched centroid measurements on a different visit.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V130_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v130.json", ledger)
members = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
           "conoscenza-v130.json", "rendiconto-v130.json", "verifica.py", "verifica.json")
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
