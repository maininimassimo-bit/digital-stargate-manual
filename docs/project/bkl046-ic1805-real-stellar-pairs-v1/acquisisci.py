import csv
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

root=Path(sys.argv[1])
raw=(root/"candidati-gaia.json").read_bytes()
pairs=json.loads(raw)["pairs"]
service="https://catalogs.mast.stsci.edu/api/v0.1/panstarrs/dr2/mean.csv"
cols=("objID","raMean","decMean","epochMean","nDetections","nr","ni","rMeanPSFMag",
      "rMeanPSFMagErr","iMeanPSFMag","iMeanPSFMagErr","rMeanPSFMagStd","qualityFlag")
target=root/"mast"
target.mkdir(exist_ok=True)

def capture(task):
    i,entry=task
    ra,dec=entry["center"]
    url=service+"?"+urlencode(dict(ra=f"{ra:.10f}",dec=f"{dec:.10f}",radius=".0042",
                                    columns="["+",".join(cols)+"]"))
    name=f"cone-{i:02}.csv"
    dest=target/name
    if dest.exists():
        data=dest.read_bytes()
    else:
        with urlopen(url,timeout=25) as response:
            data=response.read(300001)
    table=csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    if tuple(table.fieldnames or ())!=cols or len(data)>300000:
        raise ValueError(f"Malformed PS1 response: {i}")
    length=sum(1 for _ in table)
    if not dest.exists():
        with dest.open("xb") as f:
            f.write(data)
    return dict(candidate=i,query=url,file=name,bytes=len(data),sha256=sha256(data).hexdigest(),objects=length)

with ThreadPoolExecutor(max_workers=4) as pool:
    records=list(pool.map(capture,enumerate(pairs)))
receipt=dict(schema="BKL046_IC1805_MAST_PS1_DR2_COHORT_V1",
             gaiaCandidatesSha256=sha256(raw).hexdigest(),records=records)
with (root/"acquisizione.json").open("x",encoding="utf-8",newline="\n") as f:
    f.write(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
print(len(records),sum(r["objects"] for r in records))
