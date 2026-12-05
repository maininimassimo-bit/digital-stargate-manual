from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).parent
PRIOR=Path("O:/BKL046-DECam-PSF-campi-indipendenti-v321")

def require(test,reason):
    if not test:
        raise ValueError(reason)

def pinned(path,pin):
    data=path.read_bytes()
    require(sha256(data).hexdigest()==pin,f"Pin differs: {path}")
    return data

plan=json.loads(pinned(ROOT/"protocollo.json","90f9d8ccb979b6f9c1127a7dbd85e2329a04f76f127117b8002513a9d1dd7b19"))
field=sys.argv[1]
original=json.loads(pinned(PRIOR/(field+".json"),plan["baselineSha256"][field]))
source=PRIOR/"calcola.py"
code,marker,_=pinned(source,plan["runnerSha256"]).decode().partition("\nwith (ROOT / sys.argv")
require(marker,"Pinned output boundary missing")
needle="for old,new in subs.items():"
require(code.count(needle)==1,"Split source boundary differs")
code=code.replace(needle,"subs['parity=(x[circle]+y[circle])%2']='parity=(dx[circle]>=0).astype(np.int8)'\n"+needle)
scope={"__file__":str(source),"__name__":"contiguous_holdout"}
exec(compile(code,str(source),"exec"),scope)
revised=scope["report"]
require(original["field"]==revised["field"]==field and original["targets"]==revised["targets"],"Field differs")
require([(r["visit"],r["ccd"],r["sourceId"]) for r in original["rows"]]==
        [(r["visit"],r["ccd"],r["sourceId"]) for r in revised["rows"]],"Stamps differ")

def majority(report):
    grouped={}
    for row in report["rows"]:
        grouped.setdefault(row["sourceId"],[]).append(row)
    summary={}
    for metric in ("relativeSseFull","relativeSseOuter"):
        counts=Counter()
        for source,rows in grouped.items():
            require(len(rows)==3,"Incomplete frozen visits")
            pairs=[(r["models"]["gaussian"][metric],r["models"]["moffat"][metric]) for r in rows if r["status"]=="OK"]
            if len(pairs)!=3 or any(a is None or b is None for a,b in pairs):
                counts["inconclusive"]+=1
                continue
            mo=sum(b<a for a,b in pairs)
            ga=sum(a<b for a,b in pairs)
            counts["moffat" if mo>=2 else "gaussian" if ga>=2 else "noMajority"]+=1
        summary[metric]=dict(counts)
    return summary

report={"schema":plan["schema"], "field":field, "originalSummary":original["summary"], "newSummary":revised["summary"],
        "majorityAcrossVisits":{"checkerboard":majority(original),"contiguous":majority(revised)},
        "newResults":revised,"scientificClosures":0}
with (ROOT / sys.argv[2]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
