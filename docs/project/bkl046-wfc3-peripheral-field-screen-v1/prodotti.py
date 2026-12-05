from concurrent.futures import ThreadPoolExecutor
import json,re,sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

root = Path(sys.argv[1])
jobs = []
for p in (14118, 14662, 13723, 16667):
    rows=json.loads((root/f"{p}-observations.json").read_bytes())["data"]
    ids=sorted({str(r["obsid"]) for r in rows
                if re.fullmatch(r"i[a-z0-9]{8}",r["obs_id"]) and r["dataRights"]=="PUBLIC"})
    jobs.append((p, ids))
def lookup(job):
    p, ids=job
    request=dict(service="Mast.Caom.Products",params=dict(obsid=",".join(ids)),format="json",pagesize=5000,page=1)
    data=json.dumps(request,sort_keys=True).encode()
    with (root/f"{p}-products-query.json").open("xb") as f:
        f.write(data)
    with urlopen("https://mast.stsci.edu/api/v0/invoke",data=urlencode({"request":data}).encode(),timeout=35) as response:
        raw=response.read(24*1024**2+1)
    result=json.loads(raw)
    if result["status"]!="COMPLETE" or len(raw)>24*1024**2 or result["paging"]["pagesFiltered"]>1:
        raise ValueError(f"Incomplete product response {p}: {result.get('paging')}")
    with (root/f"{p}-products.json").open("xb") as f:
        f.write(raw)
    flc=[r for r in result["data"] if r["productFilename"].endswith("_flc.fits")]
    print(p,len(ids),len(result["data"]),len(flc), [{k:r.get(k) for k in ("obsID","obs_id","obsIDParent","productFilename")} for r in flc[:4]],flush=True)
with ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(lookup,jobs))

