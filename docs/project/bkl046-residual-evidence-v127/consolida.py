"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-47Tuc-centri-appaiati-v1.zip"
base_name = "BKL046-WFC3-47Tuc-Gaia-centri-v1.zip"
previous_archive = "f6db78ab537ffb823fe6b76a66f95081e8c7d0cd98ddd34ea3cfa245bbb19420"
previous_knowledge = "a63d62c6ba9e81ccb1109b4704c00acedcd72aeac3576028cb1d673512ad2290"
previous_ledger = "7afd2da437ad1979414ded305a545d7244eedbed9528e0e28fcf4c36afdf7de6"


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
        assert digest(archive.read("conoscenza-v126.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v126.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v126.json").read_bytes()
ledger_raw = (previous / "rendiconto-v126.json").read_bytes()
assert digest(knowledge_raw) == previous_knowledge and digest(ledger_raw) == previous_ledger
base, ledger = json.loads(knowledge_raw), json.loads(ledger_raw)
assert all(axis["open"] for axis in ledger["axes"]) and len(ledger["axes"]) == 25
assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0

raw = (root / "riepilogo.json").read_bytes()
assert raw == (root / "replay" / "riepilogo.json").read_bytes()
report = json.loads(raw)
protocol_raw = (root / "protocollo.json").read_bytes()
assert digest(protocol_raw) == report["protocolSha256"]
assert len(report["byChip"]) == 2 and sum(x["pairs"] for x in report["byChip"]) == 424
assert report["nativeExecutions"] == report["scientificClosures"] == 0
assert not report["independentAstrometricTruth"]
verified = json.loads((root / "verifica.json").read_bytes())
assert verified["reportSha256"] == digest(raw)
assert verified["byteIdenticalReplay"] and verified["allMatchedVectorsVerified"]
assert sum(x["overQuarter"] for x in verified["tailByChip"]) == 33
assert sum(x["overQuarterWithSameNativeIntegerPeak"] for x in verified["tailByChip"]) == 0

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v127.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V127",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  exposures=2, pairedSources=424, overQuarterPixel=33, scope="same pointing", scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV127"] = report_sha
        row["nextScientificStepV127"] = ("Run the same-source comparison on an independent dither and test peak ambiguity, "
                                         "then estimate phase error with a separate astrometric uncertainty budget.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V127_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v127.json", ledger)
members = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
           "conoscenza-v127.json", "rendiconto-v127.json", "verifica.py", "verifica.json")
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
