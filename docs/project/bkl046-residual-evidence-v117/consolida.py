from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

root=Path(__file__).resolve().parent
previous, mirror=map(Path,sys.argv[1:])
KNOW="aefa54bb57dfc3bddea1bf77699f6d972275005ac47ab88a83a16ce23e96fe1d"
LEDGER="a07fec893528d392d0b93f69777d2faeab542e4ac727888049c8f53f3e88c604"
REPORT="9de3bed131097451696e4b1ccf4569007de0291b945b01404168feb9b3f6009d"


def pin(raw):
    return sha256(raw).hexdigest()


def save(name,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (root/name).open("xb") as stream:
        stream.write(raw)
    assert (root/name).read_bytes()==raw
    return pin(raw)


for path in (previous/"BKL046-matrice-consegna-v1.zip",mirror.parent/"BKL046-matrice-consegna-v1.zip"):
    assert pin(path.read_bytes())=="7edfe864ac312605a3b046d165da6c552f012a735980d876b00ad84bd0ac6b26"
    with ZipFile(path) as archive:
        assert pin(archive.read("conoscenza-v116.json"))==KNOW
        assert pin(archive.read("rendiconto-v116.json"))==LEDGER
know=(previous/"conoscenza-v116.json").read_bytes()
state=(previous/"rendiconto-v116.json").read_bytes()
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
new=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V117",parentSha256=KNOW,
         baseVersion=base["baseVersion"],baseDeliverySha256=base["baseDeliverySha256"],
         axes=sorted(keys),reportSha256=REPORT,diagnostics=verified["diagnostics"],
         independentAstronomicalCases=0,scientificClosures=0,finalKnowledgeAccepted=False)
saved=save("conoscenza-v117.json",new)
axes=[dict(row,additionalEvidenceV117=REPORT,nextScientificStepV117=
           "Challenge the estimator on continuous off-grid positions and elliptic profiles first. Then compare exact independently held image cases and native outputs.")
      if row["id"] in keys else row for row in ledger["axes"]]
assert sum("additionalEvidenceV117" in row for row in axes)==3
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V117_ADDENDUM",axes=axes,
              previousLedgerSha256=LEDGER,knowledgeSha256=saved)
save("rendiconto-v117.json",ledger)
members=("README.md","protocollo.json","misura.py","verifica.py","stima.json","riepilogo.json",
         "verifica.json","conoscenza-v117.json","rendiconto-v117.json","consolida.py")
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
