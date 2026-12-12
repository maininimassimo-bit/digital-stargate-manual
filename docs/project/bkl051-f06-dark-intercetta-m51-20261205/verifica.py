"""Bound the historical zero-time dark variance over disjoint pair assignments."""
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
import json
from math import sqrt
from pathlib import Path
import sys

work, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
import numpy as np


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name}: digest differs")
    return data


source = work / "BKL051-F06-dark-abbinati-settembre-M51-20261204"
source_pin = "00307d090fbab4e3e1c5a78fcf3df1281b5a1ee93aaffbfb8da04d775a234206"
record_pin = "7797116fa5195d6543194c58433363f62028dbb15d299f15f6b3c5bc52d63ab5"
scope = {"__name__":"frozen_dark_helper","__file__":str(source/"verifica.py")}
exec(compile(pinned(source/"verifica.py",source_pin), "dark-helper", "exec"),scope)
receipt = json.loads(pinned(source/"riscontro.json",record_pin))
pool = [json.loads(row) for row in scope["pinned"](scope["INVENTORY"],"inventory").splitlines() if row.strip()]
pool = [row for row in pool if all(row["keywords"].get(k)==[v] for k,v in scope["CAMERA"].items())]
assert len(pool)==20


def measurements(first,second):
    delta = first.astype(np.int32) - second
    h,w = delta.shape
    n = h*w
    row_sum = delta.sum(axis=1,dtype=np.int64)
    ss = int(np.square(delta,dtype=np.int64).sum())
    s = int(row_sum.sum())
    s_rows = sum(int(x)**2 for x in row_sum)
    return Fraction(n*ss-s*s,2*n*(n-1)), Fraction(w*ss-s_rows,2*w*(n-h))


pairs = tuple(combinations(range(5),2))
assignments = tuple((first,second) for first,second in combinations(pairs,2) if not set(first+second)==set(range(5)) and len(set(first+second))==4)
assert len(assignments)==15
assign = ((0,1),(2,3))
durations, summaries, frame_hashes = [], [], set()
metrics = ("frame","withinRows")
for group in sorted(receipt["byFilter"],key=lambda g:Fraction(g["exposureSeconds"])):
    seconds = Fraction(group["exposureSeconds"])
    selected = sorted((r for r in pool if Fraction(r["keywords"]["EXPTIME"][0])==seconds),
                      key=lambda r:r["keywords"]["DATE-OBS"][0])
    assert len(selected)==5
    frames=[]
    for row,reference in zip(selected,group["sourceFrames"],strict=True):
        image,digest=scope["decode"](row,np)
        assert digest==reference["sha256"] and digest not in frame_hashes
        frame_hashes.add(digest)
        frames.append(image)
    pair_values={pair:measurements(*(frames[i] for i in pair)) for pair in pairs}
    data={a:tuple((v1+v2)/2 for v1,v2 in zip(*(pair_values[p] for p in a),strict=True)) for a in assignments}
    primary=data[assign]
    assert abs(float(primary[0])-group["regions"]["FULL_FRAME"]["darkHalfDifferenceVarianceAdu2"])<1e-10
    durations.append(seconds)
    summaries.append((group["filter"],data,primary))
assert len(durations)==4 and len(set(durations))==4 and len(frame_hashes)==20
mean=sum(durations)/len(durations)
dx=[x-mean for x in durations]
den=sum(x*x for x in dx)
slope_weights=[x/den for x in dx]
intercept_weights=[Fraction(1,len(dx))-mean*x for x in slope_weights]
assert sum(intercept_weights)==1 and sum(w*x for w,x in zip(intercept_weights,durations,strict=True))==0


def extrema(weights,metric):
    partial=[sorted((w*vals[metric],scheme) for scheme,vals in d.items())
             for w,(_,d,_) in zip(weights,summaries,strict=True)]
    return [float(sum(p[i][0] for p in partial)) for i in (0,-1)]


models={}
for i,name in enumerate(metrics):
    nominal=sum(w*r[2][i] for w,r in zip(intercept_weights,summaries,strict=True))
    limits=extrema(intercept_weights,i)
    assert 0<limits[0]<=float(nominal)<=limits[1]
    models[name]={"interceptNominalADU2":float(nominal),"interceptEnvelopeADU2":limits,
                  "sqrtInterceptEnvelopeADU":[sqrt(x) for x in limits],
                  "slopeEnvelopeADU2PerSecond":extrema(slope_weights,i)}
result={"schema":"BKL051_F06_M51_DARK_ZERO_TIME_SENSITIVITY_V1",
        "sourceSHA256":source_pin,"receiptSHA256":record_pin,"darkFilesVerified":len(frame_hashes),
        "disjointAssignmentsPerDuration":len(assignments),"combinationCount":len(assignments)**len(durations),
        "byDuration":[{"filter":fil,"seconds":float(sec),
                       "nominalFrameVarianceADU2":float(primary[0]),"nominalWithinRowsADU2":float(primary[1])}
                      for sec,(fil,_,primary) in zip(durations,summaries,strict=True)],
        "models":models,"controlledCalibration":False,"physicalGainQualified":False,
        "scope":"Ordinary least squares on four historical durations, with exact finite pairing extrema; no sampling interval and no verified zero-second exposure."}
with output.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(result,f,indent=2,sort_keys=True)
    f.write("\n")
