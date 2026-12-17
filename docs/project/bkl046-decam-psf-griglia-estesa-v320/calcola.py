from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).parent
PRIOR=Path("O:/BKL046-DECam-PSF-stelle-osservate-v319")

def require(test,reason):
    if not test:
        raise ValueError(reason)

def pinned(path,pin):
    data=path.read_bytes()
    require(sha256(data).hexdigest()==pin,f"Pin differs: {path}")
    return data

plan=json.loads(pinned(ROOT/"protocollo.json","a1c2861d086d8e803db71dd5c3ce7da95e0f3d1da2c6314b6b20f143ac877bb8"))
original=json.loads(pinned(PRIOR/"riscontro.json",plan["reportSha256"]))
source=PRIOR/"calcola.py"
code,marker,_=pinned(source,plan["runnerSha256"]).decode().partition("\nwith (ROOT / sys.argv")
require(marker,"Pinned output boundary missing")
subs={
    "phase=(-.75,-.375,0.,.375,.75)":"phase=tuple(expansion['centerOffsetsPixels'])",
    "widths=tuple(np.arange(1.,7.1,.5))":"widths=tuple(expansion['fwhmPixels'])",
    "abs(bx)==.75 or abs(by)==.75 or w in (1,7)":"bx in (phase[0],phase[-1]) or by in (phase[0],phase[-1]) or w in (widths[0],widths[-1])",
    "def template(dx,dy,params,order):":"quadrature={order:np.polynomial.legendre.leggauss(order) for order in (4,8)}\n\ndef template(dx,dy,params,order):",
    "node,weight=np.polynomial.legendre.leggauss(order)":"node,weight=quadrature[order]"
}
for old,new in subs.items():
    require(code.count(old)==1,"Pinned expansion boundary differs")
    code=code.replace(old,new)
context={"__file__":str(source),"__name__":"expanded_grid","expansion":plan}
exec(compile(code,str(source),"exec"),context)
updated=context["report"]
comparison={}
for field in original["fields"]:
    before=original["fields"][field]
    after=updated["fields"][field]
    match=[]
    for b,a in zip(before["rows"],after["rows"],strict=True):
        require((b["visit"],b["sourceId"],b["status"])==(a["visit"],a["sourceId"],a["status"]),"Cohort differs")
        match.append((b,a))
    models={}
    for name in ("gaussian","moffat"):
        pairs=[(b["models"][name],a["models"][name]) for b,a in match if b["status"]=="OK"]
        metrics={}
        for metric in ("relativeSseFull","relativeSseOuter"):
            differences=[a[metric]-b[metric] for b,a in pairs if a[metric] is not None and b[metric] is not None]
            metrics[metric]={"count":len(differences),"improved":sum(d<0 for d in differences),
                             "medianDelta":statistics.median(differences) if differences else None}
        models[name]={"gridBoundaryBefore":sum(f["gridBoundary"] for b,a in pairs for f in b["folds"]),
                      "gridBoundaryAfter":sum(f["gridBoundary"] for b,a in pairs for f in a["folds"]),
                      "fitFolds":2*len(pairs),"metrics":metrics}
    comparison[field]={"before":before["summary"],"after":after["summary"],"perModel":models}
report={"schema":plan["schema"], "comparison":comparison,"expanded":updated,"scientificClosures":0}
with (ROOT / sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
