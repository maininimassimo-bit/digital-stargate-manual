"""Compare the reshape/sum and summed-area implementations of the same statistic."""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

HERE=Path(__file__).parent

def main():
    report=Path(sys.argv[1])
    raw=[(HERE/name).read_bytes() for name in ("riscontro.json","replica-integrale.json")]
    a,b=map(json.loads,raw)
    stats={"numericValuesCompared":0,"maxAbsDifference":0.0,"maxRelativeDifference":0.0}
    def compare(x,y,path):
        if type(x)!=type(y):
            raise ValueError(f"Different type at {path}")
        if isinstance(x,dict):
            if x.keys()!=y.keys():
                raise ValueError(f"Different mapping keys at {path}")
            for key in x:
                compare(x[key],y[key],f"{path}.{key}")
        elif isinstance(x,list):
            if len(x)!=len(y):
                raise ValueError(f"Different array length at {path}")
            for i,(l,r) in enumerate(zip(x,y,strict=True)):
                compare(l,r,f"{path}.{i}")
        elif isinstance(x,float):
            if not math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-10):
                raise ValueError(f"Numerical disagreement at {path}: {x} != {y}")
            stats["numericValuesCompared"]+=1
            stats["maxAbsDifference"]=max(stats["maxAbsDifference"],abs(x-y))
            stats["maxRelativeDifference"]=max(stats["maxRelativeDifference"],abs(x-y)/max(abs(x),abs(y),1e-10))
        elif x!=y:
            raise ValueError(f"Different contents at {path}")
    compare(a,b,"report")
    payload=dict(schema="BKL051_F06_M51_APERTURE_VARIANCE_INDEPENDENT_IMPLEMENTATIONS_V1",
                 reportSha256=[sha256(i).hexdigest() for i in raw],relativeTolerance=1e-8,absoluteTolerance=1e-10,**stats)
    with report.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(payload,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")
    print(json.dumps(payload))

if __name__=="__main__":
    main()
