from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

root=Path(__file__).resolve().parent
previous, mirror=map(Path,sys.argv[1:])
KNOW="4d9da9bf6f148b0ef0af011bca3e1b4e5b599feb189acbdceec86423594df4cf"
LEDGER="5ad6d1b4678f201a5b08b28505e7f07101c982c51b901ecc52d94ecff2964c17"
REPORT="921c6e194c7386ffdb46dd6478afa67c591c19ee90e0e185cb828191b19f924a"


def pin(raw):
    return sha256(raw).hexdigest()


def save(name,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (root/name).open("xb") as stream:
        stream.write(raw)
    assert (root/name).read_bytes()==raw
    return pin(raw)


for path in (previous/"BKL046-GD153-PSF-griglia-centro-v1.zip",mirror.parent/"BKL046-GD153-PSF-griglia-centro-v1.zip"):
    assert pin(path.read_bytes())=="2455decb1596e6e7d36f127dce53125be7315fc76d760a95b511125f623756f0"
    with ZipFile(path) as archive:
        assert pin(archive.read("conoscenza-v121.json"))==KNOW
        assert pin(archive.read("rendiconto-v121.json"))==LEDGER
know=(previous/"conoscenza-v121.json").read_bytes()
state=(previous/"rendiconto-v121.json").read_bytes()
assert pin(know)==KNOW and pin(state)==LEDGER
base=json.loads(know)
ledger=json.loads(state)
assert ledger["knowledgeSha256"]==KNOW and len(ledger["axes"])==25 and len(ledger["ownerCriteria"])==19
assert all(row["open"] for row in ledger["axes"]) and ledger["scientificClosuresAdded"]==0
assert not ledger["finalKnowledgeAccepted"] and not ledger["completeGithubTransferVerified"]
report=(root/"riepilogo.json").read_bytes()
verified=json.loads((root/"verifica.json").read_bytes())
assert pin(report)==verified["reportSha256"]==REPORT
assert verified["exposures"]==20 and verified["visits"]==4 and verified["byteIdenticalReplay"]
assert verified["matchedSupportVerified"] and verified["identicalR10DefinitionForAllModels"] and not verified["scientificClosure"]
plan=json.loads((root/"protocollo.json").read_bytes())
keys=set(plan["axes"])
assert keys=={"PSF_PIXEL/1","PSF_PIXEL/2","FILTER_COLOR/3"}
new=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V122",parentSha256=KNOW,
         baseVersion=base["baseVersion"],baseDeliverySha256=base["baseDeliverySha256"],
         axes=sorted(keys),reportSha256=REPORT,diagnostics=verified["byBand"],
         observedTargets=1,scientificClosures=0,finalKnowledgeAccepted=False)
saved=save("conoscenza-v122.json",new)
axes=[dict(row,additionalEvidenceV122=REPORT,nextScientificStepV122=
           "Evaluate the four models on other calibration targets with independent support and astrometric registration. Keep measured wings and CALSPEC comparisons at identical apertures.")
      if row["id"] in keys else row for row in ledger["axes"]]
assert sum("additionalEvidenceV122" in row for row in axes)==3
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V122_ADDENDUM",axes=axes,
              previousLedgerSha256=LEDGER,knowledgeSha256=saved)
save("rendiconto-v122.json",ledger)
members=("README.md","protocollo.json","misura.py","verifica.py","predizioni.json","riepilogo.json",
         "verifica.json","conoscenza-v122.json","rendiconto-v122.json","consolida.py")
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
