"""Verify the within-visit statistics and compare same-star three-image overlaps."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

root,old=map(Path,sys.argv[1:])
p_raw=(root/"protocollo.json").read_bytes()
p=json.loads(p_raw)
raw=(root/"riepilogo.json").read_bytes()
assert raw==(root/"replay"/"riepilogo.json").read_bytes()
report=json.loads(raw)
assert report["protocolSha256"]==sha256(p_raw).hexdigest()
old_raw=(old/"riepilogo.json").read_bytes()
assert sha256(old_raw).hexdigest()==p["previousReport"]
prior=json.loads(old_raw)


def p90(values):
    ordered=sorted(values)
    at=.9*(len(ordered)-1)
    i=int(at)
    f=at-i
    return ordered[i]*(1-f)+ordered[min(i+1,len(ordered)-1)]*f


def measures(rows):
    return {r["sourceId"]:r["distances"]["symmetric"][1] for r in rows if "distances" in r}


old_cells={(x["exposure"],x["anchorChip"],x["chip"]):measures(x["rows"]) for x in prior["comparisons"]
           if x["state"]=="EVALUATED"}
scored=[]
accepted=[]
triplets=[]
for cell in report["comparisons"]:
    gate=cell["trainingCheck"]
    if gate["outcome"]=="PASS":
        assert gate["commonTraining"]>=20 and gate["metrics"]["p90"]<=.25
    else:
        assert gate["outcome"]=="ABSTAIN_INSUFFICIENT_TRAINING_PAIRS" and gate["commonTraining"]<20
    if cell["state"]!="EVALUATED":
        assert cell["paired"]<20
        continue
    scored.append(cell)
    short=measures(cell["rows"])
    assert len(short)==cell["paired"]==cell["cleanPairs"]+cell["recoveredPairs"]
    assert abs(p90(short.values())-cell["measures"]["symmetric"]["translation"]["p90"])<1e-12
    assert sum(v>.25 for v in short.values())==cell["measures"]["symmetric"]["translation"]["aboveQuarter"]
    if gate["outcome"]!="PASS":
        continue
    accepted.append(cell)
    for old_chip in (1,2):
        a=old_cells.get((cell["reference"],old_chip,cell["anchorChip"]),{})
        b=old_cells.get((cell["exposure"],old_chip,cell["chip"]),{})
        ids=sorted(set(short)&set(a)&set(b))
        if ids:
            groups=([data[sid] for sid in ids] for data in (short,a,b))
            stats=[dict(median=median(v),p90=p90(v)) for v in groups]
            triplets.append(dict(earlierChip=old_chip,reference=cell["reference"],referenceChip=cell["anchorChip"],
                                 exposure=cell["exposure"],chip=cell["chip"],count=len(ids),
                                 sameVisit=stats[0],earlierToReference=stats[1],earlierToExposure=stats[2]))
assert len(report["comparisons"])==40 and len(scored)==6 and len(accepted)==4
assert sum(c["paired"] for c in accepted)==129 and sum(c["recoveredPairs"] for c in accepted)==118
assert sum(c["trainingCheck"]["outcome"]=="PASS" for c in report["comparisons"])==6
data=dict(reportSha256=sha256(raw).hexdigest(),priorReportSha256=p["previousReport"],byteIdenticalReplay=True,
          acceptedAndEvaluated=4,acceptedAnchorsOnly=6,acceptedOccurrences=129,sameSourceTriplets=triplets,
          acceptedSymmetricAboveQuarter=sum(c["measures"]["symmetric"]["translation"]["aboveQuarter"] for c in accepted),
          scientificClosures=0)
with (root/"verifica.json").open("x",encoding="utf-8",newline="\n") as file:
    json.dump(data,file,indent=2,sort_keys=True,allow_nan=False)
    file.write("\n")
print(json.dumps(data))
