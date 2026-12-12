"""Build and independently verify a portable archive of 708 exact historical objects."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess as sp
import sys
import zipfile

INVENTORY_PIN="d92763dd5da346d67c0bda1f4a4bba0a855d7632b0ec92eab400998cdb3f8bb5"
RESIDUAL_PIN="55b726972c4072cfc1e4890f0e17c7d6554c5271252693e7d9cb64674bd39490"
GIT_REVISION="274e36e7516bb35cbb7ef0811463f8ea3a609870"


def require(ok,code):
    if not ok:
        raise ValueError(code)


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def encode(row):
    return (json.dumps(row,sort_keys=True,ensure_ascii=True,indent=2,allow_nan=False)+"\n").encode()


def read_inventory(raw):
    require(hashlib.sha256(raw).hexdigest()==INVENTORY_PIN,"INVENTORY_PIN")
    rows=sorted(json.loads(raw)["reports"],key=lambda row:row["ordinal"])
    require([row["ordinal"] for row in rows]==list(range(708)) and
            len({row["sha256"] for row in rows})==len({row["gitBlob"] for row in rows})==708,
            "INVENTORY_COVERAGE")
    require(all(re.fullmatch(r"[a-f0-9]{64}",row["sha256"]) and
                re.fullmatch(r"[a-f0-9]{40}",row["gitBlob"]) and type(row["bytes"]) is int and
                row["bytes"]>=0 for row in rows),"INVENTORY_HASH_FIELDS")
    require(sum(bool(row["exactPaths"]) for row in rows)==672,"INVENTORY_GITHUB_SCOPE")
    return rows


def member_name(row):
    return f"objects/{row['sha256']}.json"


def checked_copy(source,row,destination=None):
    total=row["bytes"]
    content=hashlib.sha256()
    blob=hashlib.sha1(f"blob {total}\0".encode("ascii"))
    remaining=total
    while remaining:
        block=source.read(min(remaining,1024*1024))
        require(block,f"TRUNCATED:{row['ordinal']}")
        content.update(block)
        blob.update(block)
        if destination is not None:
            destination.write(block)
        remaining-=len(block)
    require(content.hexdigest()==row["sha256"] and blob.hexdigest()==row["gitBlob"],
            f"OBJECT_PIN:{row['ordinal']}")


def entries(rows):
    return [dict(ordinal=r["ordinal"],bytes=r["bytes"],sha256=r["sha256"],gitBlob=r["gitBlob"],
                 member=member_name(r),origin="github" if r["exactPaths"] else "local")
            for r in rows]


def expected_manifest(rows):
    return dict(schema="BKL046_V1146_EXACT_HISTORICAL_CAPSULE_V1",inventorySha256=INVENTORY_PIN,
                residualSourceSha256=RESIDUAL_PIN,gitSourceCommit=GIT_REVISION,objects=entries(rows))


def zipinfo(name,size=0):
    entry=zipfile.ZipInfo(name,date_time=(2026,12,3,0,0,0))
    entry.compress_type=zipfile.ZIP_DEFLATED
    entry.file_size=size
    return entry


def git_paths(store):
    result=sp.check_output(["git","-C",str(store),"ls-tree","-r","-z",GIT_REVISION])
    lookup={}
    for entry in result.split(b"\0"):
        if entry:
            meta,name=entry.split(b"\t",1)
            mode,kind,oid=meta.decode("ascii").split()
            if kind=="blob" and mode in ("100644","100755"):
                lookup[name.decode("utf-8")]=oid
    return lookup


def build(store,inventory,residual,target):
    inventory_bytes=inventory.read_bytes()
    rows=read_inventory(inventory_bytes)
    require(file_digest(residual)==RESIDUAL_PIN,"RESIDUAL_PIN")
    paths=git_paths(store)
    with zipfile.ZipFile(residual) as local, zipfile.ZipFile(target,"x") as capsule, sp.Popen(
            ["git","-C",str(store),"cat-file","--batch"],stdin=sp.PIPE,stdout=sp.PIPE) as git:
        capsule.writestr(zipinfo("manifest.json"),encode(expected_manifest(rows)))
        capsule.writestr(zipinfo("inventory.json"),inventory_bytes)
        try:
            for row in rows:
                oid=row["gitBlob"]
                name=member_name(row)
                info=zipinfo(name,row["bytes"])
                if row["exactPaths"]:
                    require(any(paths.get(path)==oid for path in row["exactPaths"]),"GIT_PATH_PIN")
                    git.stdin.write((oid+"\n").encode("ascii"))
                    git.stdin.flush()
                    header=git.stdout.readline().decode("ascii").split()
                    require(header==[oid,"blob",str(row["bytes"])],"GIT_OBJECT_HEADER")
                    with capsule.open(info,"w") as packed:
                        checked_copy(git.stdout,row,packed)
                    require(git.stdout.read(1)==b"\n","GIT_OBJECT_FRAME")
                else:
                    require(local.getinfo(name).file_size==row["bytes"],"RESIDUAL_OBJECT_SIZE")
                    with local.open(name) as original,capsule.open(info,"w") as packed:
                        checked_copy(original,row,packed)
                        require(original.read(1)==b"","RESIDUAL_OBJECT_FRAME")
        finally:
            git.stdin.close()
        require(git.wait(timeout=10)==0,"GIT_BATCH_EXIT")


def verify(capsule):
    with zipfile.ZipFile(capsule) as package:
        rows=read_inventory(package.read("inventory.json"))
        meta=expected_manifest(rows)
        require(package.read("manifest.json")==encode(meta),"CAPSULE_MANIFEST")
        members=sorted(["manifest.json","inventory.json",*(entry["member"] for entry in meta["objects"])])
        require(sorted(package.namelist())==members,"CAPSULE_MEMBER_SET")
        for row in rows:
            name=member_name(row)
            require(package.getinfo(name).file_size==row["bytes"],"CAPSULE_MEMBER_SIZE")
            with package.open(name) as stream:
                checked_copy(stream,row)
                require(stream.read(1)==b"","CAPSULE_MEMBER_FRAME")
    origins=Counter(entry["origin"] for entry in meta["objects"])
    return dict(schema="BKL046_HISTORICAL_CAPSULE_OFFLINE_READBACK_V1",capsuleSha256=file_digest(capsule),
                capsuleBytes=capsule.stat().st_size,exactOriginals=len(rows),uncompressedBytes=sum(r["bytes"] for r in rows),
                sourceCounts=dict(origins),originalCommit=GIT_REVISION,inventorySha256=INVENTORY_PIN,
                verifiedOffline=True,completeFromGitHubAlone=False,scientificClosures=0)


if __name__=="__main__":
    mode,*args=sys.argv[1:]
    paths=list(map(Path,args))
    if mode=="build":
        build(*paths)
        result=verify(paths[-1])
    elif mode=="verify":
        result=verify(*paths)
    else:
        raise ValueError("EXPECTED_BUILD_OR_VERIFY")
    print(json.dumps(result,sort_keys=True))
