"""Verify the frozen knowledge and residual-ledger ancestry through GitHub blobs."""
import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1,sha256
import json
from pathlib import Path,PurePosixPath
import re
import subprocess
import sys


REPO="maininimassimo-bit/digital-stargate-manual"
HEAD="9e9ebc46581699069ca49c68d61631e522bc8851"
FIRST="docs/project/bkl046-rendiconto-v389/finali/"
TOP=("9092837c66f6cbb63fc138a5df9ef4ddda9c2cd7f14efd9bc41725666d96233d",
     "ee45d21dae424ed103253f1b625a4590923889c612c90e5a648c10aa093008d9")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def api(path):
    result=subprocess.run(["gh","api",f"repos/{REPO}/{path}"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
    if result.returncode:
        # Keep a not-found boundary distinct from a network or authorization failure.
        if b"HTTP 404" in result.stderr:
            raise FileNotFoundError(path)
        raise RuntimeError(f"GitHub read failed for {path}")
    return json.loads(result.stdout)


def get(commit,path,expected):
    require(bool(re.fullmatch(r"[a-f0-9]{40}",commit)) and path.startswith("docs/project/bkl046-"),
            "Unexpected repository scope")
    obj=api(f"contents/{path}?ref={commit}")
    require(obj["type"]=="file" and obj["path"]==path and obj["size"]<=4*1024*1024,path)
    payload=obj if obj["size"]<=1024*1024 else api(f"git/blobs/{obj['sha']}")
    data=base64.b64decode("".join(payload["content"].split()),validate=True)
    identity=dict(path=path,commit=commit,gitBlob=sha1(f"blob {len(data)}\0".encode()+data).hexdigest(),
                  sha256=sha256(data).hexdigest(),bytes=len(data))
    require((identity["gitBlob"],identity["sha256"],identity["bytes"])==(obj["sha"],expected,obj["size"]),path)
    return json.loads(data),identity


def main(output,lowest):
    version=389
    require(1<=lowest<=version,"Invalid lower bound")
    leaves=(FIRST+"conoscenza-v389.json",FIRST+"rendiconto-v389.json")
    commit=HEAD
    pins=TOP
    checked=[]
    verified_manifests=[]
    verified_links=0
    boundary=None
    with ThreadPoolExecutor(max_workers=2) as pool:
        while version>=lowest:
            k_result,r_result=pool.map(lambda item:get(commit,*item),zip(leaves,pins,strict=True))
            knowledge,k_art=k_result
            ledger,r_art=r_result
            require(knowledge["schema"]==f"BKL046_KNOWLEDGE_INCREMENT_V{version}"
                    and ledger["schema"]==f"BKL046_RESIDUAL_LEDGER_V{version}"
                    and ledger["knowledgeSha256"]==k_art["sha256"],f"Ledger link v{version}")
            require(not knowledge["finalKnowledgeAccepted"] and not ledger["completeGithubTransferVerified"],
                    f"Dispositions v{version}")
            checked.append(dict(version=version,knowledge=k_art,ledger=r_art,coverage=ledger["coverage"]))
            manifest_pin=knowledge.get(f"incrementV{version}",{}).get("sourceManifestSha256")
            embedded=knowledge.get(f"sourcePinsV{version}")
            if manifest_pin is None and not isinstance(embedded,list):
                boundary=dict(version=version,reason="NO_USABLE_PARENT_LOCATOR")
                break
            document=PurePosixPath(leaves[0])
            prefix=document.parent.parent if document.parent.name=="finali" else document.parent
            manifest_leaf=f"{prefix}/fonti.json"
            if manifest_pin is None:
                source_rows=embedded
                checked[-1]["parentLocator"]="pinnedKnowledgeEmbeddedSources"
            else:
                try:
                    manifest,manifest_art=get(commit,manifest_leaf,manifest_pin)
                except FileNotFoundError:
                    boundary=dict(version=version,reason="PINNED_MANIFEST_PATH_UNAVAILABLE",path=manifest_leaf)
                    break
                verified_manifests.append(manifest_art)
                source_rows=manifest["files"]
                checked[-1]["parentLocator"]="pinnedSourceManifest"
            if version==lowest:
                break
            up=knowledge["baseVersion"]
            require(up<version and up>0,f"Invalid parent version v{version}")
            new_pins=knowledge["parentSha256"],ledger["previousLedgerSha256"]
            names=f"conoscenza-v{up}.json",f"rendiconto-v{up}.json"
            next_rows=[]
            for name,digest in zip(names,new_pins,strict=True):
                found=[r for r in source_rows if PurePosixPath(r["path"]).name==name and r["sha256"]==digest]
                require(len(found)==1,f"Parent identity v{version} {name}")
                next_rows.append(found[0])
            common_base=knowledge.get(f"incrementV{version}",{}).get("sourceInterval",{}).get("base")
            refs=[row.get("commit") or common_base for row in next_rows]
            if not refs[0] or refs[0]!=refs[1]:
                boundary=dict(version=version,reason="PINNED_PARENT_COMMIT_UNRESOLVED")
                break
            commit=refs[0]
            leaves=tuple(r["path"] for r in next_rows)
            pins=new_pins
            version=up
            if version>=lowest:
                verified_links+=1
    result=dict(schema="BKL046_GITHUB_KNOWLEDGE_ANCESTRY_V1",head=HEAD,requestedLowestVersion=lowest,
                topVersion=389,oldestVerifiedVersion=checked[-1]["version"],docPairs=checked,
                verifiedManifests=verified_manifests,verifiedParentLinks=verified_links,
                boundary=boundary,wholeHistoricalTransferVerified=False,finalKnowledgeAccepted=False)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")
    print(json.dumps({k:result[k] for k in ("topVersion","oldestVerifiedVersion","verifiedParentLinks","boundary")}))


if __name__=="__main__":
    main(Path(sys.argv[1]),int(sys.argv[2]))

