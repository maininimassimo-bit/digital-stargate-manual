"""Keep the frozen order cohort and its physical input copies."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
from shutil import copyfileobj
import sys
from zipfile import ZipFile, ZIP_STORED

root=Path(__file__).resolve().parent
old, old_h, mirror=map(Path,sys.argv[1:])
OLD="32dbb82cb1c4f8d2c6e57270cf05f74e6ef7060b0ba255e6ca5d630178a69546"


def obj(name):
    return json.loads((root/name).read_bytes())


def pin(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def write(name,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (root/name).open("xb") as out:
        out.write(raw)
    assert (root/name).read_bytes()==raw
    return sha256(raw).hexdigest()


prior=(old/"conoscenza-v112.json").read_bytes()
state=(old/"rendiconto-v112.json").read_bytes()
for source in (old/old_h.name,old_h):
    assert pin(source)==OLD
    with ZipFile(source) as archive:
        assert archive.read("conoscenza-v112.json")==prior
        assert archive.read("rendiconto-v112.json")==state
base=json.loads(prior)
ledger=json.loads(state)
assert ledger["knowledgeSha256"]==sha256(prior).hexdigest()
assert len(ledger["axes"])==25 and len(ledger["ownerCriteria"])==19
assert all(row["open"] for row in ledger["axes"]) and ledger["scientificClosuresAdded"]==0
assert not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"]
cohort=obj("coorte.json")
assert (root/"coorte.json").read_bytes()==(root/"coorte-replay.json").read_bytes()
inventory=obj("inventario.json")
assert len(inventory["reversedPairs"])==28 and len(inventory["bestOtherFieldMatchesPerNight"])==12
assert not inventory["matchedAcrossNights"] and not inventory["matchedDisjointQuadruples"]
headers=obj("verifica-header.json")
inputs=obj("acquisizione.json")
cohort_pin=pin(root/"coorte.json")
assert inputs["cohortSha256"]==cohort_pin and headers["acquisitionSha256"]==pin(root/"acquisizione.json")
assert headers["framesVerified"]==cohort["frames"]==len(inputs["frames"])==176
assert headers["mapsVerified"]==len(inputs["confidence"])==8
assert headers["pixelArraysRead"]==0 and len(headers["verifiedChronology"])==22
assert len(cohort["nights"])==11 and len(cohort["explicitExclusions"])==1
record=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V113",parentSha256=sha256(prior).hexdigest(),
            baseVersion=base["baseVersion"],baseDeliverySha256=base["baseDeliverySha256"],
            axis="NOISE_FLUX/3",cohortSha256=cohort_pin,inventorySha256=pin(root/"inventario.json"),
            headerVerificationSha256=pin(root/"verifica-header.json"),
            matchedNights=11,frames=176,photometryMeasured=False,scientificClosures=0,
            finalKnowledgeAccepted=False)
saved=write("conoscenza-v113.json",record)
axes=[dict(row,additionalEvidenceV113=cohort_pin,nextScientificStepV113=
           "Measure all frozen matched nights and report the order contrast with field confounding. Keep the prior 2003 result and native replay separate.")
      if row["id"]=="NOISE_FLUX/3" else row for row in ledger["axes"]]
assert sum("additionalEvidenceV113" in row for row in axes)==1
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V113_ADDENDUM",axes=axes,
              previousLedgerSha256=sha256(state).hexdigest(),knowledgeSha256=saved)
write("rendiconto-v113.json",ledger)
names=["README.md","inventario.py","inventario.json","inventario-primo.json","inventario-secondo.json",
       "protocollo.json","congela.py","coorte.json","coorte-replay.json","acquisisci.py","acquisizione.json",
       "verifica-header.py","verifica-header.json","conoscenza-v113.json","rendiconto-v113.json","consolida.py"]
pins={name:pin(root/name) for name in names}
for section,rows in (("frames",inputs["frames"]),("confmap",inputs["confidence"].values())):
    for row in rows:
        member=section+"/"+row["file"]
        assert member not in pins
        pins[member]=row["sha256"]
local=root/mirror.name
with ZipFile(local,"x",ZIP_STORED) as archive:
    for name,digest in pins.items():
        assert pin(root/name)==digest
        archive.write(root/name,name)
with local.open("rb") as source,mirror.open("xb") as target:
    copyfileobj(source,target,1024*1024)
archive_pin=pin(local)
assert pin(mirror)==archive_pin
for path in (local,mirror):
    with ZipFile(path) as archive:
        assert archive.namelist()==list(pins)
        for name,digest in pins.items():
            with archive.open(name) as stream:
                assert file_digest(stream,"sha256").hexdigest()==digest
receipt=dict(archiveSha256=archive_pin,archiveBytes=local.stat().st_size,files=len(pins),
             HReadback=True,KHostedVolumeReadback=True,scientificClosures=0,cohortSha256=cohort_pin)
write("custodia.json",receipt)
print(json.dumps(receipt))
