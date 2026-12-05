"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import file_digest, sha256
import json
from statistics import median
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-47Tuc-registrazione-blocchi-v1.zip"
base_name = "BKL046-WFC3-47Tuc-centri-ERR-v1.zip"
previous_archive = "15f10a83263d7e2f349fc78100925b0fe71689cd20be599077ce3f795a0a45ae"
previous_knowledge = "91205d152aff747eab342417ce0b0c7d23e3b67f6a6c9396f51e542d21616dea"
previous_ledger = "15cad12f47e1cd4bbfa6f4c1055d78314c25159ec98e0e4b22460f684d1be9b2"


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
        assert digest(archive.read("conoscenza-v133.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v133.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v133.json").read_bytes()
ledger_raw = (previous / "rendiconto-v133.json").read_bytes()
assert digest(knowledge_raw) == previous_knowledge and digest(ledger_raw) == previous_ledger
base, ledger = json.loads(knowledge_raw), json.loads(ledger_raw)
assert all(axis["open"] for axis in ledger["axes"]) and len(ledger["axes"]) == 25
assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0

raw=(root/"riepilogo.json").read_bytes()
assert raw==(root/"replay"/"riepilogo.json").read_bytes()
report=json.loads(raw)
protocol_raw=(root/"protocollo.json").read_bytes()
assert digest(protocol_raw)==report["protocolSha256"]
assert report["modelSensitivityOnly"] and report["noIndependentPointing"]
assert report["scientificClosures"]==report["nativeExecutions"]==0
assert len(report["fields"])==4 and sum(cell["holdout"] for cell in report["fields"])==1048

def p90(values):
    ordered=sorted(values)
    index=(len(ordered)-1)*.9
    j=int(index)
    return ordered[j]+(index-j)*(ordered[j+1]-ordered[j])

for cell in report["fields"]:
    assert {block["size"] for block in cell["blocks"]}=={512,1024}
    source_ids=None
    for block in cell["blocks"]:
        assert block["acceptedDraws"]==256
        assert len(block["rows"])==block["validLeaveBlock"]==cell["holdout"]
        ids={r["sourceId"] for r in block["rows"]}
        assert len(ids)==cell["holdout"] and (source_ids is None or source_ids==ids)
        source_ids=ids
        assert sum(tile["trainingExcluded"] for tile in block["tiles"])==cell["training"]
        assert sum(tile["holdout"] for tile in block["tiles"])==cell["holdout"]
        for name,method in block["byMethod"].items():
            rows=block["rows"]
            assert abs(median(r["registrationP90"][name] for r in rows)-method["registrationP90BySource"]["median"])<1e-12
            assert abs(p90([r["leaveBlockError"][name] for r in rows])-method["leaveBlock"]["p90"])<1e-12
            assert abs(p90([r["baseError"][name] for r in rows])-method["sameSubsetOrdinary"]["p90"])<1e-12
        affine=block["byMethod"]["affine"]
        assert abs(affine["leaveBlock"]["p90"]-affine["sameSubsetOrdinary"]["p90"])<.01

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v134.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V134",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  exposures=2, heldOutOccurrences=1048, bootstrapDrawsPerCell=256, blockSizes=[512,1024], scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV134"] = report_sha
        row["nextScientificStepV134"] = ("Validate the uncertainty terms using unrelated observation epochs or fields "
                                         "and measure the dependence between the catalogue, registration and detector terms.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V134_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v134.json", ledger)
members = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
           "conoscenza-v134.json", "rendiconto-v134.json")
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
