"""Search all public ESO programs by footprint around the frozen A826 patch."""
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

d=Path(sys.argv[1])
anchor="84.64284925734249,-69.10196717518609"
columns="obs_publisher_did,obs_collection,obs_id,instrument_name,dataproduct_type,target_name,s_region,t_min,t_max,t_exptime,em_min,em_max,em_res_power,proposal_id"
head=f"SELECT TOP 250 {columns} FROM ivoa.ObsCore WHERE dataproduct_type IN ('cube','spectrum') AND em_min<6.55E-7 AND em_max>6.59E-7 AND "
cases={
    "center":head+f"CONTAINS(POINT('ICRS',{anchor}),s_region)=1 ORDER BY t_min,obs_publisher_did",
    "patch":head+f"INTERSECTS(s_region,CIRCLE('ICRS',{anchor},0.00055))=1 ORDER BY t_min,obs_publisher_did",
}
endpoint="https://archive.eso.org/tap_obs/sync"

def acquire(task):
    name,query=task
    with (d/f"{name}.adql").open("x",encoding="utf-8",newline="\n") as f:
        print(query,file=f)
    params=urlencode(dict(REQUEST="doQuery",LANG="ADQL",FORMAT="csv",QUERY=query))
    with urlopen(endpoint+"?"+params,timeout=60) as response:
        payload=response.read(5_000_001)
    if len(payload)>5_000_000:
        raise ValueError("ESO response too large")
    doc=csv.DictReader(StringIO(payload.decode("utf-8-sig")))
    if set(doc.fieldnames or [])!=set(columns.split(",")):
        raise ValueError(f"{name}: not the expected ObsCore CSV")
    rows=list(doc)
    ids=[row["obs_publisher_did"] for row in rows]
    if len(ids)>=250 or len(set(ids))!=len(ids) or not any("17.826" in x for x in ids):
        raise ValueError("Missing positive control, duplicate or capped table")
    with (d/f"{name}.csv").open("xb") as f:
        f.write(payload)
    return name,dict(count=len(ids),csvSha256=sha256(payload).hexdigest(),
                     instruments=sorted({row["instrument_name"] for row in rows}),rows=rows)

with ThreadPoolExecutor(max_workers=2) as pool:
    output=dict(pool.map(acquire,cases.items()))
with (d/"riscontro-archivio.json").open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(output,indent=2,sort_keys=True),file=f)
for name,row in output.items():
    print(name,row["count"],row["instruments"],row["csvSha256"])
