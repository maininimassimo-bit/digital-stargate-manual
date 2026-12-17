"""Publish the outcome while preserving the original eligibility and custody."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

root=Path(__file__).resolve().parent
previous, source_archive_h, mirror=map(Path,sys.argv[1:])


def pin(raw):
    return sha256(raw).hexdigest()


def save(name,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (root/name).open("xb") as stream:
        stream.write(raw)
    assert (root/name).read_bytes()==raw
    return pin(raw)


know=(previous/"conoscenza-v113.json").read_bytes()
ledger_bytes=(previous/"rendiconto-v113.json").read_bytes()
prior_pinned="19be23625a9376e3780f0fe6215a6ecfc74239b34a231f3c68a29a861a61bf18"
ledger_pinned="b60f4c880475286a3a6b6ecde5cd19af95018213f315dfafdee262fe7fea1b28"
assert pin(know)==prior_pinned and pin(ledger_bytes)==ledger_pinned
for source in (previous/source_archive_h.name,source_archive_h):
    with ZipFile(source) as archive:
        assert archive.read("conoscenza-v113.json")==know
        assert archive.read("rendiconto-v113.json")==ledger_bytes
before=json.loads(know)
ledger=json.loads(ledger_bytes)
assert ledger["knowledgeSha256"]==prior_pinned
assert len(ledger["axes"])==25 and len(ledger["ownerCriteria"])==19
assert all(row["open"] for row in ledger["axes"]) and ledger["scientificClosuresAdded"]==0
assert not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"]
raw=(root/"riepilogo.json").read_bytes()
details=(root/"misure.json").read_bytes()
assert raw==(root/"replay"/"riepilogo.json").read_bytes()
assert details==(root/"replay"/"misure.json").read_bytes()
report=json.loads(raw)
verification=json.loads((root/"verifica.json").read_bytes())
assert verification["reportSha256"]==pin(raw) and verification["verifiedFromApertureRows"]
assert report["detailsSha256"]==pin(details) and len(report["nights"])==11
assert len(json.loads(details))==22 and report["cohortSha256"]==before["cohortSha256"]
assert not report["scientificClosure"] and not report["pixInsightStarted"]
assert report["eligibleNights"]==verification["eligibleNights"]
assert report["positiveEligibleNights"]==verification["positiveEligibleNights"]
assert report["oneSidedExactP"]==verification["oneSidedExactP"]
if report["eligibleNights"]!=11:
    assert report["oneSidedExactP"] is None and not report["promoteDirectionalContrast"]
assert pin(raw)=="73542e51b61791b6504a7bfec42a28bb310d7b552521b4e66057d3db44762c48"
gaia=json.loads((root/"verifica-gaia.json").read_bytes())
assert [row["field"] for row in gaia["rectangles"]]==["5080","5124","5126"]
assert all(row["exactUnionVerified"] for row in gaia["rectangles"])
value=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V114",parentSha256=prior_pinned,
           baseVersion=before["baseVersion"],baseDeliverySha256=before["baseDeliverySha256"],
           axis="NOISE_FLUX/3",reportSha256=pin(raw),cohortSha256=report["cohortSha256"],
           frozenNights=11,eligibleNights=report["eligibleNights"],
           positiveEligibleNights=report["positiveEligibleNights"],
           exactOneSidedP=report["oneSidedExactP"],scope="Matched night, different field, long exposures.",
           scientificClosures=0,finalKnowledgeAccepted=False)
saved=save("conoscenza-v114.json",value)
axes=[dict(row,additionalEvidenceV114=pin(raw),
           nextScientificStepV114="Separate chronology from field and detector geometry, and qualify aperture coverage before unblinding a new confirmatory cohort.")
      if row["id"]=="NOISE_FLUX/3" else row for row in ledger["axes"]]
assert sum("additionalEvidenceV114" in row for row in axes)==1
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V114_ADDENDUM",axes=axes,
              previousLedgerSha256=ledger_pinned,knowledgeSha256=saved)
save("rendiconto-v114.json",ledger)
names=["README.md","protocollo-misura.json","finestre.py","acquisisci-gaia.py","recupera-gaia.py","verifica-gaia.py","verifica-gaia.json","misura.py","verifica.py",
       "consolida.py","finestre.json","cataloghi.json","misure.json","riepilogo.json","verifica.json",
       "conoscenza-v114.json","rendiconto-v114.json"]
for item in json.loads((root/"cataloghi.json").read_bytes()):
    if item.get("reason")=="NO_BACKGROUND_WINDOWS":
        assert item["rows"]==0
        continue
    for part in item.get("partitionedRectangles",[]):
        for key,digest in (("adql","querySha256"),("votable","votableSha256")):
            assert pin((root/part[key]).read_bytes())==part[digest]
            names.append(part[key])
    for ext,key in (("csv","sha256"),("vot","votableSha256"),("adql","querySha256")):
        if key not in item:
            assert ext=="vot" and item["partitionedRectangles"]
            continue
        filename=item["field"]+"."+ext
        assert pin((root/filename).read_bytes())==item[key]
        names.append(filename)
members={name:(root/name).read_bytes() for name in names}
local=root/mirror.name
with ZipFile(local,"x",ZIP_DEFLATED) as archive:
    for name,content in members.items():
        archive.writestr(name,content)
content=local.read_bytes()
with mirror.open("xb") as output:
    output.write(content)
assert mirror.read_bytes()==content
for path in (local,mirror):
    with ZipFile(path) as archive:
        assert archive.namelist()==list(members)
        assert all(archive.read(name)==raw for name,raw in members.items())
receipt=dict(archiveSha256=pin(content),files=len(members),HReadback=True,KHostedVolumeReadback=True,
             primaryEndpointIndependentlyChecked=True,byteIdenticalReplay=True,scientificClosures=0)
save("custodia.json",receipt)
print(json.dumps(receipt))
