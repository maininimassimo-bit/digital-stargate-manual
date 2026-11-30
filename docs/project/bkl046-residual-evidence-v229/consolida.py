from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

here=Path(__file__).resolve().parent
o=Path("O:/")
u=Path("U:/coordinatore-r4-bkl046")
build=o/"BKL046-Drizzle-candidata-centrata-v2"
prior=o/"BKL046-Drizzle-consegna-v228"
pin="8b9be3c278d4b6617f3c310a514d1be37c46bfd4327334ed98ae6668009c1341"
archives={
    "candidate":(build/"build-a/launcher-candidate.zip", "BKL046-Drizzle-candidata-centrata-v2.zip",
                 "2b49d6a61c7e9c1b8d5840c613057382986f21d15559eaff3c34e5cd10699606"),
    "review-dossier":(build/"BKL046-Drizzle-candidata-centrata-v2-dossier.zip","BKL046-Drizzle-candidata-centrata-v2-dossier.zip",
                      "22512352f971858bd88cf468b2e388d1b1e47fed4531c28a2b60f001b61fb331"),
}
name="BKL046-Drizzle-fase-B-lettura-peer-v1"
archives["provider-evidence"]=(o/name/(name+".zip"),name+".zip",
    "1e4855963f9533a2ca8800a0bb073a7b79cf1e05c089975f665fd8f34b4f2a5c")

def h(raw):
    return sha256(raw).hexdigest()

def write(name,data):
    raw=(json.dumps(data,sort_keys=True,indent=2)+"\n").encode()
    with (here/name).open("xb") as stream:
        stream.write(raw)
    return h(raw)

def verify_candidate(raw,expected):
    with ZipFile(BytesIO(raw)) as archive:
        manifest=archive.read("subject.json")
        assert h(manifest)==expected
        spec=json.loads(manifest)
        assert spec["operation"]=="BKL046_DRIZZLE_CENTERED_DSG_SHARED_001"
        assert len(archive.namelist())==len(spec["memberSha256"])+1==77
        for name,digest in spec["memberSha256"].items():
            assert h(archive.read(name))==digest,name

def assemble():
    files={}
    artifacts={}
    for key,(source,mirror,digest) in archives.items():
        raw=source.read_bytes()
        assert h(raw)==digest and (u/mirror).read_bytes()==raw,key
        leaf=f"artifacts/{key}.zip"
        files[leaf]=raw
        artifacts[key]=dict(path=leaf,sha256=digest,bytes=len(raw))
    verify_candidate(files[artifacts["candidate"]["path"]],pin)
    verified=(build/"verifica.json").read_bytes()
    assert verified==(build/"verifica-replay.json").read_bytes()
    checks=json.loads(verified)
    assert checks["subjectSha256"]==pin and checks["operatorVerifiedAllMembers"]
    assert checks["bootstrapValidatedComponents"]==40 and not checks["realPolicyInstalled"]
    assert checks["scientificClosures"]==checks["nativeAdmissionsRequested"]==checks["pixInsightStarts"]==0
    ev=write("evidence.json",dict(schema="BKL046_DRIZZLE_CENTERED_REVIEW_CANDIDATE_V2",
        operation=checks["operation"],subjectSha256=pin,artifacts=artifacts,verification=checks,
        supersedesSubjectSha256="0f26069d30a285bf6ea485ce0a411a034d98d03403ef4c7fe9f525994d59ce47",
        exactReviewsRecorded=False,interactiveProviderQualified=False,computerUseInitializationWindowsError=3,scientificClosures=0))
    prev=(prior/"conoscenza-v228.json").read_bytes()
    ledger_raw=(prior/"rendiconto-v228.json").read_bytes()
    ledger=json.loads(ledger_raw)
    assert ledger["knowledgeSha256"]==h(prev) and len(ledger["axes"])==25 and len(ledger["ownerCriteria"])==19
    axes=("CFA_DITHER_DRIZZLE/3","VERSION_BACKEND/2")
    knowledge=write("conoscenza-v229.json",dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V229",
        parentSha256=h(prev),baseVersion=json.loads(prev)["baseVersion"],evidenceSha256=ev,axes=axes,
        finalKnowledgeAccepted=False,scientificClosures=0))
    for axis in ledger["axes"]:
        if axis["id"] in axes:
            axis["additionalEvidenceV229"]=ev
            axis["nextScientificStepV229"]="Obtain exact ARB and RQ, qualify the target provider, and run separately admitted native Drizzle controls on DSG-Shared."
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V229_ADDENDUM",
                  previousLedgerSha256=h(ledger_raw),knowledgeSha256=knowledge)
    write("rendiconto-v229.json",ledger)
    files.update({leaf:(here/leaf).read_bytes() for leaf in
                  ("README.md","evidence.json","conoscenza-v229.json","rendiconto-v229.json","consolida.py")})
    target=here/(here.name+".zip")
    with ZipFile(target,"x") as z:
        for leaf,raw in sorted(files.items()):
            z.writestr(ZipInfo(leaf),raw,compress_type=ZIP_DEFLATED,compresslevel=9)
    packet=target.read_bytes()
    with (u/target.name).open("xb") as stream:
        stream.write(packet)
    assert (u/target.name).read_bytes()==packet
    with ZipFile(u/target.name) as z:
        assert {leaf:z.read(leaf) for leaf in z.namelist()}==files
    print(h(packet))

if __name__=="__main__":
    assemble()
