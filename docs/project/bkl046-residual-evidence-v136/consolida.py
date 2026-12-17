"""Verify the new addendum, its visit arithmetic and both archive readbacks."""
from hashlib import file_digest, sha256
import json
from shutil import copyfileobj
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
output = "BKL046-WFC3-OmegaCen-pose-brevi-v1.zip"
base_name = "BKL046-WFC3-OmegaCen-Gaia-trasferimento-v1.zip"
previous_archive = "ce72a7ccca4d6b91551a9b56156f19ac2d94b7935b55599a518e4f665211dad0"
previous_knowledge = "ae1c76991b53815f723286b7a9482c0bca3dd2edfe53539295d8be6723fe571d"
previous_ledger = "79554321e45d1e203df08c7309828c87beafaf75dd2eb4d60ca061da249e5c58"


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
        assert digest(archive.read("conoscenza-v135.json")) == previous_knowledge
        assert digest(archive.read("rendiconto-v135.json")) == previous_ledger
knowledge_raw = (previous / "conoscenza-v135.json").read_bytes()
ledger_raw = (previous / "rendiconto-v135.json").read_bytes()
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
assert report["independentField"] and not report["independentVisit"] and not report["absoluteTruth"]
assert report["scientificClosures"]==report["nativeExecutions"]==0
assert len(report["projected"])==6 and len(report["comparisons"])==8
assert sum(x["paired"] for x in report["comparisons"])==5
assert all(x["state"]=="INSUFFICIENT_COMMON_PAIRS" and not x["measures"] for x in report["comparisons"])
for row in report["comparisons"]:
    assert len(row["rows"])==row["holdoutOverlap"]
    assert sum(all(all(v=="MEASURED" for v in r[key].values()) for key in ("anchorState","targetState"))
               for r in row["rows"])==row["paired"]
short=[r for r in report["projected"] if r["exposure"]!="if2x01ijq"]
long=[r for r in report["projected"] if r["exposure"]=="if2x01ijq"]

def dq(rows, bit):
    return sum(n for row in rows for mask,n in row["diagnostic"]["fixed7"].items() if not bit or int(mask)&bit)

assert (dq(short,0),dq(short,256),dq(short,16),dq(long,0),dq(long,256))==(138,20,116,80,80)

keys = set(json.loads(protocol_raw)["axes"])
assert keys == {"PSF_PIXEL/1", "PSF_PIXEL/2", "PSF_PIXEL/3"}
report_sha = digest(raw)
knowledge = write("conoscenza-v136.json", dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V136",
                  baseVersion=base["baseVersion"], baseDeliverySha256=base["baseDeliverySha256"],
                  parentSha256=previous_knowledge, axes=sorted(keys), reportSha256=report_sha,
                  exposures=3, shortCommonPairs=5, longCommonPairs=0, coverageFailure=True, scientificClosures=0, finalKnowledgeAccepted=False))
for row in ledger["axes"]:
    if row["id"] in keys:
        row["additionalEvidenceV136"] = report_sha
        row["nextScientificStepV136"] = ("Qualify a distinct external astrometric field "
                                         "with enough unsaturated Gaia anchors and a second visit.")
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V136_ADDENDUM", previousLedgerSha256=previous_ledger,
              knowledgeSha256=knowledge)
write("rendiconto-v136.json", ledger)
members=("README.md","protocollo.json","misura.py","riepilogo.json","consolida.py","conoscenza-v136.json",
         "rendiconto-v136.json","query.adql","gaia-covarianza.csv","query.txt","catalogo.csv",
         "acquisition-plan.json","acquisition.json","acquisisci.py")
files={name:(root/name).read_bytes() for name in members}
manifest=json.loads(files["acquisition.json"])
assert digest(files["acquisition.json"])==protocol["acquisition"]
assert digest(files["acquisition-plan.json"])==manifest["planSha256"]
assert digest(files["catalogo.csv"])==json.loads(files["acquisition-plan.json"])["catalogSha256"]
inputs={"source/"+row["file"]:row["sha256"] for row in manifest["entries"]}
assert len(inputs)==3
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
