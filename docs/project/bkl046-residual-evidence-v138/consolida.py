"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import file_digest, sha256
import json
from statistics import median
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-47Tuc-controllo-ancore-v1.zip"
base_name = "BKL046-WFC3-47Tuc-visite-distinte-v1.zip"
previous_archive = "4e109cd20c156c10e05e6c9576b803307603f9c0a8f08e5e836c455db71b38fb"
previous_knowledge = "490435982fb7cdd214d4b664b653cd2678b4525e8475a2a30ee8b7c877c731f6"
previous_ledger = "c74581738812a8dd9f04015c2ea45e06fdc0f6bf4d256b015e6516136b36adc8"


def digest(raw):
    return sha256(raw).hexdigest()


def write(name, data):
    raw = (json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    path = root / name
    if not path.exists():
        with path.open("xb") as file:
            file.write(raw)
    assert (root / name).read_bytes() == raw
    return digest(raw)


for path in (previous / base_name, mirror / base_name):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==previous_archive
    with ZipFile(path) as archive:
        assert digest(archive.read("conoscenza-v137.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v137.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v137.json").read_bytes()
ledger_raw = (previous / "rendiconto-v137.json").read_bytes()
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
previous_raw=(previous/"riepilogo.json").read_bytes()
assert digest(previous_raw)==protocol["previousReport"]
baseline=json.loads(previous_raw)
assert report["projected"]==baseline["projected"]
assert report["exposures"]==baseline["exposures"]
assert report["scientificClosures"]==report["nativeExecutions"]==0
assert len(report["comparisons"])==16
passes=[]
refusals=[]
for cell,old in zip(report["comparisons"],baseline["comparisons"],strict=True):
    assert {key:value for key,value in cell.items() if key not in ("trainingCheck","sensitivity")}==old
    for key,minimum in (("trainingCheck",20),("sensitivity",8)):
        check=cell[key]
        if "metrics" not in check:
            assert check["outcome"]=="ABSTAIN_INSUFFICIENT_TRAINING_PAIRS"
            assert check["commonTraining"]<minimum
            continue
        rows=check["rows"]
        assert len(rows)==check["commonTraining"]==len({r["sourceId"] for r in rows})
        assert not ({r["sourceId"] for r in rows}&{r["sourceId"] for r in cell["rows"]})
        for r in rows:
            hashed=sha256(r["sourceId"].encode()).digest()
            assert hashed[0]%2==0 and hashed[1]%4==r["fold"]
        assert all(fold["fitA"]>=8 and fold["fitB"]>=8 and fold["valid"] for fold in check["folds"])
        assert sum(fold["validation"] for fold in check["folds"])==len(rows)
        values=sorted(r["residual"] for r in rows)
        j=.9*(len(values)-1)
        i=int(j)
        assert abs(check["metrics"]["p90"]-(values[i]+(j-i)*(values[i+1]-values[i])))<1e-12
        assert check["outcome"]==("PASS" if check["metrics"]["p90"]<=.25 else "ABSTAIN_TRAINING_P90")
    if cell["trainingCheck"]["outcome"]=="PASS":
        passes.append(cell)
    else:
        refusals.append(cell)
assert len(passes)==4 and sum(c["paired"] for c in passes)==722
assert len(refusals)==12 and sum(c["sensitivity"]["outcome"]=="ABSTAIN_TRAINING_P90" for c in refusals)==4
failing,=[c for c in refusals if c["state"]=="EVALUATED"]
assert failing["paired"]==26 and failing["trainingCheck"]["commonTraining"]==15
assert failing["sensitivity"]["metrics"]["p90"]>3

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v138.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V138",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  comparedCells=16, passedTrainingCheck=4, trainingAbstentions=12, retainedOccurrences=722, retrospectiveOnly=True, scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV138"] = report_sha
        row["nextScientificStepV138"] = ("Freeze and prospectively validate the anchor-only abstention check "
                                         "on a distinct field with adequate detector and catalogue support.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V138_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v138.json", ledger)
members = ("README.md", "protocollo.json", "misura.py", "riepilogo.json", "consolida.py",
           "conoscenza-v138.json", "rendiconto-v138.json", "query.adql", "gaia-covarianza.csv", "acquisisci.py")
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
