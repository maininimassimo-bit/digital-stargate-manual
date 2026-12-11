from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
guardian=runpy.run_path(sys.argv[1])
files=guardian["WindowsFiles"]()
root=guardian["ROOT"]
candidate=Path(r"O:\BKL046-MARS-ZTF-V9-R18-R2-Candidata-Controllore-20261208\candidata\manifest-candidata.json")
output=Path(sys.argv[2])
names=("CURRENT.json","MANIFEST-R4.json","coordinator.py","original-parent-adapter.cjs","ARB-R4.md","RQ-R4.md")

def capture():
    result={}
    with ExitStack() as held:
        for directory in (*reversed(root.parents),root):
            held.enter_context(files.directory(directory))
        for name in names:
            handle,stream=held.enter_context(files.reader(root/name))
            info=files.info(handle,1,guardian["StandardInfo"])
            attr=files.info(handle,0,guardian["BasicInfo"])
            raw=stream.read(1048577)
            assert not attr.attributes&0x410 and not info.directory and not info.delete_pending
            assert info.links==1 and info.size==len(raw) and 0<len(raw)<=1048576
            result[name]=raw
    return result

def digest(raw):
    return sha256(raw).hexdigest()

captured=capture()
assert capture()==captured
hashes={leaf:digest(raw) for leaf,raw in captured.items()}
current=json.loads(captured["CURRENT.json"])
manifest=json.loads(captured["MANIFEST-R4.json"])
assert current["manifestSha256"]==hashes["MANIFEST-R4.json"]
assert len(manifest)==2
for leaf in ("coordinator.py","original-parent-adapter.cjs"):
    rows=[row for row in manifest if Path(row["Path"])==root/leaf]
    assert len(rows)==1 and rows[0]["Hash"].lower()==hashes[leaf]
review_hash=current["reviewedGuardianSha256"]
roles={}
for roll in ("ARB","RQ"):
    name=roll+"-R4.md"
    review=json.loads(captured[name])
    assert current["reviews"][name]["sha256"]==hashes[name]
    assert review["decision"]=="APPROVED" and review["role"]==roll and review["subjectSha256"]==review_hash
    roles[roll]=dict(decision=review["decision"],subjectSha256=review["subjectSha256"],
                     carriedScientificAdmission=review["scientificAdmission"])
pins=json.loads(candidate.read_bytes())["previousPins"]
mars_pins={leaf:pins[key]["sha256"] for key,leaf in (
    ("CURRENT","CURRENT.json"),("MANIFEST-R4","MANIFEST-R4.json"),("coordinator","coordinator.py"),
    ("original-parent-adapter","original-parent-adapter.cjs"))}
assert all(hashes[leaf]==sha for leaf,sha in mars_pins.items())
assert review_hash!=hashes["coordinator.py"]
details=dict(schema="BKL046_CANONICAL_R4_REVIEW_LINK_AUDIT_V1",installedDigest=hashes,
             manifestMatchesInstalled=True,marsCandidateMatchesInstalled=True,
             reviewedGuardianSha256=review_hash,reviewSubjectMatchesInstalledGuardian=False,
             canonicalRoles=roles,scientificAdmissionRequested=False,canonicalStateFilesAccessed=0,
             canonicalFilesChanged=False,pixInsightStarted=False)
with output.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(details,out,sort_keys=True,indent=2)
    out.write("\n")

