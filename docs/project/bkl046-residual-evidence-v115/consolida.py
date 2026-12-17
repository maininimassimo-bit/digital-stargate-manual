from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

root=Path(__file__).resolve().parent
old, old_mirror, mirror=map(Path,sys.argv[1:])


def pin(raw):
    return sha256(raw).hexdigest()


def obj(name):
    return json.loads((root/name).read_bytes())


def save(name,value):
    data=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (root/name).open("xb") as stream:
        stream.write(data)
    assert (root/name).read_bytes()==data
    return pin(data)


know=(old/"conoscenza-v114.json").read_bytes()
state=(old/"rendiconto-v114.json").read_bytes()
for source in (old/old_mirror.name,old_mirror):
    assert pin(source.read_bytes())=="d9959f37fe3733187b55f1e039830c1019d973589934d273d84bbaa8eadd563e"
    with ZipFile(source) as archive:
        assert archive.read("conoscenza-v114.json")==know
        assert archive.read("rendiconto-v114.json")==state
base=json.loads(know)
ledger=json.loads(state)
assert ledger["knowledgeSha256"]==pin(know)
assert len(ledger["axes"])==25 and len(ledger["ownerCriteria"])==19
assert all(row["open"] for row in ledger["axes"]) and ledger["scientificClosuresAdded"]==0
assert not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"]
verification=obj("verifica.json")
support=obj("supporto.json")
assert verification["eligibilitySha256"]==pin((root/"eligibilita.json").read_bytes())
assert verification["eligibleNights"]==7 and len(verification["refused"])==4
assert verification["residueSignFlipDidNotAffectCounts"] and verification["foreignFieldRejected"]
assert verification["maximumDisjointSelectionFixturePassed"] and verification["retrospectiveOnly"]
assert not verification["prospectiveCohortSelected"] and support["unusedAdmissibleMetadataMatches"]==0
verification_pin=pin((root/"verifica.json").read_bytes())
support_pin=pin((root/"supporto.json").read_bytes())
new=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V115",parentSha256=pin(know),
         baseVersion=base["baseVersion"],baseDeliverySha256=base["baseDeliverySha256"],
         axis="NOISE_FLUX/3",coverageVerificationSha256=verification_pin,
         metadataSupportSha256=support_pin,eligibleNightsRetrospective=7,
         newCohortSelected=False,scientificClosures=0,finalKnowledgeAccepted=False)
saved=save("conoscenza-v115.json",new)
axes=[dict(row,additionalEvidenceV115=verification_pin,
           nextScientificStepV115="Find a genuinely unobserved cohort under a predeclared design and run the coverage-only gate before computing signed ratios. Keep exact native PixInsight replay within its own review and admission.")
      if row["id"]=="NOISE_FLUX/3" else row for row in ledger["axes"]]
assert sum("additionalEvidenceV115" in row for row in axes)==1
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V115_ADDENDUM",axes=axes,
              previousLedgerSha256=pin(state),knowledgeSha256=saved)
save("rendiconto-v115.json",ledger)
names=("README.md","protocollo.json","proietta.py","seleziona.py","verifica.py","conteggi.json",
       "eligibilita.json","eligibilita-primo.json","verifica.json","supporto.py","supporto.json",
       "conoscenza-v115.json","rendiconto-v115.json","consolida.py")
files={name:(root/name).read_bytes() for name in names}
local=root/mirror.name
with ZipFile(local,"x",ZIP_DEFLATED) as archive:
    for name,data in files.items():
        archive.writestr(name,data)
content=local.read_bytes()
with mirror.open("xb") as target:
    target.write(content)
assert mirror.read_bytes()==content
for source in (local,mirror):
    with ZipFile(source) as archive:
        assert archive.namelist()==list(files)
        assert all(archive.read(name)==raw for name,raw in files.items())
receipt=dict(archiveSha256=pin(content),files=len(files),HReadback=True,KHostedVolumeReadback=True,
             scientificClosures=0)
save("custodia.json",receipt)
print(json.dumps(receipt))
