"""Verify the repeated stress reports and compare stability under each noise model."""
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys

root=Path(sys.argv[1])
file="riscontro-verificato.json"
raw=(root/"rilettura-1"/file).read_bytes()
assert raw==(root/"rilettura-2"/file).read_bytes()
doc=json.loads(raw)
assert doc["originalDiagonalReproduced"]
rows=doc["records"]
draws=doc["draws"]
threshold=ceil(.95*draws)
names=("diagonal","annulusAR1","highPositiveAR1")
fields=[]
for field in ("47 Tuc","LMC"):
    group=[r for r in rows if (r["exposure"]=="iaby01kjq")==(field=="47 Tuc")]
    stats={}
    for name in names:
        shared=[r["scenarios"][name]["allSkyTradeoff"] for r in group]
        diagonal=[r["scenarios"]["diagonal"]["allSkyTradeoff"] for r in group]
        for r in group:
            assert len(r["scenarios"][name]["cases"])==5
            assert all(sum(v["signs"].values())==draws for v in r["scenarios"][name]["cases"].values())
        stats[name]=dict(atLeast95=sum(n>=threshold for n in shared),
                         gained=sum(a>=threshold>b for a,b in zip(shared,diagonal,strict=True)),
                         lost=sum(b>=threshold>a for a,b in zip(shared,diagonal,strict=True)),
                         medianSharedFraction=median(n/draws for n in shared),
                         minMaxFraction= [min(shared)/draws,max(shared)/draws])
    pairs={}
    for axis in ("x","y"):
        lag1=[r["skyModel"]["pairs"][axis+"1"]["coefficient"] for r in group]
        lag2=[r["skyModel"]["pairs"][axis+"2"]["coefficient"] for r in group]
        pairs[axis]=dict(lag1=[min(lag1),median(lag1),max(lag1)],lag2=[min(lag2),median(lag2),max(lag2)],
                         medianAbsLag2Mismatch=median(abs(b-a*a) for a,b in zip(lag1,lag2,strict=True)))
    fields.append(dict(field=field,rows=len(group),stress=stats,structure=pairs))
summary=dict(schema=doc["schema"]+"_SUMMARY",reportSha256=sha256(raw).hexdigest(),
             diagonalReproduced=True,threshold=threshold,draws=draws,fields=fields,
             nativeExecutions=0,scientificClosures=0)
with (root/"sintesi.json").open("x", encoding="utf-8", newline="\n") as f:
    json.dump(summary,f,indent=2,allow_nan=False)
    f.write("\n")
print(json.dumps(summary,ensure_ascii=False))
