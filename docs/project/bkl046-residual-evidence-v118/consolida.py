from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

root=Path(__file__).resolve().parent
previous, mirror=map(Path,sys.argv[1:])
KNOW="8a89307ce8edf686a5833281002ff39cc4d95c6109458566f1ceaa264103f5c8"
LEDGER="33c4ef641c990781e6efa555de058cac6c2f56befaf5827700884260f04987bf"
REPORT="d47da2c53328a9a1e4289681ccf26bab0fecf3469378c3f9cf0d2bade55c715c"


def pin(raw):
    return sha256(raw).hexdigest()


def save(name,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (root/name).open("xb") as stream:
        stream.write(raw)
    assert (root/name).read_bytes()==raw
    return pin(raw)


for path in (previous/"BKL046-PSF-miscelato-forma-libera-v1.zip",mirror.parent/"BKL046-PSF-miscelato-forma-libera-v1.zip"):
    assert pin(path.read_bytes())=="8af0e04ecbd1a5bd9ad95e477ff6d78e3d65dd271656e06b31c3adcf254c9143"
    with ZipFile(path) as archive:
        assert pin(archive.read("conoscenza-v117.json"))==KNOW
        assert pin(archive.read("rendiconto-v117.json"))==LEDGER
know=(previous/"conoscenza-v117.json").read_bytes()
state=(previous/"rendiconto-v117.json").read_bytes()
assert pin(know)==KNOW and pin(state)==LEDGER
base=json.loads(know)
ledger=json.loads(state)
assert ledger["knowledgeSha256"]==KNOW and len(ledger["axes"])==25 and len(ledger["ownerCriteria"])==19
assert all(row["open"] for row in ledger["axes"]) and ledger["scientificClosuresAdded"]==0
assert not ledger["finalKnowledgeAccepted"] and not ledger["completeGithubTransferVerified"]
report=(root/"riepilogo.json").read_bytes()
verified=json.loads((root/"verifica.json").read_bytes())
assert pin(report)==verified["reportSha256"]==REPORT
assert verified["pairedSimulations"]==6144 and verified["byteIdenticalReplay"]
assert verified["independentAstronomicalCases"]==0 and not verified["scientificClosure"]
plan=json.loads((root/"protocollo.json").read_bytes())
keys=set(plan["axes"])
assert keys=={"PSF_PIXEL/1","PSF_PIXEL/2","NOISE_FLUX/1"}
new=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V118",parentSha256=KNOW,
         baseVersion=base["baseVersion"],baseDeliverySha256=base["baseDeliverySha256"],
         axes=sorted(keys),reportSha256=REPORT,diagnostics=verified["diagnostics"],
         independentAstronomicalCases=0,scientificClosures=0,finalKnowledgeAccepted=False)
saved=save("conoscenza-v118.json",new)
axes=[dict(row,additionalEvidenceV118=REPORT,nextScientificStepV118=
           "Compare exact independently held image cases across empirically measured width and sampling, with predeclared image references and separate centroid and flux endpoints. Keep the native comparison subject to admission.")
      if row["id"] in keys else row for row in ledger["axes"]]
assert sum("additionalEvidenceV118" in row for row in axes)==3
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V118_ADDENDUM",axes=axes,
              previousLedgerSha256=LEDGER,knowledgeSha256=saved)
save("rendiconto-v118.json",ledger)
members=("README.md","protocollo.json","misura.py","verifica.py","stima.json","riepilogo.json",
         "verifica.json","conoscenza-v118.json","rendiconto-v118.json","consolida.py")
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
