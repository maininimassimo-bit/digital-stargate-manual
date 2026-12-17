from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys

source=Path(sys.argv[1]).read_bytes()
result=json.loads(source)
groups=defaultdict(list)
for row in result["rows"]:
    key=(row["pair"],row["radius"],row["scale"],row["phase"],row["variant"])
    groups[key].append(row)
metrics=("detectorChangePp","fixedGridChangePp","translationGridChangePp",
         "gridPhaseInteractionPp","quadratureCheckPp")


def aggregate(rows):
    valid=[r for r in rows if r["complete"]]
    return {"n":len(rows),"supported":len(valid),
            "absoluteMedianPp":{key:statistics.median(abs(row[key]) for row in valid) if valid else None
                                for key in metrics},
            "absoluteMaximumPp":{key:max((abs(row[key]) for row in valid),default=None) for key in metrics}}


summary={"sourceSha256":sha256(source).hexdigest(),
         "all":aggregate(result["rows"]),
         "cells":[dict(zip(("pair","radius","scale","phase","variant"),key,strict=True),**aggregate(rows))
                  for key,rows in sorted(groups.items())]}
raw=(json.dumps(summary,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
with Path(sys.argv[2]).open("xb") as file:
    file.write(raw)
print(json.dumps(summary["all"]))