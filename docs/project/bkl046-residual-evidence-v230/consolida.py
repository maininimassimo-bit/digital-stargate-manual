from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

here=Path(__file__).resolve().parent
o=Path("O:/")
u=Path("U:/coordinatore-r4-bkl046")
build=o/"BKL046-Drizzle-candidata-centrata-v3"
prior=o/"BKL046-Drizzle-consegna-v229"
pin="1055b934c0137f535fafb88d8beb5c1206ed74b315057066b9793d8fb9eecdb0"
archives={
    "candidate":(build/"build-a/launcher-candidate.zip", "BKL046-Drizzle-candidata-centrata-v3.zip",
                 "3a1af8d3264df79f9964ca39df24aa505513fffc0fbd5846858c45b64a9839e3"),
    "review-dossier":(build/"BKL046-Drizzle-candidata-centrata-v3-dossier.zip","BKL046-Drizzle-candidata-centrata-v3-dossier.zip",
                      "69ee7da6584c7382bdc110d74d24d1b5806eb5a4ba7222e8746c14961b915395"),
}
name="BKL046-Drizzle-fase-B-prontezza-testo-v1"
archives["provider-readiness"]=(o/name/(name+".zip"),name+".zip",
    "9b07612da8bb45a76fb48ddb494e3e31bd2577ef87bde13d11451b3dee8151f0")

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
    replay=json.loads((here/"replay-candidata.json").read_bytes())
    assert replay["manifestSha256"]==pin and replay["windowsUiaRead"] and replay["signedTextAndFrame"]
    assert replay["deployedCandidateMembers"]==76 and not replay["computerUseUsed"]
    assert replay["scientificClosures"]==0 and replay["pixInsightStarts"]==0
    ev=write("evidence.json",dict(schema="BKL046_DRIZZLE_CENTERED_REVIEW_CANDIDATE_V3",
        operation=checks["operation"],subjectSha256=pin,artifacts=artifacts,verification=checks,replayFromCandidate=replay,
        supersedesSubjectSha256="8b9be3c278d4b6617f3c310a514d1be37c46bfd4327334ed98ae6668009c1341",
        exactReviewsRecorded=False,interactiveProviderQualified=False,computerUseInitializationWindowsError=3,scientificClosures=0))
    prev=(prior/"conoscenza-v229.json").read_bytes()
    ledger_raw=(prior/"rendiconto-v229.json").read_bytes()
    ledger=json.loads(ledger_raw)
    assert ledger["knowledgeSha256"]==h(prev) and len(ledger["axes"])==25 and len(ledger["ownerCriteria"])==19
    axes=("CFA_DITHER_DRIZZLE/3","VERSION_BACKEND/2")
    knowledge=write("conoscenza-v230.json",dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V230",
        parentSha256=h(prev),baseVersion=json.loads(prev)["baseVersion"],evidenceSha256=ev,axes=axes,
        finalKnowledgeAccepted=False,scientificClosures=0))
    for axis in ledger["axes"]:
        if axis["id"] in axes:
            axis["additionalEvidenceV230"]=ev
            axis["nextScientificStepV230"]="Obtain exact ARB and RQ, qualify the target provider, and run separately admitted native Drizzle controls on DSG-Shared."
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V230_ADDENDUM",
                  previousLedgerSha256=h(ledger_raw),knowledgeSha256=knowledge)
    write("rendiconto-v230.json",ledger)
    files.update({leaf:(here/leaf).read_bytes() for leaf in
                  ("README.md","evidence.json","conoscenza-v230.json","rendiconto-v230.json","consolida.py","riproduci.py","replay-candidata.json")})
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
