"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror, input_folder = map(Path, sys.argv[1:])
output = "BKL046-WFC3-LMC-maschere-applicate-v1.zip"
base_name = "BKL046-WFC3-LMC-maschere-pixel-caldi-v1.zip"
previous_archive = "50edd07d7ff94d24b23e68ac987771d4c9484fb10024dbd82437254ad46d85a7"
previous_knowledge = "cfde478ea3eac2ac4e8e1a9dea04d820c22ad96749f0b1670b0f41ce4b3e7492"
previous_ledger = "d23b7fe621c259300db56e92a88f6b7e0db13153f4acebfa261682dff7e7e1e4"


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
        assert digest(archive.read("conoscenza-v141.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v141.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v141.json").read_bytes()
ledger_raw = (previous / "rendiconto-v141.json").read_bytes()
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
assert report["actualLateExposureMasks"] and not report["absoluteTruth"]
assert report["scientificClosures"]==report["nativeExecutions"]==0
assert len(report["comparisons"])==20 and len(report["projected"])==12
base_raw=(input_folder/"riepilogo.json").read_bytes()
assert digest(base_raw)==protocol["previousReport"]
baseline=json.loads(base_raw)
assert digest((previous/"riepilogo.json").read_bytes())==protocol["controlReport"]
assert sum(sum(row["recoveryByRole"].values()) for row in report["projected"])==1423

def p90(values):
    vals=sorted(values)
    j=.9*(len(vals)-1)
    i=int(j)
    return vals[i]+(j-i)*(vals[i+1]-vals[i])

passed=0
rejected_p90=0
rejected_count=0
for cell,old in zip(report["comparisons"],baseline["comparisons"],strict=True):
    keys=("exposure","anchorChip","chip","holdoutOverlap")
    assert all(cell[k]==old[k] for k in keys)
    assert cell["cleanPairs"]==old["paired"]
    assert [r["sourceId"] for r in cell["rows"]]==[r["sourceId"] for r in old["rows"]]
    rows=[r for r in cell["rows"] if all(all(v=="MEASURED" for v in r[k].values())
                                        for k in ("anchorState","targetState"))]
    assert len(rows)==cell["paired"]==cell["cleanPairs"]+cell["recoveredPairs"]
    assert sum(r["targetOrigin"]=="HOT_MASK" for r in rows)==cell["recoveredPairs"]
    assert sum(r["strictPair"] for r in rows)==cell["cleanPairs"]
    gate=cell["trainingCheck"]
    if gate["outcome"]=="ABSTAIN_TRAINING_P90":
        rejected_p90+=1
        assert gate["commonTraining"]>=20 and gate["metrics"]["p90"]>.25
        assert abs(p90(r["residual"] for r in gate["rows"])-gate["metrics"]["p90"])<1e-12
    elif gate["outcome"]=="ABSTAIN_INSUFFICIENT_TRAINING_PAIRS":
        rejected_count+=1
        assert gate["commonTraining"]<20
    else:
        passed+=1
    if cell["state"]=="EVALUATED":
        for mode in ("direct","symmetric"):
            assert abs(p90(r["distances"][mode][1] for r in rows)
                       -cell["measures"][mode]["translation"]["p90"])<1e-12
assert (rejected_count,rejected_p90,passed)==(9,11,0)
assert sum(c["cleanPairs"] for c in report["comparisons"])==175
assert sum(c["recoveredPairs"] for c in report["comparisons"])==353

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v142.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V142",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  cleanPairs=175, recoveredPairs=353, rulePasses=0, appliedToActualLateExposures=True, scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV142"] = report_sha
        row["nextScientificStepV142"] = ("Separate cross-epoch associations and registration from remaining pixel effects "
                                         "using an external or disjoint measured counterpart.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V142_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v142.json", ledger)
members=("README.md","protocollo.json","misura.py","riepilogo.json","consolida.py","conoscenza-v142.json",
         "rendiconto-v142.json","query.adql","gaia-covarianza.csv")
files={name:(root/name).read_bytes() for name in members}
local=root/output
target=mirror/output
with ZipFile(local,"x",ZIP_DEFLATED) as archive:
    for name,content in files.items():
        archive.writestr(name,content)
content=local.read_bytes()
with target.open("xb") as file:
    file.write(content)
assert target.read_bytes()==content
for path in (local,target):
    with ZipFile(path) as archive:
        assert archive.namelist()==list(files)
        assert all(archive.read(name)==raw for name,raw in files.items())
receipt=dict(reportSha256=digest(raw),archiveSha256=digest(content),files=len(files),
             HReadback=True,KHostedVolumeReadback=True,byteIdenticalReplay=True,scientificClosures=0)
write("custodia.json",receipt)
print(json.dumps(receipt))
