from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

path=Path(sys.argv[1])
work=path/"campo-esteso"
work.mkdir()
old=(path.parent/"BKL046-30Dor-MUSE-ritagli-replica-20261203"/"acquisizione.json").read_bytes()
if sha256(old).hexdigest()!="a515b5849f63efe30c099d5742453e6d931dcd6e0c16628b11c80bf98efd9e1a":
    raise ValueError("Pinned cube identities differ")

def acquire(row):
    params=dict(ID="ivo://eso.org/ID?"+row["archiveId"],
                POS="CIRCLE 84.64284925734249 -69.10196717518609 0.0125",BAND="6.549e-7 6.584e-7")
    url="https://dataportal.eso.org/dataPortal/soda/sync?"+urlencode(params)
    with urlopen(url,timeout=60) as response:
        payload=response.read(59_000_001)
    if len(payload)>59_000_000 or len(payload)%2880 or not payload.startswith(b"SIMPLE  ="):
        raise ValueError(f"{row['label']}: incomplete FITS")
    with (work/row["leaf"]).open("xb") as f:
        f.write(payload)
    return dict(row,url=url,bytes=len(payload),sha256=sha256(payload).hexdigest())

with ThreadPoolExecutor(max_workers=2) as pool:
    records=list(pool.map(acquire,json.loads(old)[:4]))
with (work/"acquisizione.json").open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(records,indent=2,sort_keys=True),file=f)
