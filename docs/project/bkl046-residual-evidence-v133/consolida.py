"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import file_digest, sha256
import json
from statistics import median
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-47Tuc-centri-ERR-v1.zip"
base_name = "BKL046-WFC3-47Tuc-covarianza-Gaia-v1.zip"
previous_archive = "f9d3198da7bc79e91a0b7820460c638383a1fa92b426ac60c912830f1f7e7fa8"
previous_knowledge = "bc76bbdd946a16c312cdd1162068e4b74a80d1d9a7b91703da7e001f3ec50def"
previous_ledger = "d955fa10351d2aad7599850c1257ac28cc79805e737a51e8a27160deb0ada47f"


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
        assert digest(archive.read("conoscenza-v132.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v132.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v132.json").read_bytes()
ledger_raw = (previous / "rendiconto-v132.json").read_bytes()
assert digest(knowledge_raw) == previous_knowledge and digest(ledger_raw) == previous_ledger
base, ledger = json.loads(knowledge_raw), json.loads(ledger_raw)
assert all(axis["open"] for axis in ledger["axes"]) and len(ledger["axes"]) == 25
assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0

raw=(root/"riepilogo.json").read_bytes()
assert raw==(root/"replay"/"riepilogo.json").read_bytes()
report=json.loads(raw)
protocol_raw=(root/"protocollo.json").read_bytes()
protocol=json.loads(protocol_raw)
assert digest(protocol_raw)==report["protocolSha256"]
assert report["conditionalNoiseSensitivityOnly"] and report["scientificClosures"]==report["nativeExecutions"]==0
assert report["realizations"]==protocol["replicates"]==256
assert sum(cell["pairs"] for cell in report["byChip"])==424

def check(cell,mode):
    rows=cell["rows"]
    assert cell["pairs"]==len(rows)==len({r["sourceId"] for r in rows})
    for row in rows:
        assert 128<=row[mode]["valid"]<=256
        assert all(0<=value<=256 for value in row["reselectedPeakChanges"])
        assert 0<=row[mode]["exceedObserved"]<=row[mode]["valid"]
        assert 0<=row[mode]["aboveQuarter"]<=row[mode]["valid"]
    large=[row for row in rows if row["observed"]>.25]
    expected=dict(eligible=len(rows),medianPredictiveP90=median(r[mode]["p90"] for r in rows),
        observedInsideOwnP90=sum(r["observed"]<=r[mode]["p90"] for r in rows),
        observedLarge=len(large),observedLargeInsideOwnP90=sum(r["observed"]<=r[mode]["p90"] for r in large))
    assert expected==cell["statistics"][mode]
    return expected

fixed=[check(cell,"fixed") for cell in report["byChip"]]
selected=[check(cell,"reselected") for cell in report["byChip"]]
assert sum(x["observedLarge"] for x in fixed)==33
assert sum(x["observedLargeInsideOwnP90"] for x in fixed)==0
assert sum(x["observedLargeInsideOwnP90"] for x in selected)==19

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2"}
report_sha = digest(raw)
knowledge = write("conoscenza-v133.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V133",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  exposures=2, pairedSources=424, perturbationsPerSourceExposure=256, conditionalSensitivityOnly=True, scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV133"] = report_sha
        row["nextScientificStepV133"] = ("Measure registration uncertainty from spatially separate training blocks "
                                         "and validate jointly on independent pointings with the Gaia term.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V133_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v133.json", ledger)
members = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
           "conoscenza-v133.json", "rendiconto-v133.json")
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
