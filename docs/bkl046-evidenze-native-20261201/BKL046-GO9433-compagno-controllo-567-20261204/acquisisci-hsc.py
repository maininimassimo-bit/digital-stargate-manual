from hashlib import sha256
from pathlib import Path
import csv
import io
import json
import sys
import urllib.parse
import urllib.request

here=Path(__file__).parent
endpoint="https://catalogs.mast.stsci.edu/api/v0.1/hsc/v3/summary/magaper2.csv"
query=urllib.parse.urlencode(dict(ra="5.622905",dec="-72.085391",radius="0.0040",pagesize=5001))
url=endpoint+"?"+query

with urllib.request.urlopen(urllib.request.Request(url,headers={"Accept":"text/csv"}),timeout=30) as reply:
    if reply.status!=200 or reply.geturl()!=url:
        raise ValueError("Unexpected HSC transport")
    raw=reply.read(4_000_001)
if not raw.startswith(b"MatchID,") or len(raw)>4_000_000:
    raise ValueError("Unexpected HSC bytes")
rows=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
if not 0<len(rows)<5001 or len({row["MatchID"] for row in rows})!=len(rows):
    raise ValueError("Incomplete or duplicated HSC result")
with (here/"hsc-cono.csv").open("xb") as target:
    target.write(raw)
with (here/"hsc-cono.json").open("x", encoding="utf-8") as target:
    json.dump(dict(url=url, count=len(rows), sha256=sha256(raw).hexdigest()),target,indent=2)
print(len(rows),sha256(raw).hexdigest())
