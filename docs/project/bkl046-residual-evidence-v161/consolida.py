"""Link the live read-only checkpoint to its existing exact native subject."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

root, previous, mirror = map(Path, sys.argv[1:])
prior_archive="c5152a46a1fdc1a245fee74bac9e1eced1fc2c87646f3ed406a8e1752ea930c8"
prior_knowledge="cb63f8b1da9d9ddc8597a3483c738d5c2840c68b97a5b858d8bdc9ae85ce5aac"
prior_ledger="d0679b74800e00f5a487d06ae70b86f3c084654cc8bd08299ff19e1077a6237f"
prior_name="BKL046-IC1805-Finkbeiner-confronto-v1.zip"
out_name="BKL046-Stream34-riscontro-operativo-v1.zip"
archive_pin="e23818ac9858c00a6fd113764e22e1db203a2fd5c4b12c5cacc2b677a0bdf367"
subject="0b029846da0412875e26595e2ead8361bc35fcef2c882ec2be95303b9582bdd1"
node_pin="66e43517e90be6151a17e2e739f001501a582214938477886281dd31113ffe54"


def digest(raw):
    return sha256(raw).hexdigest()


def pinned(path, expected):
    raw=path.read_bytes()
    assert digest(raw)==expected
    return json.loads(raw)


def put(name, data):
    raw=(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    path=root/name
    if not path.exists():
        with path.open("xb") as out:
            out.write(raw)
    assert path.read_bytes()==raw
    return digest(raw)


def main():
    for loc in (previous/prior_name,mirror/prior_name):
        with loc.open("rb") as f:
            assert file_digest(f,"sha256").hexdigest()==prior_archive
        with ZipFile(loc) as z:
            assert digest(z.read("conoscenza-v160.json"))==prior_knowledge
            assert digest(z.read("rendiconto-v160.json"))==prior_ledger
    base=pinned(previous/"conoscenza-v160.json",prior_knowledge)
    ledger=pinned(previous/"rendiconto-v160.json",prior_ledger)
    assert len(ledger["axes"])==25 and all(a["open"] for a in ledger["axes"])
    assert len(ledger["ownerCriteria"])==19 and ledger["scientificClosuresAdded"]==0
    path=root/"riscontro-locale.json"
    source=path.read_bytes()
    state=json.loads(source)
    assert state["subjectSha256"]==subject and state["archiveSha256"]==archive_pin
    assert state["archiveMembersVerified"]==70 and state["nativeExecutions"]==state["scientificClosures"]==0
    assert not state["admissionRequested"]
    assert state["approvalLanesInspected"]==dict(adjacentFiles=[],authenticatedApprovalsVerified=False)
    checks=state["checks"]
    assert set(checks)=={"runtime","inputs","coordinator","studyRegistry","hostMemory","pixInsightInventory","publisherObservation"}
    assert all(row["status"]=="OK" for row in checks.values())
    memory=checks["hostMemory"]["value"]
    assert not memory["continuousMemoryBoundAttested"] and not memory["nativeAdmissionGranted"]
    assert memory["availablePhysicalBytes"]>=memory["minimumAvailablePhysicalBytes"]==8<<30
    assert memory["availableCommitBytes"]>=memory["minimumAvailableCommitBytes"]==12<<30
    assert checks["inputs"]["value"]==dict(files=8,bytes=139469422,oneShotPresentAtRead=False)
    assert checks["pixInsightInventory"]["value"]["count"]==0
    assert not checks["coordinator"]["value"]["activePresentAtRead"]
    assert len(checks["coordinator"]["value"]["files"])==6 and len(checks["runtime"]["value"])==4
    channels=pinned(root/"canali.json",digest((root/"canali.json").read_bytes()))
    assert channels["node"]["sha256"]==node_pin and channels["node"]["matchesCandidate"]
    assert channels["matchingGitHubEntries"]=={"586":[],"648":[]}
    report=dict(schema="BKL046_STREAM34_V11_CURRENT_READINESS_V1",subjectSha256=subject,
                verifierReportSha256=digest(source), archiveSha256=archive_pin,
                observedMemoryUtc=memory["observedAtUtc"], availablePhysicalBytes=memory["availablePhysicalBytes"],
                availableCommitBytes=memory["availableCommitBytes"], currentVerifiedInputs=8,
                packageMembersVerified=70, verifiedCoordinatorFiles=6,
                nodeVerified=channels["node"], runtimeFiles=checks["runtime"]["value"],
                matchingAppearingGitHubEntries=channels["matchingGitHubEntries"],
                independentApprovalMaterialVerified=False, eligibleToRequestAdmission=False,
                nativeAdmissionRequested=False, nativeExecutions=0, scientificClosures=0)
    report_sha=put("riepilogo.json",report)
    keys={"CFA_DITHER_DRIZZLE/3","CFA_DITHER_DRIZZLE/4","VERSION_BACKEND/1","VERSION_BACKEND/2"}
    knowledge=put("conoscenza-v161.json",dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V161",baseVersion=base["baseVersion"],
        baseDeliverySha256=base["baseDeliverySha256"],parentSha256=prior_knowledge,
        axes=sorted(keys),reportSha256=report_sha,nativePreflightRechecked=True,
        authenticatedAuthorityPending=True,scientificClosures=0,finalKnowledgeAccepted=False))
    for item in ledger["axes"]:
        if item["id"] in keys:
            item["additionalEvidenceV161"]=report_sha
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V161_ADDENDUM",previousLedgerSha256=prior_ledger,
                  knowledgeSha256=knowledge)
    put("rendiconto-v161.json",ledger)
    names=("README.md","consolida.py","riepilogo.json","conoscenza-v161.json","rendiconto-v161.json",
           "riscontro-locale.json","canali.json")
    files={name:(root/name).read_bytes() for name in names}
    local=root/out_name
    target=mirror/out_name
    if not local.exists():
        with ZipFile(local,"x",ZIP_DEFLATED) as z:
            for name,content in files.items():
                z.writestr(name,content)
    raw=local.read_bytes()
    if not target.exists():
        with target.open("xb") as file:
            file.write(raw)
    assert target.read_bytes()==raw
    for part in (local,target):
        with ZipFile(part) as z:
            assert z.namelist()==list(files)
            assert all(z.read(name)==content for name,content in files.items())
    summary=dict(reportSha256=report_sha,archiveSha256=digest(raw),files=len(files),
                 HReadback=True,KHostedVolumeReadback=True,scientificClosures=0)
    put("custodia.json",summary)
    print(json.dumps(summary))


if __name__=="__main__":
    main()
