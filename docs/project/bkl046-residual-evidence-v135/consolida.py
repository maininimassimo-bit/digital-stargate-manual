"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import file_digest, sha256
import json
from statistics import median
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-OmegaCen-Gaia-trasferimento-v1.zip"
base_name = "BKL046-WFC3-47Tuc-registrazione-blocchi-v1.zip"
previous_archive = "f72abcc3e547580858ba5314b2241d49f1e753522a85115d21dd5a674c97dd09"
previous_knowledge = "f9a15bfa7056992115999ddcf820d1356d40e6c160e8d60786dc005fcefc1657"
previous_ledger = "62545fb83202c4e4dca30a66793ad0c94359e8d28eb1a037c6350857e101cea5"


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
        assert digest(archive.read("conoscenza-v134.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v134.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v134.json").read_bytes()
ledger_raw = (previous / "rendiconto-v134.json").read_bytes()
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
assert digest((root/"query.adql").read_bytes())==protocol["querySha256"]
assert digest((root/"gaia-covarianza.csv").read_bytes())==protocol["catalog"]
assert report["independentField"] and report["independentVisit"] and not report["absoluteTruth"]
assert report["scientificClosures"]==report["nativeExecutions"]==0
assert len(report["projected"])==4 and all(x["training"]==0 for x in report["projected"])
assert len(report["comparisons"])==4
assert sum(x["holdoutOverlap"] for x in report["comparisons"])==827
for row in report["comparisons"]:
    assert row["paired"]==0 and row["state"]=="INSUFFICIENT_COMMON_PAIRS" and not row["measures"]
    assert len(row["rows"])==row["holdoutOverlap"] and all("distances" not in r for r in row["rows"])
for row in report["projected"]:
    details=row["diagnostic"]
    assert sum(details["gaiaSolution"].values())==row["counts"]["fixed7"]["GAIA_QUALITY"]
    assert sum(details["fixed7"].values())==row["counts"]["fixed7"]["CORE_DQ_OR_ERR"]
    assert all(int(mask)&256 for mask in details["fixed7"])
assert sum(sum(x["diagnostic"]["fixed7"].values()) for x in report["projected"])==166
assert sum(sum(x["diagnostic"]["gaiaSolution"].values()) for x in report["projected"])==3832
assert sum(x["diagnostic"]["gaiaSolution"]["3"] for x in report["projected"])==3071

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v135.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V135",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  exposures=2, heldOutOverlap=827, admittedPairs=0, coverageFailure=True, scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV135"] = report_sha
        row["nextScientificStepV135"] = ("Acquire a short unsaturated comparison or qualify a distinct external astrometric field "
                                         "with sufficient catalogue and detector coverage.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V135_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v135.json", ledger)
members = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
           "conoscenza-v135.json", "rendiconto-v135.json", "query.adql", "gaia-covarianza.csv", "acquisisci.py")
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
