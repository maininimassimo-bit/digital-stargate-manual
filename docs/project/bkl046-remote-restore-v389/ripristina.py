"""Restore and reproduce the bounded v389 knowledge increment from GitHub."""
import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1,sha256
import json
from pathlib import Path,PurePosixPath
import subprocess
import sys


REPO="maininimassimo-bit/digital-stargate-manual"
HEAD="9e9ebc46581699069ca49c68d61631e522bc8851"
PREFIX="docs/project/bkl046-rendiconto-v389/"
PINS={
    "fonti.json":"c9b8345ebbb8da728a15bede82784cb98004963bc6cd60e94ec99e187b8693c6",
    "consolida.py":"fa92f4991e6e06c2da288f099dce83aaafe5bc35b2ae47b1dd574a5ae679037d",
    "finali/conoscenza-v389.json":"9092837c66f6cbb63fc138a5df9ef4ddda9c2cd7f14efd9bc41725666d96233d",
    "finali/rendiconto-v389.json":"ee45d21dae424ed103253f1b625a4590923889c612c90e5a648c10aa093008d9",
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def api(path):
    process=subprocess.run(["gh","api",f"repos/{REPO}/{path}"],stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE,timeout=35)
    if process.returncode:
        raise RuntimeError(f"GitHub read failed for {path}")
    return json.loads(process.stdout)


def get(commit,path,expected):
    require(len(commit)==40 and all(c in "0123456789abcdef" for c in commit), "Commit syntax")
    obj=api(f"contents/{path}?ref={commit}")
    require(obj["type"]=="file" and obj["path"]==path and obj["size"]<=2*1024*1024,path)
    content=obj if obj["size"]<=1024*1024 else api("git/blobs/"+obj["sha"])
    raw=base64.b64decode("".join(content["content"].split()),validate=True)
    require(obj["size"]==len(raw) and obj["sha"]==sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
            and sha256(raw).hexdigest()==expected,path)
    return raw,obj["sha"]


def put(root,rel,payload):
    limit=PurePosixPath(rel)
    require(not limit.is_absolute() and ".." not in limit.parts and ":" not in rel and "\\" not in rel,rel)
    path=root.joinpath(*limit.parts)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("xb") as file:
        file.write(payload)


def main(root):
    root.mkdir()
    top={}
    for relative,digest in PINS.items():
        raw,blob=get(HEAD,PREFIX+relative,digest)
        top[relative]=dict(sha256=digest,gitBlob=blob,bytes=len(raw))
        put(root,relative,raw)
    sources=json.loads((root/"fonti.json").read_bytes())["files"]
    require(len(sources)==22 and len({row["file"] for row in sources})==22,"Source dependency roster")
    def fetch(row):
        raw,blob=get(row["commit"],row["path"],row["sha256"])
        require(blob==row["gitBlob"] and len(raw)==row["bytes"],row["path"])
        return row["file"],raw
    with ThreadPoolExecutor(max_workers=5) as pool:
        for relative,raw in pool.map(fetch,sources):
            put(root,"fonti/"+relative,raw)
    for result in ("replica","replica-controllo"):
        subprocess.run([sys.executable,"-I","-S","-B",str(root/"consolida.py"),str(root),
                        str(root/result)],check=True,timeout=30)
        for leaf in ("conoscenza-v389.json","rendiconto-v389.json"):
            require((root/result/leaf).read_bytes()==(root/"finali"/leaf).read_bytes(),leaf)
    report=dict(schema="BKL046_GITHUB_RESTORE_V389_V1",commit=HEAD,repository=REPO,
                directPublishedFiles=top,dependencyFiles=len(sources),recreatedFiles=2,independentReplays=2,
                manuallyProvidedLocalArchives=False,completeProjectTransferVerified=False,finalKnowledgeAccepted=False)
    put(root,"riscontro.json",(json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    print(json.dumps({k:report[k] for k in ("commit","dependencyFiles","recreatedFiles","independentReplays")}))


if __name__=="__main__":
    main(Path(sys.argv[1]))

