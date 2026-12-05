from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

root=Path(__file__).resolve().parent
previous, mirror=map(Path,sys.argv[1:])
KNOW="593a73bd8e9cc6b0d4b877903481ed13c320afb9a77a431276e94d9218aaa96d"
LEDGER="6e09bba67a3eeab659973057a08b43b820e6bea72ba4c702f8752ec3e8d3f590"
REPORT="b25de31a4309560bf89add8be302490e71da51a5b290b314293e933b64a4f117"


def pin(raw):
    return sha256(raw).hexdigest()


def save(name,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (root/name).open("xb") as stream:
        stream.write(raw)
    assert (root/name).read_bytes()==raw
    return pin(raw)


for path in (previous/"BKL046-GD153-PSF-CALSPEC-v1.zip",mirror.parent/"BKL046-GD153-PSF-CALSPEC-v1.zip"):
    assert pin(path.read_bytes())=="995a6b946622ebfa863e462ae52d5ee2214585920f75a2bbfafdc7c6b0b53176"
    with ZipFile(path) as archive:
        assert pin(archive.read("conoscenza-v120.json"))==KNOW
        assert pin(archive.read("rendiconto-v120.json"))==LEDGER
know=(previous/"conoscenza-v120.json").read_bytes()
state=(previous/"rendiconto-v120.json").read_bytes()
assert pin(know)==KNOW and pin(state)==LEDGER
base=json.loads(know)
ledger=json.loads(state)
assert ledger["knowledgeSha256"]==KNOW and len(ledger["axes"])==25 and len(ledger["ownerCriteria"])==19
assert all(row["open"] for row in ledger["axes"]) and ledger["scientificClosuresAdded"]==0
assert not ledger["finalKnowledgeAccepted"] and not ledger["completeGithubTransferVerified"]
verified_raw=(root/"verifica.json").read_bytes()
assert pin(verified_raw)==REPORT
verified=json.loads(verified_raw)
assert len(verified["rows"])==20 and verified["narrowReplayVerified"]
assert not verified["scientificClosure"] and not verified["absoluteCenterTruth"]
assert verified["gaiaSeedDiagnostic"]["seedsOutsideExpandedSquare"]==20
for band in verified["byBand"].values():
    for mode in ("circular","elliptic"):
        assert band[mode]["selectedOutsideNarrow"]==0 and band[mode]["trainingImproved"]==0
        assert band[mode]["narrowWingMedianAbs"]==band[mode]["expandedWingMedianAbs"]
assert (root/"narrow"/"predizioni.json").read_bytes()==(root/"expanded"/"predizioni.json").read_bytes()
plan=json.loads((root/"disegno.json").read_bytes())
keys=set(plan["axes"])
assert keys=={"PSF_PIXEL/1","PSF_PIXEL/2","FILTER_COLOR/3"}
new=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V121",parentSha256=KNOW,
         baseVersion=base["baseVersion"],baseDeliverySha256=base["baseDeliverySha256"],
         axes=sorted(keys),reportSha256=REPORT,diagnostics=verified["byBand"],gaiaSeedDiagnostic=verified["gaiaSeedDiagnostic"],
         observedTargets=1,scientificClosures=0,finalKnowledgeAccepted=False)
saved=save("conoscenza-v121.json",new)
axes=[dict(row,additionalEvidenceV121=REPORT,nextScientificStepV121=
           "Compare an empirical focus-dependent ePSF on the exact held-out GD153 wings. Establish a detector-to-Gaia registration from suitable independent sources before absolute centroid scoring.")
      if row["id"] in keys else row for row in ledger["axes"]]
assert sum("additionalEvidenceV121" in row for row in axes)==3
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V121_ADDENDUM",axes=axes,
              previousLedgerSha256=LEDGER,knowledgeSha256=saved)
save("rendiconto-v121.json",ledger)
members=("README.md","disegno.json","misura.py","verifica.py","verifica.json","conoscenza-v121.json",
         "rendiconto-v121.json","consolida.py",*(f"{role}/{name}" for role in ("narrow","expanded")
         for name in ("protocollo.json","riepilogo.json","predizioni.json")))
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
             identicalPredictionsAcrossRanges=True,scientificClosures=0)
save("custodia.json",receipt)
print(json.dumps(receipt))
