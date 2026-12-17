from concurrent.futures import ThreadPoolExecutor
import json
from hashlib import sha256
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen
root=Path(sys.argv[1])
sources={"C450":"ADP.2016-07-15T13:22:09.450","A818":"ADP.2016-07-14T14:17:17.818"}
def query(item):
    key,record=item
    params=urlencode(dict(ID="ivo://eso.org/ID?"+record,POS="CIRCLE 84.64284925734249 -69.10196717518609 0.003",BAND="6.535e-7 6.61e-7"))
    url="https://dataportal.eso.org/dataPortal/soda/sync?"+params
    try:
        with urlopen(url,timeout=22) as response:
            payload=response.read(24*1024*1024+1)
        if len(payload)>24*1024*1024 or not payload.startswith(b"SIMPLE  =") or len(payload)%2880:
            raise ValueError(f"{key}: not a complete FITS: {payload[:170]!r}")
        (root/(key+"-cutout.fits")).write_bytes(payload)
        return dict(label=key,url=url,bytes=len(payload),sha256=sha256(payload).hexdigest())
    except (OSError,ValueError) as error:
        return dict(label=key,url=url,error=str(error))
with ThreadPoolExecutor(max_workers=2) as pool:
    records=list(pool.map(query,sources.items()))
(root/"ritagli.json").write_text(json.dumps(records,indent=2)+"\n",encoding="utf-8")
for record in records:
    print(record)
