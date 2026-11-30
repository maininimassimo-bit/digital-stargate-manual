"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import file_digest, sha256
import json
from shutil import copyfileobj
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-LMC-ancore-prospettiche-v1.zip"
base_name = "BKL046-WFC3-47Tuc-controllo-ancore-v1.zip"
previous_archive = "ec60897c996f32282e2eefddccdabb5b96722a8b13b059ff5254f25430c24d78"
previous_knowledge = "98b25c84d761c27a0a9dab00270901bf55b49308cb9acf98a435b64a52ff8319"
previous_ledger = "63d4418df10f98c5f13c10d8a8bba76133d19b4c0b38b697ef24b02f06343d34"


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
        assert digest(archive.read("conoscenza-v138.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v138.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v138.json").read_bytes()
ledger_raw = (previous / "rendiconto-v138.json").read_bytes()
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
prior_raw=(root/"protocollo-preacquisizione.json").read_bytes()
assert digest(prior_raw)==protocol["preacquisitionSha256"]
assert {k:v for k,v in protocol.items() if k not in ("acquisition","preacquisitionSha256")}==json.loads(prior_raw)
assert digest((root/"query.adql").read_bytes())==protocol["querySha256"]
assert digest((root/"gaia-covarianza.csv").read_bytes())==protocol["catalog"]
assert protocol["minimumCommonTrainingPairs"]==20 and protocol["maxTrainingP90Pixels"]==.25
assert report["scientificClosures"]==report["nativeExecutions"]==0
assert report["independentField"] and not report["independentVisit"] and not report["absoluteTruth"]
assert len(report["comparisons"])==20 and len(report["exposures"])==6

def p90(values):
    vals=sorted(values)
    j=.9*(len(vals)-1)
    i=int(j)
    return vals[i]+(j-i)*(vals[i+1]-vals[i])

passed=[]
withheld=[]
for cell in report["comparisons"]:
    gate=cell["trainingCheck"]
    if gate["outcome"]=="PASS":
        passed.append(cell)
        assert cell["state"]=="EVALUATED" and len(gate["rows"])==gate["commonTraining"]>=20
        holdout_ids={r["sourceId"] for r in cell["rows"]}
        training_ids={r["sourceId"] for r in gate["rows"]}
        assert holdout_ids.isdisjoint(training_ids) and len(training_ids)==len(gate["rows"])
        for row in gate["rows"]:
            name=sha256(row["sourceId"].encode()).digest()
            assert name[0]%2==0 and name[1]%4==row["fold"]
        assert abs(p90(r["residual"] for r in gate["rows"])-gate["metrics"]["p90"])<1e-12
        assert gate["metrics"]["p90"]<=.25
        rows=[r for r in cell["rows"] if "distances" in r]
        assert len(rows)==cell["paired"]
        for method in ("peak3","fixed5","fixed7"):
            scores=[r["distances"][method][1] for r in rows]
            measured=cell["measures"][method]["translation"]
            assert abs(p90(scores)-measured["p90"])<1e-12
            assert sum(v>.25 for v in scores)==measured["aboveQuarter"]
    elif cell["state"]=="EVALUATED":
        withheld.append(cell)
assert len(passed)==13 and sum(c["paired"] for c in passed)==1327
assert len({r["sourceId"] for cell in passed for r in cell["rows"] if "distances" in r})==398
assert len(withheld)==1 and withheld[0]["paired"]==22 and withheld[0]["trainingCheck"]["commonTraining"]==17
assert withheld[0]["measures"]["fixed7"]["translation"]["p90"]<.25
assert [sum(c["measures"][m]["translation"]["aboveQuarter"] for c in passed)
        for m in ("peak3","fixed5","fixed7")]==[259,20,7]

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v139.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V139",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  exposures=6, comparedCells=20, passedCells=13, retainedOccurrences=1327, retainedUniqueSources=398, sameVisit=True, scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV139"] = report_sha
        row["nextScientificStepV139"] = ("Validate the frozen guard across epochs and independently calibrated WCS "
                                         "while retaining the coverage cost and absolute-astrometry uncertainty.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V139_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v139.json", ledger)
members=("README.md","protocollo.json","misura.py","riepilogo.json","consolida.py","conoscenza-v139.json",
         "rendiconto-v139.json","query.adql","gaia-covarianza.csv","query.txt","catalogo.csv",
         "acquisition-plan.json","acquisition.json","acquisisci.py","acquisisci-FITS.py","protocollo-preacquisizione.json")
files={name:(root/name).read_bytes() for name in members}
manifest=json.loads(files["acquisition.json"])
assert digest(files["acquisition.json"])==protocol["acquisition"]
assert digest(files["acquisition-plan.json"])==manifest["planSha256"]
assert digest(files["catalogo.csv"])==json.loads(files["acquisition-plan.json"])["catalogSha256"]
inputs={"source/"+row["file"]:row["sha256"] for row in manifest["entries"]}
assert len(inputs)==6
local=root/output
target=mirror/output
with ZipFile(local,"x",ZIP_DEFLATED) as archive:
    for name,content in files.items():
        archive.writestr(name,content)
    for name,expected in inputs.items():
        with (root/name).open("rb") as stream:
            assert file_digest(stream,"sha256").hexdigest()==expected
        archive.write(root/name,name,compress_type=ZIP_STORED)
with local.open("rb") as source,target.open("xb") as destination:
    copyfileobj(source,destination,length=8*1024*1024)
hashes=[]
for path in (local,target):
    with path.open("rb") as stream:
        hashes.append(file_digest(stream,"sha256").hexdigest())
    with ZipFile(path) as archive:
        assert archive.namelist()==list(files)+list(inputs)
        assert all(archive.read(name)==content for name,content in files.items())
        for name,pin in inputs.items():
            with archive.open(name) as stream:
                assert file_digest(stream,"sha256").hexdigest()==pin
assert hashes[0]==hashes[1]
receipt=dict(reportSha256=digest(raw),archiveSha256=hashes[0],files=len(files)+len(inputs),
             HReadback=True,KHostedVolumeReadback=True,byteIdenticalReplay=True,scientificClosures=0)
write("custodia.json",receipt)
print(json.dumps(receipt))
