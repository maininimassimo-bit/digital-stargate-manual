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
HEAD="b2ae067c3ca5d95acfdc82c0d2dda1d4d297f3ef"
PARENT_PROOF_SHA="ba12d78fd62f6d293cc4c630ce0a8469d08408ebede88714c326bf341b0829b8"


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
    require(bool(re.fullmatch(r"[a-f0-9]{40}",commit))
            and not PurePosixPath(path).is_absolute() and ".." not in PurePosixPath(path).parts
            and re.fullmatch(r"[A-Za-z0-9._/-]+",path),
            f"Unexpected locator for pinned input: {commit} {path}")
    try:
        obj=api(f"contents/{path}?ref={commit}")
    except FileNotFoundError:
        if not path.startswith("bkl046-"):
            raise
        path="docs/project/"+path
        obj=api(f"contents/{path}?ref={commit}")
    require(obj["type"]=="file" and obj["path"]==path and obj["size"]<=4*1024*1024,path)
    payload=obj if obj["size"]<=1024*1024 else api(f"git/blobs/{obj['sha']}")
    data=base64.b64decode("".join(payload["content"].split()),validate=True)
    identity=dict(path=path,commit=commit,gitBlob=sha1(f"blob {len(data)}\0".encode()+data).hexdigest(),
                  sha256=sha256(data).hexdigest(),bytes=len(data))
    require(identity["gitBlob"]==obj["sha"] and identity["bytes"]==obj["size"]
            and (expected is None or identity["sha256"]==expected),path)
    return json.loads(data),identity


