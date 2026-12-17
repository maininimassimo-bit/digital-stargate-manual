import contextlib,io,json,sys
from pathlib import Path
import numpy as np
p=Path(sys.argv[1])
s=p/'ricentra.py'
source=s.read_text(encoding="utf-8").replace("core=np.abs(offsets)<=3","core=np.abs(offsets)<=4").replace("if abs(shift)>2:","if abs(shift)>3:")
source=source.replace("orderedFiberIds=ids_kept,values=", "orderedFiberIds=ids_kept,rawValues=a.tolist(),values=")
class Output:
    def __init__(self): self.stream=io.StringIO()
    def open(self,*a,**k): return contextlib.nullcontext(self.stream)
def analyze():
    arms={}
    for width in (2,2.5,3):
        m={"__name__":"inspect"}
        script=source.replace("v*(1+shift/ha),2.5","v*(1+shift/ha),"+str(width))
        exec(compile(script,str(s),"exec"),m)
        out=Output()
        m["main"](p,p/"riscontro.csv",out)
        a=json.loads(out.stream.getvalue())
        arms[width]=dict(zip(a["orderedFiberIds"],a["rawValues"],strict=True))
    ids=sorted(set.intersection(*(set(arm) for arm in arms.values())))
    series={}
    for width,arm in arms.items():
        a=np.array([arm[i] for i in ids])
        offset=a[:,5]
        series[str(width)]={"availableFibers":len(arm),"centeredRatioMedian":float(np.median(a[:,3])),
                            "dapRatioMedian":float(np.median(a[:,1])),
                            "centeredMinusDapMedian":float(np.median(offset)),
                            "centeredAbsDisagreementMedian":float(np.median(np.abs(offset))),
                            "fixedAbsDisagreementMedian":float(np.median(np.abs(a[:,4]))),
                            "absDisagreementReduced":int(np.count_nonzero(np.abs(offset)<np.abs(a[:,4])))}
    return {"fibersCommonToAllWidths":len(ids),"arms":series}
r=analyze()
assert r==analyze()
r["repeatedIdentically"]=True
r["sourceExposure"]=15922
print(json.dumps(r))
