"""Read the public project knowledge dependencies back from a pinned GitHub tree."""
import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1,sha256
import json
from pathlib import Path
import subprocess
import sys

REPO="maininimassimo-bit/digital-stargate-manual"
HEAD="53949b44bf08ac61b8dc3da7871e417b2e764f91"
LATEST="fb4990b5aaa4b696670dad2596a674fe6fd0afd370d078c25d8a8efb34fabdd8"
MATRIX="f46b241107ef330ebc9dacfe18b3c2374730de3f38062c70ce2f725bde0e65d6"
PINS={"path","gitBlob","sha256","length"}


def api(path):
    raw=subprocess.check_output(["gh","api",f"repos/{REPO}/{path}"],timeout=30)
    return json.loads(raw)


def read_blob(blob):
    item=api(f"git/blobs/{blob}")
    binary=base64.b64decode(item["content"])
    assert item["sha"]==sha1(f"blob {len(binary)}\0".encode()+binary).hexdigest()==blob
    assert item["size"]==len(binary)
    return binary


def objects(value):
    if isinstance(value,dict):
        if PINS<=value.keys():
            yield {k:value[k] for k in sorted(PINS)}
        for part in value.values():
            yield from objects(part)
    elif isinstance(value,list):
        for part in value:
            yield from objects(part)


def main(folder):
    assert not folder.exists()
    folder.mkdir()
    content_cache=folder/"blobs"
    content_cache.mkdir()
    tree_id=api(f"git/commits/{HEAD}")["tree"]["sha"]
    tree=api(f"git/trees/{tree_id}?recursive=1")
    assert tree["sha"]==tree_id and not tree["truncated"]
    files={r["path"]:r for r in tree["tree"] if r["type"]=="blob"}
    all_refs={}
    roots=[]
    saved={}
    def fetch(oid):
        if oid in saved:
            return saved[oid]
        return read_blob(oid)

    def store(oid,raw):
        target=content_cache/oid
        if not target.exists():
            with target.open("xb") as f:
                f.write(raw)
        assert target.read_bytes()==raw

    def add_root(path,digest=None):
        oid=files[path]["sha"]
        raw=read_blob(oid)
        actual=sha256(raw).hexdigest()
        assert len(raw)==files[path]["size"] and (digest is None or actual==digest)
        saved[oid]=raw
        store(oid,raw)
        entry=dict(path=path,gitBlob=oid,sha256=actual,length=len(raw))
        roots.append(entry)
        doc=json.loads(raw)
        anchor=doc.get("inputHeadCommit",doc.get("githubReadBackTip"))
        for ref in objects(doc):
            key=(ref["path"],ref["gitBlob"])
            value,hints=all_refs.setdefault(key,(ref,set()))
            assert value==ref
            if anchor:
                hints.add(anchor)
        return doc

    latest=None
    for v in range(69,72):
        latest=add_root(f"docs/dsg-conoscenza-bkl046-bkl051-v{v}-20261206/conoscenza.json",LATEST if v==71 else None)
    for v in range(30,33):
        matrix=add_root(f"docs/project/bkl046-matrice-chiusura-riscontri-v{v}-20261206/matrice.json",
                        MATRIX if v==32 else None)
    assert latest["openFamilies"]==7 and latest["openAxes"]==25 and latest["openOwnerCriteria"]==19
    assert matrix["scientificClosures"]==matrix["criteriaPromoted"]==0
    assert all((root["path"],root["gitBlob"]) in all_refs for root in roots[:-1] if root["sha256"] != LATEST)

    def verify(pair):
        (path,oid),(ref,hints)=pair
        assert path.startswith(("docs/","outputs/","evidence/","scripts/","tools/","src/")),path
        if path in files and files[path]["sha"]==oid:
            location=HEAD
        else:
            location=None
            for history in sorted(hints):
                try:
                    listed=api(f"contents/{path}?ref={history}")
                except subprocess.CalledProcessError:
                    continue
                if isinstance(listed,dict) and listed.get("sha")==oid:
                    location=history
                    break
        if location is None:
            return dict(ref,verified=False,reason="no_matching_path_at_selected_commit_or_documented_anchors")
        raw=fetch(oid)
        assert (len(raw),sha256(raw).hexdigest())==(ref["length"],ref["sha256"]),path
        store(oid,raw)
        return dict(ref,verified=True,pathVerifiedAt=location)

    with ThreadPoolExecutor(max_workers=4) as pool:
        verified=list(pool.map(verify,sorted(all_refs.items())))
    result=dict(schema="BKL046_PUBLIC_KNOWLEDGE_DEPENDENCY_READBACK_V1",snapshotCommit=HEAD,tree=tree_id,
                rootVersions=[69,71],matrixVersions=[30,32],roots=roots,declaredDependencies=verified,
                declaredDependencyCount=len(verified),verifiedDependencyCount=sum(v["verified"] for v in verified),
                archivalBinaryAssetsExhaustivelyVerified=False,finalBaselineQualified=False)
    with (folder/"riscontro.json").open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")
    print(json.dumps({k:result[k] for k in ("declaredDependencyCount","verifiedDependencyCount")}),flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]))
