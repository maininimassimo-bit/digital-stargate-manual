import base64
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
from subprocess import check_output
import sys
from zipfile import ZipFile

REPO="maininimassimo-bit/digital-stargate-manual"
H=Path("U:/coordinatore-r4-bkl046")
START_COMMIT="0353385a268facc8905a8608ab27f31144a33b56"
START_PATH="docs/project/bkl046-decam-trasferimento-soglia-v303/conoscenza-v303.json"

def digest(data):
    return sha256(data).hexdigest()

def gh(route):
    return json.loads(check_output(["gh","api",route],timeout=25))

def remote(commit,path):
    entry=gh(f"repos/{REPO}/contents/{path}?ref={commit}")
    if entry["encoding"]!="base64":
        entry=gh(f"repos/{REPO}/git/blobs/{entry['sha']}")
    return base64.b64decode(entry["content"])

def archive_name(n):
    if n==292:
        return "BKL046-DECam-Gaia-v292.zip"
    if n==293:
        return "BKL046-DECam-ripetibilita-v293.zip"
    return f"BKL046-DECam-XP-v{n}.zip"

def check(ok,reason):
    if not ok:
        raise ValueError(reason)

def audit(start_commit,start_path):
    commit,path,expected=start_commit,start_path,None
    entries={}
    for n in range(303,291,-1):
        knowledge=remote(commit,path)
        kh=digest(knowledge)
        check(expected is None or kh==expected, f"Predecessor v{n}")
        doc=json.loads(knowledge)
        check(doc["schema"]==f"BKL046_KNOWLEDGE_ADDENDUM_V{n}",path)
        check(doc["production"]["scientificClosures"]==0 and doc["production"]["incompleteFamilies"]==7, path)
        archive=H/archive_name(n)
        archive_hash=digest(archive.read_bytes())
        check(archive_hash==doc["decam"]["archiveSha256"],str(archive))
        with ZipFile(archive) as z:
            names=z.namelist()
            check(len(names)==len(set(names)),"Duplicate zip members")
            reports=tuple(k for k in ("riscontro.json","replica.json") if k in names)
            check(len(reports)==2,"Missing original or replica")
            primary,replica=[z.read(k) for k in reports]
            rh=digest(primary)
            check(primary==replica and rh==doc["decam"]["verificationSha256"],path)
            folder=str(PurePosixPath(path).parent)
            check(remote(commit,f"{folder}/riscontro.json")==primary, "Published report differs")
            candidates=[p for p in names if p in ("incrocia.py","analizza.py","calcola.py","verifica.py")]
            check(len(candidates)==1,"Ambiguous runner")
            runner,=candidates
            check(remote(commit,f"{folder}/{runner}")==z.read(runner),"Published runner differs")
            check(remote(commit,f"{folder}/protocollo.json")==z.read("protocollo.json"),"Published protocol differs")
        entries[str(n)]={"knowledgePath":path,"commit":commit,"knowledgeSha256":kh,"archive":archive.name,
                         "archiveSha256":archive_hash,"verificationSha256":rh,"replicaIdentical":True}
        previous=doc["predecessor"]
        commit,path,expected=previous["commit"],previous["path"],previous["sha256"]
    check(path.endswith("/conoscenza-v291.json") and digest(remote(commit,path))==expected,"v291 anchor differs")
    return {"firstPredecessor":{"commit":commit,"path":path,"sha256":expected},"versions":entries}

if __name__=="__main__":
    result=audit(START_COMMIT,START_PATH)
    result["scope"]="GitHub and H archive byte readback; numerical experiments not rerun by this index verifier."
    result["scientificClosures"]=0
    with Path(sys.argv[1]).open("x", encoding="utf-8",newline="\n") as out:
        out.write(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n")
    print(json.dumps({"versions":len(result["versions"])}))
