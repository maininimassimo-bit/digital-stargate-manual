"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import file_digest, sha256
import json
from math import hypot,sqrt
from statistics import median
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-47Tuc-covarianza-Gaia-v1.zip"
base_name = "BKL046-WFC3-47Tuc-WCS-base-v1.zip"
previous_archive = "56e78d551b46817e0b7b4336487c833e571983265bf180087094b31bf7c4ea65"
previous_knowledge = "8fe35b6e541b9c988a24c1670c74df6214153350b9a36498eea38680c47d2d9f"
previous_ledger = "0b5631ea4da30cb4debae1ee5c9438df92b25716e18db8552b3981432e41cb0e"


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
        assert digest(archive.read("conoscenza-v131.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v131.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v131.json").read_bytes()
ledger_raw = (previous / "rendiconto-v131.json").read_bytes()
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
assert report["uniqueSources"]==624 and report["formalGaiaTermOnly"]
assert report["scientificClosures"]==report["nativeExecutions"]==0
assert sum(cell["count"] for cell in report["fields"])==1048
assert sum(cell["pairs"] for cell in report["paired"])==424
assert sum(cell["beyondGaiaOnly3Sigma"] for cell in report["fields"])==510

def check_summary(summary,rows):
    for metric,data in summary.items():
        values=sorted(row[metric] for row in rows)
        j=(len(values)-1)*.9
        i=int(j)
        assert abs(median(values)-data["median"])<1e-12
        assert abs((values[i]+(j-i)*(values[i+1]-values[i]))-data["p90"])<1e-12
        assert max(values)==data["max"]

for cell in report["fields"]:
    check_summary(cell["summary"],cell["rows"])
    assert len(cell["rows"])==cell["count"]==len(set(r["sourceId"] for r in cell["rows"]))
    assert sum(r["gaiaOnlyMahalanobis"]>3 for r in cell["rows"])==cell["beyondGaiaOnly3Sigma"]
    for row in cell["rows"]:
        ((a,b),(c,d))=row["gaiaCovariancePixel"]
        assert abs(b-c)<1e-12 and a>0 and d>0 and a*d>b*c
        assert abs(sqrt(a+d)-row["gaiaFormalRmsPx"])<1e-12
        assert abs(sqrt((a+d+hypot(a-d,2*b))/2)-row["gaiaFormalMajorPx"])<1e-12
for cell in report["paired"]:
    check_summary(cell["summary"],cell["rows"])
    assert len(cell["rows"])==cell["pairs"]
    assert cell["summary"]["gaiaDifferentialFormalRmsPx"]["p90"]<2e-6

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v132.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V132",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  exposures=2, evaluatedOccurrences=1048, pairedSources=424, onlyFormalGaiaTerm=True, scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV132"] = report_sha
        row["nextScientificStepV132"] = ("Add a detector and registration uncertainty budget to the propagated Gaia covariance "
                                         "and validate the resulting uncertainty on an independent pointing.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V132_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v132.json", ledger)
members = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
           "conoscenza-v132.json", "rendiconto-v132.json", "query.adql", "gaia-covarianza.csv", "acquisisci.py")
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
