"""Bind the reviewed-scope candidate to the real subject v3 for offline replay."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

O=Path("O:/")
OLDER=O/"BKL046-MARS-ZTF-Ingresso-PJSR-v8-20261207"
SUBJECT=O/"BKL046-MARS-ZTF-soggetto-scientifico-v3-20261206/soggetto-v3.json"
PIN="8a623acba18e66d871d2691283ef4d70c71a424dfff0c42b1fae21c7556fd6e9"
LEGACY="4ed8b8d81306b071e700f0930575e7e0de1830f3b28c3963a3c4a3817c5a2994"


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,expected):
    raw=path.read_bytes()
    if digest(raw)!=expected:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def once(text,before,after):
    if text.count(before)!=1:
        raise ValueError(f"Anchor differs: {before!r}")
    return text.replace(before,after)


def assemble(root):
    subject=read(SUBJECT,PIN)
    document=json.loads(subject)
    if (document["operation"]!="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC" or
        document["nativeExecutionAuthority"] or document["nativeAcceptanceLimitsApproved"] or
        document["scientificClosures"]):
        raise ValueError("Unexpected subject scope")
    verified={}
    for role,info in document["sourceEvidence"].items():
        raw=read(Path(info["path"]),info["sha256"])
        if len(raw)!=info["size"]:
            raise ValueError(f"Length differs: {role}")
        verified[role]=dict(sha256=info["sha256"],bytes=len(raw))
    read(OLDER/"prepara.py","289b01270281d984bcdbcb7db7862ecb63bbc4f17040f23f5335918fbdc3bc96")
    previous=sys.argv
    try:
        sys.argv=[str(OLDER/"prepara.py"),str(root)]
        runpy.run_path(str(OLDER/"prepara.py"))
    finally:
        sys.argv=previous
    candidate=read(root/"candidata-pjsr.js","c061b6413ce82280da47af64842f8ffcb651dd1bf712b5fc10b9387b6c849d78").decode()
    candidate=once(candidate,LEGACY,PIN)
    candidate=once(candidate,'    const endpoint=plan.xspdEndpoint;',
                   f'    if (!plan.scope || plan.scope.subjectSha256!=="{PIN}")\n'
                   '        throw Error("ZTF_PJSR_ENTRY_SUBJECT");\n'
                   '    const endpoint=plan.xspdEndpoint;')
    (root/"candidata-pjsr.js").write_bytes(candidate.encode())
    client=(root/"ponte.cjs").read_text(encoding="utf-8")
    (root/"ponte.cjs").write_bytes(once(client,LEGACY,PIN).encode())
    parent=(root/"collauda.py").read_text(encoding="utf-8")
    (root/"collauda.py").write_bytes(parent.replace(LEGACY,PIN).encode())
    report=dict(schema="BKL046_MARS_ZTF_PJSR_SUBJECT_V9_PREPARATION",
                subjectSha256=PIN,legacyFixtureSha256=LEGACY,candidateSha256=digest(candidate.encode()),
                evidence=verified,authorityGranted=False,nativeAcceptanceLimitsApproved=False,
                nativeExecutions=0,admissionRequested=False)
    (root/"subject-pins.json").write_bytes((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    (root/"subject-v3.json").write_bytes(subject)

if __name__=="__main__":
    assemble(Path(sys.argv[1]))
