import base64
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root,index,out,mode=Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4]


def checked(path,expected):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Input differs: {path.name}")
    return raw


def read_blob(oid,size,repo):
    cache=root/"blobs"/(oid+".json")
    if mode=="online" and not cache.exists():
        result=subprocess.run(["gh","api",f"repos/{repo}/git/blobs/{oid}"],capture_output=True,check=True,timeout=60)
        with cache.open("xb") as f:
            f.write(result.stdout)
    b=json.loads(cache.read_bytes())
    data=base64.b64decode("".join(b["content"].split()),validate=True)
    address=hashlib.sha1(f"blob {size}\0".encode()+data).hexdigest()
    if b["encoding"]!="base64" or b["sha"]!=oid or b["size"]!=len(data) or len(data)!=size or address!=oid:
        raise ValueError("Git blob inconsistent")
    return hashlib.sha256(data).hexdigest()


def main():
    if mode not in ("online","offline"):
        raise ValueError("Invalid verification mode")
    raw=(root/"protocollo.json").read_bytes()
    cfg=json.loads(raw)
    local=json.loads(checked(index,cfg["inventorySha256"]))["sources"]
    if sorted(r["ordinal"] for r in local)!=list(range(1,cfg["historicalSources"]+1)):
        raise ValueError("Historical scope differs")
    sizes=set(r["bytes"] for r in local)
    blobs={}
    for alias,pin in cfg["refs"].items():
        t=json.loads(checked(root/(alias+"-root.json"),pin["sha256"]))
        if t["sha"]!=pin["tree"] or t["truncated"]:
            raise ValueError("Frozen tree unavailable")
        for row in t["tree"]:
            if row["type"]!="blob" or row["size"] not in sizes:
                continue
            item=blobs.setdefault(row["sha"],dict(size=row["size"],locations=[]))
            if item["size"]!=row["size"]:
                raise ValueError("Tree size mismatch")
            item["locations"].append(dict(commit=pin["commit"],path=row["path"]))
    total=sum(r["size"] for r in blobs.values())
    if len(blobs)>cfg["maxBlobs"] or total>cfg["maxBytes"]:
        raise ValueError("Read exceeds bounds")
    if mode=="online":
        (root/"blobs").mkdir(exist_ok=True)
    matches_by_hash=defaultdict(list)
    with ThreadPoolExecutor(max_workers=7) as pool:
        ordered=sorted(blobs.items())
        jobs=[pool.submit(read_blob,oid,r["size"],cfg["repo"]) for oid,r in ordered]
        for i,((oid,row),job) in enumerate(zip(ordered,jobs,strict=True),1):
            digest=job.result()
            matches_by_hash[(row["size"],digest)].append(dict(gitBlob=oid,locations=row["locations"]))
            if mode=="online" and i%50==0:
                print(f"Verified {i}/{len(jobs)}",flush=True)
    matches=[]
    for row in local:
        found=matches_by_hash[(row["bytes"],row["sha256"])]
        if found:
            matches.append(dict(ordinal=row["ordinal"],size=row["bytes"],sha256=row["sha256"],exactPublicBlobs=found))
    report=dict(schema="BKL046_V1146_SOURCE_PARITY_AT_FROZEN_GITHUB_TIPS_V1",
                protocolSha256=hashlib.sha256(raw).hexdigest(),historicalSources=len(local),
                candidateBlobs=len(blobs),totalVerifiedBytes=total,matches=matches,
                matchedHistoricalSources=len(matches),notMatchedInTheseTrees=len(local)-len(matches),
                allHistoryCovered=False,releaseAssetsCovered=False,redistributionRightsEstablished=False,
                completeGitHubTransfer=False,nativeExecutions=0,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
