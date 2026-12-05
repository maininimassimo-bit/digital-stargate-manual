"""Bind the current whole-milestone accounting to verified delivery evidence."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

root=Path(__file__).resolve().parent
prior, scope, stream, aperture, intermediate, mirror=map(Path,sys.argv[1:])
KNOW="0e6199c79d9ea1868ed2d20e2bffba471669dc732878efd2d559de83ca371339"
LEDGER="e7587991c6ec79006b06cadf4cea57114c7cb31483da95cf14b050df122d4eba"
STREAM="0b029846da0412875e26595e2ead8361bc35fcef2c882ec2be95303b9582bdd1"
APERTURE="65f183c61bcaf1f8814522d8af6f88356632c17c6f462a2a5edffeff9c86fe55"


def pin(raw):
    return sha256(raw).hexdigest()


def read(path,expected=None):
    raw=path.read_bytes()
    if expected is not None:
        assert pin(raw)==expected,path
    return json.loads(raw)


def save(name,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (root/name).open("xb") as stream:
        stream.write(raw)
    assert (root/name).read_bytes()==raw
    return pin(raw)


plan=read(root/"piano-matrice.json")
knowledge=read(prior/"conoscenza-v115.json",KNOW)
ledger=read(prior/"rendiconto-v115.json",LEDGER)
old_zip="BKL046-IGAPS-CCD2-prequalifica-v1.zip"
for old in (prior/old_zip,mirror.parent/old_zip):
    assert pin(old.read_bytes())=="e2ad847f54dbeac425104b0f896be86f8b0bba6fe4761bb6a1b9350c208d64ad"
    with ZipFile(old) as archive:
        assert pin(archive.read("conoscenza-v115.json"))==KNOW
        assert pin(archive.read("rendiconto-v115.json"))==LEDGER
assert ledger["knowledgeSha256"]==KNOW and not ledger["finalKnowledgeAccepted"]
assert not ledger["completeGithubTransferVerified"] and ledger["scientificClosuresAdded"]==0
assert ledger["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
    scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
assert len(ledger["axes"])==25 and len({row["id"] for row in ledger["axes"]})==25
assert len(ledger["ownerCriteria"])==19 and len({row["id"] for row in ledger["ownerCriteria"]})==19
inspection=read(root/"ispezione.json")
exact=read(scope/"riscontro.json","9b74b77731d88e5d39a4be7a9666ef378616b3354b9fc2b9ce81018338aae5c6")
local_scope=scope/"BKL046-v571-perimetro-consegna-v1.zip"
for local in (local_scope,mirror.parent/local_scope.name):
    assert pin(local.read_bytes())=="3fe2179e4a605f58d282f3b1f0008ceef4c04c45494111de8d22d2b331c7a2da"
assert not exact["reviewDecisionPresent"] and not exact["rightsForWholeCapsuleVerified"]
assert not inspection["historicalV571Readback"] and inspection["releases"]==inspection["matchingAssets"]==0
assert not inspection["authorizesUpload"]
v1171=read(intermediate/"capsula-verificata.json")
assert v1171["innerSha256"]==knowledge["baseDeliverySha256"]
fascicle=read(stream/"fascicolo.json")
assert fascicle["status"]=="PENDING_INDEPENDENT_REVIEW" and fascicle["subjectSha256"]==STREAM
assert pin((stream/"candidata-v11.zip").read_bytes())==fascicle["archiveSha256"]
verified_aperture=read(aperture/"soggetto-verificato.json")
assert pin((aperture/"launcher-subject.json").read_bytes())==verified_aperture["subjectSha256"]==APERTURE
assert not verified_aperture["canonicalAdmissionRequested"] and not verified_aperture["pixInsightStarted"]
actions=plan["familyActions"]
families={key:[] for key in actions}
for row in ledger["axes"]:
    assert row["open"] and row["closureCriterion"]
    family=row["id"].split("/")[0]
    families[family].append(dict(id=row["id"],title=row["title"],closureCriterion=row["closureCriterion"]))
assert all(families.values())
owners=[]
for row in ledger["ownerCriteria"]:
    assert row["status"]=="NOT_YET_SATISFIED" and row["remaining"]
    owners.append({key:row[key] for key in ("id","status","remaining","responsibility")})
execution=dict(
    schema="BKL046_MILESTONE_EXECUTION_MATRIX_V1",
    evidencePins=dict(ledger=LEDGER,knowledge=KNOW,matrixPlan=pin((root/"piano-matrice.json").read_bytes())),
    coverage=ledger["coverage"],
    families={key:dict(axes=families[key],nextWork=actions[key]) for key in actions},
    ownerCriteria=owners,ownerResponsibilities=dict(Counter(row["responsibility"] for row in owners)),
    distribution=dict(v571=dict(capsuleSha256=exact["capsuleSha256"],knowledgeSha256=exact["knowledgeSha256"],
        disposition="LOCAL_RECOVERABLE_REMOTE_READBACK_ABSENT",historicalObjects=exact["verifiedTopLevelMembers"],
        embeddedReports=exact["embeddedReports"],currentCandidateReleaseCount=inspection["releases"],
        currentCandidateAssetCount=inspection["matchingAssets"],exactDistributionDecisionVerified=False),
        v1171=dict(capsuleSha256=v1171["capsuleSha256"],knowledgeSha256=v1171["innerSha256"],
            disposition="INTERMEDIATE_LOCAL_CAPSULE",finalBaseline=False),
        sequence=plan["legacyDistributionSequence"]),
    native=dict(stream34V11=dict(subjectSha256=STREAM,disposition=fascicle["status"]),
        igapsAperture=dict(subjectSha256=APERTURE,disposition="REPLICA_EVIDENCE_PUBLISHED_INDEPENDENT_REVIEW_PENDING"),
        sequence=plan["nativeReviewSequence"]),
    verifyFinalBaseline=False,verifiedCompleteGithubTransfer=False,nativeAdmissionRequested=False)
matrix_pin=save("matrice.json",execution)
new=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V116",parentSha256=KNOW,
         baseVersion=knowledge["baseVersion"],baseDeliverySha256=knowledge["baseDeliverySha256"],
         matrixSha256=matrix_pin,scientificClosures=0,finalKnowledgeAccepted=False)
saved=save("conoscenza-v116.json",new)
ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V116_ADDENDUM",
              executionMatrixSha256=matrix_pin,previousLedgerSha256=LEDGER,knowledgeSha256=saved)
save("rendiconto-v116.json",ledger)
members=("README.md","piano-matrice.json","ispezione.json","matrice.py","matrice.json",
         "conoscenza-v116.json","rendiconto-v116.json")
data={name:(root/name).read_bytes() for name in members}
local=root/mirror.name
with ZipFile(local,"x",ZIP_DEFLATED) as archive:
    for name,raw in data.items():
        archive.writestr(name,raw)
content=local.read_bytes()
with mirror.open("xb") as out:
    out.write(content)
assert mirror.read_bytes()==content
for file in (local,mirror):
    with ZipFile(file) as archive:
        assert archive.namelist()==list(data)
        assert all(archive.read(name)==raw for name,raw in data.items())
receipt=dict(archiveSha256=pin(content),files=len(data),matrixSha256=matrix_pin,HReadback=True,
             KHostedVolumeReadback=True,axisCount=25,ownerCriteriaCount=19,scientificClosures=0)
save("custodia.json",receipt)
print(json.dumps(receipt))
