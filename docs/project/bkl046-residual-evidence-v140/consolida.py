"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import file_digest, sha256
import json
from shutil import copyfileobj
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-LMC-visite-distinte-v1.zip"
base_name = "BKL046-WFC3-LMC-ancore-prospettiche-v1.zip"
previous_archive = "5ea5f74abb68bf9da52aca69fcb2461e826b26fd710bd59c719882cf9434e5d5"
previous_knowledge = "673995fb1a69b944c91cd744a54c8aa5d3101d9bd7327a2e1bc3bea322e11d5d"
previous_ledger = "cd81cfd038fad69c1e0c1ec42147c34b4e87c3cb9dc4d97599bfabe67d66bde1"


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
        assert digest(archive.read("conoscenza-v139.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v139.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v139.json").read_bytes()
ledger_raw = (previous / "rendiconto-v139.json").read_bytes()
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
assert not report["independentField"] and report["independentVisit"] and not report["absoluteTruth"]
assert len(report["comparisons"])==20 and len(report["exposures"])==6

def p90(values):
    vals=sorted(values)
    j=.9*(len(vals)-1)
    i=int(j)
    return vals[i]+(j-i)*(vals[i+1]-vals[i])

assert all(row["trainingCheck"]["outcome"]!="PASS" and row["sensitivity"]["outcome"]!="PASS"
           for row in report["comparisons"])
bad,=[row for row in report["comparisons"] if row["trainingCheck"]["outcome"]=="ABSTAIN_TRAINING_P90"]
assert bad["trainingCheck"]["commonTraining"]==20
eligible,=[row for row in report["comparisons"] if row["state"]=="EVALUATED"]
assert eligible["paired"]==20 and eligible["trainingCheck"]["commonTraining"]==15
assert eligible["measures"]["fixed7"]["translation"]["p90"]>1.
for cell in report["comparisons"]:
    holdout_ids={r["sourceId"] for r in cell["rows"]}
    for check in (cell["trainingCheck"],cell["sensitivity"]):
        if "metrics" not in check:
            continue
        rows=check["rows"]
        assert not (holdout_ids&{r["sourceId"] for r in rows})
        assert abs(p90(r["residual"] for r in rows)-check["metrics"]["p90"])<1e-12
        assert check["metrics"]["p90"]>.25
late=[row for row in report["projected"] if row["exposure"]!=protocol["anchor"]]
dq=[(int(mask),count) for row in late for mask,count in row["diagnostic"]["fixed7"].items()]
assert tuple(sum(n for mask,n in dq if bit==0 or mask&bit) for bit in (0,16,1024,256))==(5222,4573,929,746)

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v140.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V140",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  exposures=6, comparedCells=20, passedCells=0, sameVisit=False, coverageFailure=True, scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV140"] = report_sha
        row["nextScientificStepV140"] = ("Qualify a defective-pixel treatment on independent held-out controls "
                                         "before reconsidering cross-epoch coverage.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V140_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v140.json", ledger)
members=("README.md","protocollo.json","misura.py","riepilogo.json","consolida.py","conoscenza-v140.json",
         "rendiconto-v140.json","query.adql","gaia-covarianza.csv","query.txt","catalogo.csv",
         "acquisition-plan.json","acquisition.json","acquisisci.py","acquisisci-FITS.py","protocollo-preacquisizione.json")
files={name:(root/name).read_bytes() for name in members}
manifest=json.loads(files["acquisition.json"])
assert digest(files["acquisition.json"])==protocol["acquisition"]
assert digest(files["acquisition-plan.json"])==manifest["planSha256"]
assert digest(files["catalogo.csv"])==json.loads(files["acquisition-plan.json"])["catalogSha256"]
inputs={"source/"+row["file"]:row["sha256"] for row in manifest["entries"]}
assert len(inputs)==5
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
