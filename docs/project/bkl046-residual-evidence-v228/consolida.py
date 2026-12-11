from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

here=Path(__file__).resolve().parent
o=Path("O:/")
u=Path("U:/coordinatore-r4-bkl046")
build=o/"BKL046-Drizzle-candidata-centrata-v1"
prior=o/"BKL046-Drizzle-consegna-v227"
pin="0f26069d30a285bf6ea485ce0a411a034d98d03403ef4c7fe9f525994d59ce47"
archives={
    "candidate":(build/"build-a/launcher-candidate.zip", "BKL046-Drizzle-candidata-centrata-v1.zip",
                 "e7a170f07ab0d0aa616bdb52cb61111bbb597033e9c20ae3092a89340b9e158b"),
    "review-dossier":(build/"BKL046-Drizzle-candidata-centrata-v1-dossier.zip","BKL046-Drizzle-candidata-centrata-v1-dossier.zip",
                      "c9a85687cc728fa97937c362abb498dd4a3574ff969f927fa0e7fa6b9c1613bc"),
}
base={
    "terminal-notice":("segnale","7a3d1480d253b93b89930d7fe0bbe4aa89fc49b5f418f7d7c13b936e0d16d727"),
    "supervisor-session":("sessione","c7edf54089ad207b6de1bf8bced085ee39c9512bcbcac473ecb88d5a9c5362a8"),
    "original-parent":("padre","e137d490988296bac069e9adc3bd5317051be91a6e6f9abe0c2439dc83987ed0"),
    "isolated-coordinator":("rilascio","40f9fa96ab0f9146c01a2e357f276f3dd90df7eadd699dffab8ba816b41106f5"),
}
for label,(tag,digest) in base.items():
    stem=f"BKL046-Drizzle-fase-B-{tag}-v1"
    archives[label]=(o/stem/(stem+".zip"),stem+".zip",digest)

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
        assert len(archive.namelist())==len(spec["memberSha256"])+1==76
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
    ev=write("evidence.json",dict(schema="BKL046_DRIZZLE_CENTERED_REVIEW_CANDIDATE_V1",
        operation=checks["operation"],subjectSha256=pin,artifacts=artifacts,verification=checks,
        exactReviewsRecorded=False,interactiveProviderQualified=False,scientificClosures=0))
    prev=(prior/"conoscenza-v227.json").read_bytes()
    ledger_raw=(prior/"rendiconto-v227.json").read_bytes()
    ledger=json.loads(ledger_raw)
    assert ledger["knowledgeSha256"]==h(prev) and len(ledger["axes"])==25 and len(ledger["ownerCriteria"])==19
    axes=("CFA_DITHER_DRIZZLE/3","VERSION_BACKEND/2")
    knowledge=write("conoscenza-v228.json",dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V228",
        parentSha256=h(prev),baseVersion=json.loads(prev)["baseVersion"],evidenceSha256=ev,axes=axes,
        finalKnowledgeAccepted=False,scientificClosures=0))
    for axis in ledger["axes"]:
        if axis["id"] in axes:
            axis["additionalEvidenceV228"]=ev
            axis["nextScientificStepV228"]="Obtain exact ARB and RQ, qualify the target provider, and run separately admitted native Drizzle controls on DSG-Shared."
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V228_ADDENDUM",
                  previousLedgerSha256=h(ledger_raw),knowledgeSha256=knowledge)
    write("rendiconto-v228.json",ledger)
    files.update({leaf:(here/leaf).read_bytes() for leaf in
                  ("README.md","evidence.json","conoscenza-v228.json","rendiconto-v228.json","consolida.py")})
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
