"""Stage canonical public FLCs and matching Gaia cones for the preselected TR16 fields."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import urllib.parse
import urllib.request

FIELD={
 "ICDH06030":(161.2312559823,-59.86214433765),
 "ICDH07030":(161.323236707,-59.83495134585),
 "ICDH08030":(161.415067229,-59.80769437119),
}


def acquire(base,dataset,rows):
    folder=base/dataset
    folder.mkdir(exist_ok=True)
    records=[]
    for row in rows:
        name=row["filename"]
        label=name.split("_")[0]
        if not re.fullmatch(r"icdh[a-z0-9]{5}_flc\.fits",name):
            raise ValueError(f"Unexpected product name: {name}")
        url=f"https://stpubdata.s3.amazonaws.com/hst/public/icdh/{label}/{name}"
        target=folder/name
        if not target.exists():
            with urllib.request.urlopen(url,timeout=60) as response:
                if response.status!=200 or int(response.headers["Content-Length"])!=row["size"]:
                    raise ValueError(f"Wrong archive content length: {name}")
                with (folder/(name+".part")).open("xb") as f:
                    while block:=response.read(1024**2):
                        f.write(block)
            partial=folder/(name+".part")
            if partial.stat().st_size!=row["size"]:
                raise ValueError(f"Incomplete FLC: {name}")
            partial.rename(target)
        if target.stat().st_size!=row["size"]:
            raise ValueError(f"Different FLC size: {name}")
        with target.open("rb") as f:
            if f.read(9)!=b"SIMPLE  =":
                raise ValueError("Invalid FITS primary")
            f.seek(0)
            from hashlib import file_digest
            digest=file_digest(f,"sha256").hexdigest()
        records.append(dict(name=name,sha256=digest,bytes=row["size"],url=url))
    ra,dec=FIELD[dataset]
    q=dict(service="Mast.Catalogs.GaiaDR3.Cone",params=dict(ra=ra,dec=dec,radius=.085),
           format="json",pagesize=30000,page=1)
    target=folder/"gaia-response.json"
    if not target.exists():
        body=urllib.parse.urlencode(dict(request=json.dumps(q,sort_keys=True))).encode()
        req=urllib.request.Request("https://mast.stsci.edu/api/v0/invoke",data=body,
                                    headers={"Content-Type":"application/x-www-form-urlencoded","Accept":"application/json"})
        with urllib.request.urlopen(req,timeout=45) as f:
            raw=f.read(40*1024**2+1)
        if len(raw)>40*1024**2:
            raise ValueError(f"{dataset}: cone exceeds expected size")
        with target.open("xb") as f:
            f.write(raw)
    raw=target.read_bytes()
    response=json.loads(raw)
    if response["status"]!="COMPLETE" or not 0<len(response["data"])<30000 or response.get("paging",{}).get("pagesFiltered",1)!=1:
        raise ValueError(f"{dataset}: incomplete Gaia cone")
    return dataset,dict(detectionCenter=[ra,dec],gaiaSha256=sha256(raw).hexdigest(),
                        gaiaCount=len(response["data"]),files=sorted(records,key=lambda r:r["name"]))


def main():
    products,base,out=map(Path,sys.argv[1:])
    raw=products.read_bytes()
    digest=sha256(raw).hexdigest()
    if digest!="d511e1a40959f6a6b8a29ed1053a5028eccea61e5d53cd6fed921012985a8edb":
        raise ValueError("Frozen product access listing differs")
    listing=json.loads(raw)["products"]
    chosen={d:[r for r in listing if r["dataset"]==d and r["category"]=="CALIBRATED" and r["file_suffix"]=="FLC"
               and r["filters"]=="F656N" and r["access"]=="PUBLIC" and r["filename"].endswith("_flc.fits")]
            for d in FIELD}
    if not all(len(rows)==2 for rows in chosen.values()):
        raise ValueError("Wrong number of canonical public exposures")
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs={d:pool.submit(acquire,base,d,rows) for d,rows in chosen.items()}
        result=dict(job.result() for job in jobs.values())
    with out.open("x", encoding="utf-8",newline="\n") as f:
        json.dump({"productManifestSha256":digest,"datasets":result},f,indent=2,sort_keys=True)
        f.write("\n")


if __name__=="__main__":
    main()
