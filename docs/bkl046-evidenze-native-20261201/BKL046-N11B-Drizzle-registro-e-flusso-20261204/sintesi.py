from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

source=Path(sys.argv[1]).read_bytes()
result=json.loads(source)
groups=defaultdict(list)
variants=defaultdict(list)
for row in result["rows"]:
    key=(row["band"],row["radius"],row["scale"],row["phase"],row["variant"])
    groups[key].append(row)
    variants[row["variant"]].append(row)
metrics=("detectorChangePp","fixedGridChangePp","translationGridChangePp","gridPhaseInteractionPp","quadratureCheckPp")


def aggregate(rows):
    valid=[r for r in rows if r["complete"]]
    return {"n":len(rows),"supported":len(valid),
            "absoluteMedianPp":{k:median(abs(row[k]) for row in valid) if valid else None for k in metrics},
            "absoluteMaximumPp":{k:max((abs(row[k]) for row in valid),default=None) for k in metrics}}


summary={"sourceSha256":sha256(source).hexdigest(),"byVariant":{k:aggregate(v) for k,v in sorted(variants.items())},
         "cells":[dict(zip(("band","radius","scale","phase","variant"),key,strict=True),**aggregate(rows))
                  for key,rows in sorted(groups.items())]}
raw=(json.dumps(summary,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
with Path(sys.argv[2]).open("xb") as file:
    file.write(raw)
print(json.dumps(summary["byVariant"]))