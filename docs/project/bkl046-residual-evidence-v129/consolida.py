"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import file_digest, sha256
import json
from shutil import copyfileobj
from statistics import median
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-47Tuc-dither-Gaia-v1.zip"
base_name = "BKL046-WFC3-47Tuc-finestre-fisse-v1.zip"
previous_archive = "6044742654e4ec8df5cea3abe7cc1462e0bcffe8a55c25ec8f8092540a6b38c6"
previous_knowledge = "156bb1c7b5347aa60af99d751ccdb3501451684914c65fe1dc04328a20aba765"
previous_ledger = "9c444fd3ab70cf2d1acb7c7755f70185a27162f9af24b9b871bcb980d3ad8a8a"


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
        assert digest(archive.read("conoscenza-v128.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v128.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v128.json").read_bytes()
ledger_raw = (previous / "rendiconto-v128.json").read_bytes()
assert digest(knowledge_raw) == previous_knowledge and digest(ledger_raw) == previous_ledger
base, ledger = json.loads(knowledge_raw), json.loads(ledger_raw)
assert all(axis["open"] for axis in ledger["axes"]) and len(ledger["axes"]) == 25
assert len(ledger["ownerCriteria"]) == 19 and ledger["scientificClosuresAdded"] == 0

raw = (root/"riepilogo.json").read_bytes()
assert raw == (root/"replay"/"riepilogo.json").read_bytes()
report = json.loads(raw)
protocol_raw = (root/"protocollo.json").read_bytes()
protocol = json.loads(protocol_raw)
assert digest(protocol_raw) == report["protocolSha256"]
assert len(report["comparisons"])==6 and len(report["projected"])==8
assert report["nativeExecutions"]==report["scientificClosures"]==0
assert not report["absoluteTruth"] and not report["independentVisit"]
methods = ("peak3","fixed5","fixed7")
tails = dict.fromkeys(methods,0)
for cell in report["comparisons"]:
    rows = cell["rows"]
    assert len(rows)==cell["holdoutOverlap"]==len({row["sourceId"] for row in rows})
    valid = [r for r in rows if all(tuple(r[key].values())==("MEASURED",)*3 for key in ("anchorState","targetState"))]
    assert len(valid)==cell["paired"]
    if cell["state"]=="INSUFFICIENT_COMMON_PAIRS":
        assert len(valid)<20 and not cell["measures"] and all("distances" not in r for r in rows)
        continue
    assert cell["state"]=="EVALUATED" and len(valid)>=20 and cell["detectorShift"]["min"]>10
    for method in methods:
        for index,name in enumerate(("raw","translation")):
            scores=sorted(r["distances"][method][index] for r in valid)
            j=(len(scores)-1)*.9
            i=int(j)
            got=cell["measures"][method][name]
            assert abs(got["p90"]-(scores[i]+(j-i)*(scores[i+1]-scores[i])))<1e-12
            assert abs(got["median"]-median(scores))<1e-12
            assert got["aboveQuarter"]==sum(x>.25 for x in scores)
        tails[method]+=cell["measures"][method]["translation"]["aboveQuarter"]
assert tails==dict(peak3=49,fixed5=7,fixed7=5)
assert sum(c["paired"] for c in report["comparisons"] if c["state"]=="EVALUATED")==322

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v129.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V129",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  exposures=4, pairedOccurrences=322, insufficientCells=4, scope="one dithered visit", scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV129"] = report_sha
        row["nextScientificStepV129"] = ("Qualify the low-support pointing residuals and replicate in an independent visit, "
                                         "with independent astrometric uncertainty and matched coverage.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V129_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v129.json", ledger)
members = ("README.md","protocollo.json","misura.py","riepilogo.json","consolida.py",
           "conoscenza-v129.json","rendiconto-v129.json","legacy-query.txt","legacy-11444.csv",
           "visite-11444.html","acquisition-plan.json","acquisition.json","acquisisci.py")
files = {name:(root/name).read_bytes() for name in members}
manifest = json.loads(files["acquisition.json"])
assert digest(files["acquisition.json"])==protocol["manifest"]
assert digest(files["acquisition-plan.json"])==manifest["planSha256"]
assert digest(files["legacy-11444.csv"])==json.loads(files["acquisition-plan.json"])["catalogSha256"]
inputs = {"source/"+row["file"]:row["sha256"] for row in manifest["acquisitions"]}
assert len(inputs)==4
local = root/output
target = mirror/output
with ZipFile(local,"x",ZIP_DEFLATED) as archive:
    for name,data in files.items():
        archive.writestr(name,data)
    for name,expected in inputs.items():
        with (root/name).open("rb") as stream:
            assert file_digest(stream,"sha256").hexdigest()==expected
        archive.write(root/name,name,compress_type=ZIP_STORED)
with local.open("rb") as source, target.open("xb") as destination:
    copyfileobj(source,destination,length=8*1024*1024)
archive_hashes = []
for path in (local,target):
    with path.open("rb") as stream:
        archive_hashes.append(file_digest(stream,"sha256").hexdigest())
    with ZipFile(path) as archive:
        assert archive.namelist()==list(files)+list(inputs)
        assert all(archive.read(name)==data for name,data in files.items())
        for name,expected in inputs.items():
            with archive.open(name) as stream:
                assert file_digest(stream,"sha256").hexdigest()==expected
assert len(set(archive_hashes))==1
verified = dict(reportSha256=digest(raw),archiveSha256=archive_hashes[0],files=len(files)+len(inputs),
                HReadback=True,KHostedVolumeReadback=True,byteIdenticalReplay=True,scientificClosures=0)
write("custodia.json",verified)
print(json.dumps(verified))
