"""Append the prospective evidence and verify both custody copies."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
old, old_h, mirror = map(Path,sys.argv[1:])
OLD_ZIP = "12111e2971ac62d60d0c983d97c07c1e887a191d5f3f07656cb3233f94cbef99"
REPORT = "700917cc4c1b70d4e17402b00c8fbf961104d4fc93b10b9daeabd167a5e10a19"


def pin(raw):
    return sha256(raw).hexdigest()


def encode(obj):
    return (json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def save(name,obj):
    raw=encode(obj)
    with (root/name).open("xb") as output:
        output.write(raw)
    assert (root/name).read_bytes()==raw
    return pin(raw)


prior_knowledge = (old/"conoscenza-v110.json").read_bytes()
prior_ledger = (old/"rendiconto-v110.json").read_bytes()
for path in (old/old_h.name,old_h):
    assert pin(path.read_bytes())==OLD_ZIP
    with ZipFile(path) as archive:
        assert archive.read("conoscenza-v110.json")==prior_knowledge
        assert archive.read("rendiconto-v110.json")==prior_ledger
before = json.loads(prior_knowledge)
ledger = json.loads(prior_ledger)
assert ledger["knowledgeSha256"]==pin(prior_knowledge)
assert len(ledger["axes"])==25 and len(ledger["ownerCriteria"])==19
assert all(x["open"] for x in ledger["axes"]) and ledger["scientificClosuresAdded"]==0
assert not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"]
raw = (root/"riepilogo.json").read_bytes()
assert pin(raw)==REPORT
assert raw==(root/"replay"/"riepilogo.json").read_bytes()
assert (root/"misure.json").read_bytes()==(root/"replay"/"misure.json").read_bytes()
report=json.loads(raw)
verified=json.loads((root/"verifica.json").read_bytes())
assert verified["reportSha256"]==REPORT and verified["primaryEndpointVerified"]
assert report["eligiblePairs"]==report["negativeEligiblePairs"]==8
assert report["oneSidedExactP"]==1/256 and report["directionalReplication"]
assert not report["scientificClosure"] and not report["pixInsightStarted"]
fields=[dict(field=row["field"],night=row["night"],**row["byCCD"][1]) for row in report["fields"]]
record=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V111", parentSha256=pin(prior_knowledge),
            baseVersion=before["baseVersion"],baseDeliverySha256=before["baseDeliverySha256"],
            axis="NOISE_FLUX/3",reportSha256=REPORT,cohortSha256=report["cohortSha256"],
            exactOneSidedP=report["oneSidedExactP"],fields=fields,
            directionalReplication=True,detectorCauseEstablished=False,
            scientificClosures=0,finalKnowledgeAccepted=False)
saved=save("conoscenza-v111.json",record)
axes=[dict(row,additionalEvidenceV111=REPORT,nextScientificStepV111=
           "Separate reference detector, partner detector, pose order, and field position in a predeclared follow-up. Verify the exact native aperture replay independently.")
      if row["id"]=="NOISE_FLUX/3" else row for row in ledger["axes"]]
assert sum("additionalEvidenceV111" in row for row in axes)==1
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V111_ADDENDUM",axes=axes,
              previousLedgerSha256=pin(prior_ledger),knowledgeSha256=saved)
save("rendiconto-v111.json",ledger)
names=["README.md","protocollo-misura.json","finestre.py","acquisisci-gaia.py","misura.py","verifica.py",
       "consolida.py","finestre.json","cataloghi.json","misure.json","riepilogo.json","verifica.json",
       "conoscenza-v111.json","rendiconto-v111.json"]
for row in json.loads((root/"cataloghi.json").read_bytes()):
    for ext,key in (("csv","sha256"),("vot","votableSha256"),("adql","querySha256")):
        name=row["field"]+"."+ext
        assert pin((root/name).read_bytes())==row[key]
        names.append(name)
members={name:(root/name).read_bytes() for name in names}
local=root/mirror.name
with ZipFile(local,"x",ZIP_DEFLATED) as archive:
    for name,raw in members.items():
        archive.writestr(name,raw)
content=local.read_bytes()
with mirror.open("xb") as output:
    output.write(content)
assert mirror.read_bytes()==content
for path in (local,mirror):
    with ZipFile(path) as archive:
        assert archive.namelist()==list(members)
        assert all(archive.read(name)==raw for name,raw in members.items())
receipt=dict(archiveSha256=pin(content),files=len(members),byteIdenticalReplay=True,
             HReadback=True,KHostedVolumeReadback=True,scientificClosures=0)
save("custodia.json",receipt)
print(json.dumps(receipt))
