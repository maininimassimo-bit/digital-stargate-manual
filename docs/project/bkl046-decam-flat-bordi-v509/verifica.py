from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import runpy
import sys
import numpy as np

here = Path(__file__).parent
repo = Path(sys.argv[1])
raw = (here/"protocollo.json").read_bytes()
plan = json.loads(raw)
prior = repo/"BKL046-DECam-flat-trasferimento-spaziale-v480"
source = prior/"verifica.py"
previous = prior/"protocollo.json"
def digest(data):
    return sha256(data).hexdigest()
assert digest(source.read_bytes())==plan["priorReaderSha256"]
assert digest(previous.read_bytes())==plan["priorProtocolSha256"]
ns = runpy.run_path(str(source))
old = json.loads(previous.read_bytes())
flat_inputs = {**old,"flatKeys":[name for name in old["flatKeys"] if name!="m83"],"cropYX":plan["cropYX"]}
images,dates,integrity = ns["arrays"](flat_inputs)
assert all(row["primaryEligible"] for row in integrity.values()) and len(images)==3
side = plan["blockSize"]
height,width = old["shape"]
y0,y1,x0,x1 = plan["cropYX"]
y,x = np.indices(((y1-y0)//side,(x1-x0)//side))
yy,xx = y0+(y+.5)*side,x0+(x+.5)*side
dist = np.minimum.reduce([xx,width-xx,yy,height-yy])
core = dist>=plan["edgeBands"][-1]
index = plan["checkerboardSize"]//side
parity = (x//index+y//index)%2
edges={(str(low)+"-"+str(high)): (low<=dist)&(dist<high)
       for low,high in zip(plan["edgeBands"][:-1],plan["edgeBands"][1:],strict=True)}
results = []
for ref,target in permutations(images,2):
    valid, a,b = ns["medians"](images[ref],images[target],side,plan["coverage"])
    assert np.all(valid | (np.isnan(a)&np.isnan(b)))
    for fit in (0,1):
        train=core&valid&(parity==fit)
        assert train.any()
        scale,constant = np.median(b[train]/a[train]),np.median(b[train])
        strata={}
        for name,region in {"center":core&(parity!=fit),**edges}.items():
            support = region&valid
            assert not (support&train).any()
            count,planned = int(support.sum()),int(region.sum())
            row={"blocks":count,"planned":planned,"excluded":planned-count}
            if count:
                row.update(flat=ns["metrics"](scale*a[support]/b[support]-1),
                           constant=ns["metrics"](constant/b[support]-1))
            strata[name]=row
        results.append({"reference":ref,"target":target,"fitHalf":fit,"trainBlocks":int(train.sum()),"strata":strata})
summary={}
for name in results[0]["strata"]:
    rows=[cell["strata"][name] for cell in results]
    p95=[row["flat"]["p95AbsoluteFraction"] for row in rows if row["blocks"]]
    summary[name]={"plannedComparisons":len(rows),"measuredComparisons":len(p95),
                   "flatBetterComparisons":sum(row["flat"]["p95AbsoluteFraction"]<row["constant"]["p95AbsoluteFraction"]
                                               for row in rows if row["blocks"]),
                   "flatP95RangeFraction":[min(p95),max(p95)],"excludedBlocksRange":[min(row["excluded"] for row in rows),
                                                                                   max(row["excluded"] for row in rows)]}
result={"protocolSha256":digest(raw),"sourceArchiveSha256":old["archiveSha256"],"dates":dates,
        "cases":results,"summary":summary,"numpy":np.__version__,
        "nativeStarted":False,"scientificClosure":False}
with Path(sys.argv[2]).open("x",encoding="utf-8",newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(summary,sort_keys=True))