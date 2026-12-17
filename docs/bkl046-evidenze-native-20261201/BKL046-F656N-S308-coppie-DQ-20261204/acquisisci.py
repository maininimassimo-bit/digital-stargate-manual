from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys
import urllib.request

OLD="1ecaabaa27dbee7c16ad6e91ea25a7c28db3fae2c01857027355b65da7c95ffd"
CHIP="a9edae6fe874f3265c75357e1b21bfb0abd2bfed78525a8b2439685b2218886b"
FULL="97a0584af3db6ac40d7c47e05fb5290719a3bcad04d90b0c16a9b2fd4b8b3991"
GROUP="IC2B010C0/IC2B020A0"
PAIR_COUNT=20

def pinned(path,wanted):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=wanted:
        raise ValueError(f"Pin differs: {path.name}")
    return raw

def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def store(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Existing plan differs: {path.name}")
    else:
        with path.open("xb") as f:
            f.write(raw)
    return sha256(raw).hexdigest()

def main():
    old,here=map(Path,sys.argv[1:])
    geom=json.loads(pinned(old/"misura.json",OLD))
    chip=json.loads(pinned(old/"riscontro-chip1.json",CHIP))
    known={r["root"]:r for r in json.loads(pinned(old/"ingressi-S308.json",FULL))["files"]}
    group=next(p for p in geom["pointings"] if "/".join(p["datasets"])==GROUP)
    pairs=sorted(tuple(p["exposures"]) for p in group["pairs"])
    if pairs!=sorted(tuple(p["exposures"]) for p in chip["pointings"][GROUP]) or len(set(pairs))!=PAIR_COUNT:
        raise ValueError("Frozen cohort differs by chip")
    keys=sorted({k for pair in pairs for k in pair})
    if len(keys)!=9 or any(geom["exposures"][k]["exptime"]<300 for k in keys):
        raise ValueError("Unexpected FLC eligibility")
    plan=dict(schema="BKL046_F656N_S308_ALL_PUBLIC_PAIR_DQ_V1",cohort=GROUP,geometrySha256=OLD,chip1Sha256=CHIP,
              pairs=pairs,exposures=keys,supportRadiiPixel=[1.85,3,5.6],minimumPerGroup=20,
              physicalDQRequiredZero=True,geometryPooledOnlyDiagnostic=True)
    plan_sha=store(here/"protocollo.json",plan)
    print("Cohort frozen",plan_sha,flush=True)
    def fetch(key):
        row=geom["exposures"][key]
        if key in known:
            item=known[key]
            if item["headerSha256"]!=row["sha256"] or item["bytes"]!=row["size"] or digest(old/item["file"])!=item["sha256"]:
                raise ValueError("Archived FITS differs")
            return dict(item,relativePath="../"+old.name+"/"+item["file"],reusedHistoricalInput=True)
        filename=key+"-flc.fits"
        path=here/filename
        if path.exists():
            raise ValueError("Unmanifested FITS exists; assess before reuse")
        req=urllib.request.Request(row["url"]+"?dsg-f656n-s308-full-pair-check=1",headers={"Accept-Encoding":"identity"})
        body=sha256()
        part=path.with_suffix(".part")
        with urllib.request.urlopen(req,timeout=60) as response,part.open("xb") as f:
            if response.status!=200 or int(response.headers["Content-Length"])!=row["size"]:
                raise ValueError("Full product differs")
            etag=response.headers.get("ETag")
            if not etag:
                raise ValueError("Missing archive response identity")
            header=response.read(57600)
            if sha256(header).hexdigest()!=row["sha256"]:
                raise ValueError("Unexpected archive header bytes")
            f.write(header)
            body.update(header)
            count=len(header)
            while chunk:=response.read(1<<20):
                count+=len(chunk)
                if count>row["size"]:
                    raise ValueError("Oversize product")
                f.write(chunk)
                body.update(chunk)
        if count!=row["size"] or part.stat().st_size!=count or digest(part)!=body.hexdigest():
            raise ValueError("Incomplete or corrupt product")
        part.rename(path)
        print("FLC read back",key,count,flush=True)
        return dict(root=key,file=filename,relativePath=filename,bytes=count,sha256=body.hexdigest(),
                    headerSha256=row["sha256"],url=row["url"],etag=etag,reusedHistoricalInput=False)
    with ThreadPoolExecutor(max_workers=5) as pool:
        found=list(pool.map(fetch,keys))
    answer=dict(schema="BKL046_F656N_S308_ALL_PAIR_INPUTS_V1",protocolSha256=plan_sha,files=found)
    print(store(here/"ingressi.json",answer),flush=True)

if __name__=="__main__":
    main()