def main(prior,output,lowest):
    version=295
    require(1<=lowest<=version,"Invalid lower bound")
    payload=prior.read_bytes()
    require(sha256(payload).hexdigest()==PARENT_PROOF_SHA,"Previous ancestry report changed")
    old=json.loads(payload)
    require(old["oldestVerifiedVersion"]==version and old["docPairs"][-1]["version"]==version,
            "Previous boundary mismatch")
    tail=old["docPairs"][-1]
    require(tail["knowledge"]["commit"]==tail["ledger"]["commit"]==HEAD,"Boundary commit mismatch")
    leaves=tail["knowledge"]["path"],tail["ledger"]["path"]
    commit=HEAD
    pins=tail["knowledge"]["sha256"],tail["ledger"]["sha256"]
    checked=[]
    verified_manifests=[]
    verified_links=0
    boundary=None
    with ThreadPoolExecutor(max_workers=2) as pool:
        while version>=lowest:
            try:
                k_result,r_result=pool.map(lambda item:get(commit,*item),zip(leaves,pins,strict=True))
            except FileNotFoundError as e:
                boundary=dict(version=version,reason="PINNED_SOURCE_PATH_UNAVAILABLE",path=str(e))
                break
            leaves=(k_result[1]["path"],r_result[1]["path"])
            knowledge,k_art=k_result
            ledger,r_art=r_result
            if (knowledge.get("schema") not in (f"BKL046_KNOWLEDGE_INCREMENT_V{version}",f"BKL046_KNOWLEDGE_ADDENDUM_V{version}")
                    or ledger.get("schema")!=f"BKL046_RESIDUAL_LEDGER_V{version}"
                    or ledger.get("knowledgeSha256")!=k_art["sha256"]):
                boundary=dict(version=version,reason="LEGACY_DOCUMENT_PAIR_SCHEMA_UNVERIFIED")
                break
            require(not knowledge["finalKnowledgeAccepted"] and not ledger["completeGithubTransferVerified"],
                    f"Dispositions v{version}")
            checked.append(dict(version=version,knowledge=k_art,ledger=r_art,coverage=ledger["coverage"]))
            manifest_pin=knowledge.get(f"incrementV{version}",{}).get("sourceManifestSha256")
            embedded=knowledge.get(f"sourcePinsV{version}")
            legacy=knowledge["schema"]==f"BKL046_KNOWLEDGE_ADDENDUM_V{version}"
            if manifest_pin is None and not isinstance(embedded,list) and not legacy:
                boundary=dict(version=version,reason="NO_USABLE_PARENT_LOCATOR")
                break
            document=PurePosixPath(leaves[0])
            # The legacy documents may be stored in a validation subdirectory.
            folders=tuple(document.parts)
            indices=[i for i,piece in enumerate(folders) if piece==f"bkl046-rendiconto-v{version}"]
            prefix=PurePosixPath(*folders[:indices[0]+1]) if len(indices)==1 else document.parent
            manifest_leaf=f"{prefix}/fonti.json"
            if manifest_pin is None and isinstance(embedded,list):
                source_rows=embedded
                checked[-1]["parentLocator"]="pinnedKnowledgeEmbeddedSources"
            else:
                try:
                    manifest,manifest_art=get(commit,manifest_leaf,manifest_pin)
                except FileNotFoundError:
                    boundary=dict(version=version,reason="PINNED_MANIFEST_PATH_UNAVAILABLE",path=manifest_leaf)
                    break
                verified_manifests.append(manifest_art)
                if legacy:
                    source_rows=[]
                    for label in ("knowledge","ledger"):
                        value=manifest.get(label)
                        if isinstance(value,list) and len(value)>=3 and all(isinstance(part,str) for part in value[:3]):
                            commit_value,path_value,digest=value[:3]
                            if re.fullmatch(r"[a-f0-9]{40}",commit_value) and re.fullmatch(r"[a-f0-9]{64}",digest):
                                source_rows.append(dict(commit=commit_value,path=path_value,sha256=digest))
                        else:
                            source_rows.extend(value if isinstance(value,list) else [value] if isinstance(value,dict) else [])
                    source_rows=[row for row in source_rows if isinstance(row,dict)]
                    for row in source_rows:
                        if not row.get("path") and row.get("url"):
                            link=re.fullmatch(r"https://github\.com/"+re.escape(REPO)
                                              +r"/blob/([a-f0-9]{40})/([A-Za-z0-9._/-]+)",row["url"])
                            if link:
                                row.update(commit=link[1],path=link[2])
                    checked[-1]["parentLocator"]="commitBoundLegacyManifest"
                else:
                    source_rows=manifest["files"]
                    checked[-1]["parentLocator"]="pinnedSourceManifest"
            if version==lowest:
                break
            new_pins=knowledge["parentSha256"],ledger["previousLedgerSha256"]
            if legacy:
                ledger_locations=[row.get("path","") for row in source_rows if row.get("sha256")==new_pins[1]]
                m=re.fullmatch(r"rendiconto-v(\d+)\.json",PurePosixPath(ledger_locations[0]).name) if len(ledger_locations)==1 else None
                if not m:
                    boundary=dict(version=version,reason="LEGACY_LEDGER_VERSION_UNRESOLVED")
                    break
                up=int(m[1])
            else:
                up=knowledge["baseVersion"]
            require(up<version and up>0,f"Invalid parent version v{version}")
            names=f"conoscenza-v{up}.json",f"rendiconto-v{up}.json"
            next_rows=[]
            for name,digest in zip(names,new_pins,strict=True):
                found=[r for r in source_rows if PurePosixPath(r.get("path","")).name==name and r.get("sha256")==digest]
                if len(found)!=1:
                    boundary=dict(version=version,reason="PINNED_PARENT_DOCUMENT_LOCATOR_UNRESOLVED",expected=name)
                    break
                next_rows.append(found[0])
            if boundary:
                break
            common_base=knowledge.get(f"incrementV{version}",{}).get("sourceInterval",{}).get("base")
            refs=[row.get("commit") or row.get("revision") or common_base for row in next_rows]
            if not refs[0] or refs[0]!=refs[1]:
                boundary=dict(version=version,reason="PINNED_PARENT_COMMIT_UNRESOLVED")
                break
            commit=refs[0]
            leaves=tuple(r["path"] for r in next_rows)
            pins=new_pins
            version=up
            if version>=lowest:
                verified_links+=1
    require(checked[0]["knowledge"]==tail["knowledge"] and checked[0]["ledger"]==tail["ledger"],
            "Overlap did not reproduce")
    result=dict(schema="BKL046_GITHUB_KNOWLEDGE_ANCESTRY_V2",head=old["head"],requestedLowestVersion=lowest,
                topVersion=old["topVersion"],oldestVerifiedVersion=checked[-1]["version"],docPairs=old["docPairs"][:-1]+checked,
                verifiedManifests=old["verifiedManifests"]+verified_manifests,
                verifiedParentLinks=old["verifiedParentLinks"]+len(checked)-1,previousProofSha256=PARENT_PROOF_SHA,
                boundary=boundary,wholeHistoricalTransferVerified=False,finalKnowledgeAccepted=False)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")
    print(json.dumps({k:result[k] for k in ("topVersion","oldestVerifiedVersion","verifiedParentLinks","boundary")}))


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]))

