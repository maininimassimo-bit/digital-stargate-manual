import csv
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

work=Path(sys.argv[1])
raw=(work/"riscontro.csv").read_bytes()
assert sha256(raw).hexdigest()=="284029517396074d2580619f6389c6cb2e5a4801cc7e0f9e7b149924a85254e3"
report=json.loads((work/"riscontro.json").read_bytes())
counts={key:[0,0,0,0,0] for key in report["groups"]}
seen=set()
for row in csv.DictReader(io.StringIO(raw.decode("utf-8"))):
    ident=row["group"],row["gridIndex"]
    assert ident not in seen
    seen.add(ident)
    group=counts[row["group"]]
    group[0]+=1
    finite=all(row[r+"_fourFinite"]=="1" for r in ("ha","r"))
    group[1]+=finite
    minimum=min(int(row[r+"_conf"+p]) for r in ("ha","r") for p in ("00","01","10","11"))
    for i,cutoff in enumerate((1,90,100),2):
        group[i]+=finite and minimum>=cutoff
for key,(n,finite,positive,t90,t100) in counts.items():
    expected=report["groups"][key]
    assert (expected["samples"],expected["pairFinite"],expected["pairWithFourNeighborsAtThreshold"]) == (
       n,finite,{"1":positive,"90":t90,"100":t100})
payload=gzip.compress(raw,compresslevel=9,mtime=0)
assert gzip.decompress(payload)==raw
target=work/"campioni.csv.gz"
if target.exists():
    assert target.read_bytes()==payload
else:
    with target.open("xb") as file:
        file.write(payload)
print("Archived samples",len(seen),"compressed bytes",len(payload))
