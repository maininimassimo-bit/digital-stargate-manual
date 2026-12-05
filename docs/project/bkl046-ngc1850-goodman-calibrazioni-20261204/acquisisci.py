from concurrent.futures import ThreadPoolExecutor
from hashlib import md5,sha256
import json
from pathlib import Path
import sys
import urllib.request

work,prior=map(Path,sys.argv[1:])
numbers=(101,111,121,124,136,148,149,161,173,174,186,198,233,234,235,236,237,238,239)
raw=work.joinpath("night-response.json").read_bytes()
rows=json.loads(raw)[1:]
selected={int(row["original_filename"].split("_",1)[0]):row for row in rows
          if row.get("proposal")=="2017B-0147" and row["original_filename"][:4].isdigit()
          and int(row["original_filename"][:4]) in numbers}
if set(selected)!=set(numbers):
    raise ValueError(f"Incomplete proposed group: {set(numbers)-set(selected)}")
archive_originals={233:"cont",234:"sii",236:"ha"}
def acquire(k):
    r=selected[k]
    digest=r["md5sum"]
    name=f"{k:04d}-{r['obs_type']}.fits"
    if k in archive_originals:
        file=prior/(archive_originals[k]+"-original.dat")
        source="previous"
        name=file.name
    else:
        file=work/name
        source="new"
        request=urllib.request.Request(f"https://astroarchive.noirlab.edu/api/retrieve/{digest}/")
        with urllib.request.urlopen(request,timeout=20) as stream:
            if stream.status!=200: raise ValueError(f"Bad status for {name}")
            data=stream.read(16000001)
            if len(data)>16000000 or md5(data,usedforsecurity=False).hexdigest()!=digest:
                raise ValueError(f"Unverified retrieval: {name}")
        with file.open("xb") as f: f.write(data)
    data=file.read_bytes()
    if md5(data,usedforsecurity=False).hexdigest()!=digest: raise ValueError(f"Hash mismatch: {name}")
    return dict(number=k,name=name,source=source,archiveName=r["original_filename"],filter=r["ifilter"],
                category=r["obs_type"],md5=digest,sha256=sha256(data).hexdigest(),bytes=len(data))

with ThreadPoolExecutor(max_workers=5) as pool:
    inventory=list(pool.map(acquire,numbers))
with (work/"acquisizione.json").open("x",encoding="utf-8",newline="\n") as f:
    json.dump(dict(schema="BKL046_GOODMAN_NGC1850_INPUTS_V1",nightResponseSha256=sha256(raw).hexdigest(),
                   files=inventory),f,indent=2,sort_keys=True)
    f.write("\n")
print(len(inventory),sum(x["bytes"] for x in inventory))
