"""Recompute paired diagnostics from exported vectors and frozen associations."""
from hashlib import sha256
import json
from math import fsum, hypot, sqrt
from pathlib import Path
from statistics import median
import sys

root, previous = map(Path, sys.argv[1:])
raw = (root/"riepilogo.json").read_bytes()
assert raw == (root/"replay"/"riepilogo.json").read_bytes()
data = json.loads(raw)
protocol = (root/"protocollo.json").read_bytes()
assert sha256(protocol).hexdigest()==data["protocolSha256"]
old = (previous/"riepilogo.json").read_bytes()
assert sha256(old).hexdigest() == json.loads(protocol)["previousReport"]
source = {(f["observation"],f["chip"]): {r["sourceId"]:r for r in f["rows"] if "heldout" in r}
          for f in json.loads(old)["fields"]}


def summary(values):
    values = sorted(values)
    idx = (len(values)-1)*.9
    j = int(idx)
    return dict(median=median(values),p90=values[j]+(idx-j)*(values[j+1]-values[j]),
                maximum=values[-1],atMostQuarter=sum(v<=.25 for v in values))


def close(a,b):
    assert abs(a-b)<1e-12,(a,b)


def corr(x,y):
    xc = [i-fsum(x)/len(x) for i in x]
    yc = [i-fsum(y)/len(y) for i in y]
    return fsum(i*j for i,j in zip(xc,yc,strict=True))/sqrt(fsum(i*i for i in xc)*fsum(j*j for j in yc))


checks = []
keys = ("repeatability","shortToGaia","longToGaia","referenceTransport")
fields = ("differentialXY","shortGaiaXY","longGaiaXY","referenceTransportXY")
for cell in data["byChip"]:
    chip = cell["chip"]
    a, b = (source[ob,chip] for ob in ("iaby01kjq","iaby01khq"))
    assert len(cell["rows"]) == cell["pairs"]
    assert [r["sourceId"] for r in cell["rows"]] == sorted(set(a)&set(b))
    tail = 0
    same_peak_tail = 0
    changed_peak = 0
    for row in cell["rows"]:
        identity = row["sourceId"]
        change, short, long, transport = (row[key] for key in fields)
        for axis in range(2):
            close(change[axis],long[axis]-short[axis]+transport[axis])
        differs = a[identity]["peak"] != b[identity]["peak"]
        changed_peak += differs
        if hypot(*change)>.25:
            tail += 1
            same_peak_tail += not differs
    for mode,key in zip(keys,fields,strict=True):
        for field,value in summary([hypot(*row[key]) for row in cell["rows"]]).items():
            close(cell["metrics"][mode][field],value)
    for axis, value in enumerate(cell["metrics"]["gaiaResidualCorrelationsXY"]):
        close(value,corr(*[[row[key][axis] for row in cell["rows"]] for key in fields[1:3]]))
    assert cell["pairs"]-tail==cell["metrics"]["repeatability"]["atMostQuarter"]
    checks.append(dict(chip=chip,pairs=cell["pairs"],overQuarter=tail,peakChangeCount=changed_peak,
                       overQuarterWithSameNativeIntegerPeak=same_peak_tail))
assert sum(x["pairs"] for x in checks)==424
result = dict(reportSha256=sha256(raw).hexdigest(),byteIdenticalReplay=True,allMatchedVectorsVerified=True,
              scientificClosures=0,tailByChip=checks)
with (root/"verifica.json").open("x",encoding="utf-8",newline="\n") as file:
    json.dump(result,file,indent=2,sort_keys=True,allow_nan=False)
    file.write("\n")
print(json.dumps(checks))
