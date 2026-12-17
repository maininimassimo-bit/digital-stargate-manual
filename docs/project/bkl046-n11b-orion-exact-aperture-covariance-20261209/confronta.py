from hashlib import file_digest
import json
from pathlib import Path
import sys
import numpy as np


n11,orion,out=map(Path,sys.argv[1:])
def load(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest(),json.loads(path.read_bytes())
def key(row):
    return row["scaleArcsec"],row["radius"],row["pixfrac"]
def metric(pred,obs):
    rel=np.abs(np.asarray(pred)/np.asarray(obs)-1)
    return dict(cases=len(rel),medianAbsoluteRelativeError=float(np.median(rel)),within10Percent=int((rel<=.10).sum()))
pin_a,a=load(n11)
pin_b,b=load(orion)
if not a["priorReproduced"] or a["nativeExecutions"] or b["nativeExecutions"]:
    raise ValueError("Reference scope changed")
n=[r for r in a["results"] if r["phase"]==0 and r["band"]=="f658n"]
o=b["rows"]
assert len(n)==32 and len(o)==16
g_a={k:float(np.median([r["ratio"] for r in n if key(r)==k])) for k in sorted({key(r) for r in n})}
g_b={k:float(np.median([r["exactRatio"] for r in o if key(r)==k])) for k in sorted({key(r) for r in o})}
assert g_a.keys()==g_b.keys() and len(g_a)==8
rows=[dict(scale=k[0],radius=k[1],pixfrac=k[2],medianN11B=g_a[k],medianOrion=g_b[k],
           relativeN11BtoOrion=g_a[k]/g_b[k]-1) for k in g_a]
report=dict(sourceSha256=dict(n11b=pin_a,orion=pin_b),configurations=rows,
            predictingOrion=metric([g_a[key(r)] for r in o],[r["exactRatio"] for r in o]),
            predictingN11B=metric([g_b[key(r)] for r in n],[r["ratio"] for r in n]),
            n11bSingleExposureOperator=True,orionDifferenceOperator=True,physicalDetectorModel=False,
            nativeExecutions=0,scientificClosures=0)
with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
    f.write("\n")

