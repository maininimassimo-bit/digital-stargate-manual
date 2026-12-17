from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

root=Path(__file__).resolve().parent
previous, mirror=map(Path,sys.argv[1:])
KNOW="70d0641a79d9a059ef9527b66517193c0ca260ffc8118c920c65197f3d29de0e"
LEDGER="752d2e71319ef3e51e48679505c8da6b763ae9a322d5584ce4c07c496a2782b9"
REPORT="759d423f590f25c017d1861155e850a34d6dda40d3f6e328112455b28d5cc98e"


def pin(raw):
    return sha256(raw).hexdigest()


def save(name,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (root/name).open("xb") as stream:
        stream.write(raw)
    assert (root/name).read_bytes()==raw
    return pin(raw)


for path in (previous/"BKL046-WFC3-PSF-circolare-ellittica-v1.zip",mirror.parent/"BKL046-WFC3-PSF-circolare-ellittica-v1.zip"):
    assert pin(path.read_bytes())=="93b7bf0a698d13a57a541f3c3f986322763bea2e8aa557afeeda18e6f4caf234"
    with ZipFile(path) as archive:
        assert pin(archive.read("conoscenza-v119.json"))==KNOW
        assert pin(archive.read("rendiconto-v119.json"))==LEDGER
know=(previous/"conoscenza-v119.json").read_bytes()
state=(previous/"rendiconto-v119.json").read_bytes()
assert pin(know)==KNOW and pin(state)==LEDGER
base=json.loads(know)
ledger=json.loads(state)
assert ledger["knowledgeSha256"]==KNOW and len(ledger["axes"])==25 and len(ledger["ownerCriteria"])==19
assert all(row["open"] for row in ledger["axes"]) and ledger["scientificClosuresAdded"]==0
assert not ledger["finalKnowledgeAccepted"] and not ledger["completeGithubTransferVerified"]
report=(root/"riepilogo.json").read_bytes()
verified=json.loads((root/"verifica.json").read_bytes())
assert pin(report)==verified["reportSha256"]==REPORT
assert verified["exposures"]==20 and verified["visits"]==4 and verified["wingPixels"]==5272 and verified["byteIdenticalReplay"]
assert verified["verifiedPhysicalReferencePin"] and not verified["scientificClosure"]
plan=json.loads((root/"protocollo.json").read_bytes())
keys=set(plan["axes"])
assert keys=={"PSF_PIXEL/1","PSF_PIXEL/2","FILTER_COLOR/3"}
new=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V120",parentSha256=KNOW,
         baseVersion=base["baseVersion"],baseDeliverySha256=base["baseDeliverySha256"],
         axes=sorted(keys),reportSha256=REPORT,diagnostics=verified["bands"],
         observedTargets=1,scientificClosures=0,finalKnowledgeAccepted=False)
saved=save("conoscenza-v120.json",new)
axes=[dict(row,additionalEvidenceV120=REPORT,nextScientificStepV120=
           "Test centroid search-bound sensitivity under the frozen heldout support and add an external astrometric reference. Preserve measured wings and the CALSPEC response dependence separately.")
      if row["id"] in keys else row for row in ledger["axes"]]
assert sum("additionalEvidenceV120" in row for row in axes)==3
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V120_ADDENDUM",axes=axes,
              previousLedgerSha256=LEDGER,knowledgeSha256=saved)
save("rendiconto-v120.json",ledger)
members=("README.md","protocollo.json","misura.py","verifica.py","predizioni.json","riepilogo.json",
         "verifica.json","conoscenza-v120.json","rendiconto-v120.json","consolida.py")
files={name:(root/name).read_bytes() for name in members}
local=root/mirror.name
with ZipFile(local,"x",ZIP_DEFLATED) as archive:
    for name,raw in files.items():
        archive.writestr(name,raw)
content=local.read_bytes()
with mirror.open("xb") as out:
    out.write(content)
assert mirror.read_bytes()==content
for path in (local,mirror):
    with ZipFile(path) as archive:
        assert archive.namelist()==list(files)
        assert all(archive.read(name)==raw for name,raw in files.items())
receipt=dict(archiveSha256=pin(content),files=len(files),HReadback=True,KHostedVolumeReadback=True,
             byteIdenticalReplay=True,scientificClosures=0)
save("custodia.json",receipt)
print(json.dumps(receipt))
