from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

root=Path(__file__).resolve().parent
previous, mirror=map(Path,sys.argv[1:])
KNOW="c15c4103e6ae035a90d17c7e9ac9208fe8c8ead1361e6f6be9b897c5a15914e5"
LEDGER="68022bf66c6d1c72842ef061300d18ceb279094bc6b2fb8a7646f80ec6023a81"
REPORT="a72273eea3e56aab3ff726e03aa5f0cd94da012ceb03950936f521bb09d9566a"


def pin(raw):
    return sha256(raw).hexdigest()


def save(name,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (root/name).open("xb") as stream:
        stream.write(raw)
    assert (root/name).read_bytes()==raw
    return pin(raw)


for path in (previous/"BKL046-PSF-ellittica-fuori-griglia-v1.zip",mirror.parent/"BKL046-PSF-ellittica-fuori-griglia-v1.zip"):
    assert pin(path.read_bytes())=="cdae6ca323c5e76de3d63220ae6d49f976bd0adc9ee3c7a5cbe8d1cdb6ba75dc"
    with ZipFile(path) as archive:
        assert pin(archive.read("conoscenza-v118.json"))==KNOW
        assert pin(archive.read("rendiconto-v118.json"))==LEDGER
know=(previous/"conoscenza-v118.json").read_bytes()
state=(previous/"rendiconto-v118.json").read_bytes()
assert pin(know)==KNOW and pin(state)==LEDGER
base=json.loads(know)
ledger=json.loads(state)
assert ledger["knowledgeSha256"]==KNOW and len(ledger["axes"])==25 and len(ledger["ownerCriteria"])==19
assert all(row["open"] for row in ledger["axes"]) and ledger["scientificClosuresAdded"]==0
assert not ledger["finalKnowledgeAccepted"] and not ledger["completeGithubTransferVerified"]
report=(root/"riepilogo.json").read_bytes()
verified=json.loads((root/"verifica.json").read_bytes())
assert pin(report)==verified["reportSha256"]==REPORT
assert verified["pairs"]==11 and verified["visits"]==4 and verified["heldoutPixels"]==66 and verified["byteIdenticalReplay"]
assert verified["targets"]==1 and not verified["scientificClosure"]
plan=json.loads((root/"protocollo.json").read_bytes())
keys=set(plan["axes"])
assert keys=={"PSF_PIXEL/1","PSF_PIXEL/2"}
new=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V119",parentSha256=KNOW,
         baseVersion=base["baseVersion"],baseDeliverySha256=base["baseDeliverySha256"],
         axes=sorted(keys),reportSha256=REPORT,diagnostics=verified["verifiedBands"],
         observedTargets=1,scientificClosures=0,finalKnowledgeAccepted=False)
saved=save("conoscenza-v119.json",new)
axes=[dict(row,additionalEvidenceV119=REPORT,nextScientificStepV119=
           "Add observational targets with independent absolute flux and centroid references. Keep predictive pixel tests and native results separate.")
      if row["id"] in keys else row for row in ledger["axes"]]
assert sum("additionalEvidenceV119" in row for row in axes)==2
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V119_ADDENDUM",axes=axes,
              previousLedgerSha256=LEDGER,knowledgeSha256=saved)
save("rendiconto-v119.json",ledger)
members=("README.md","protocollo.json","misura.py","verifica.py","predizioni.json","riepilogo.json",
         "verifica.json","conoscenza-v119.json","rendiconto-v119.json","consolida.py")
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
