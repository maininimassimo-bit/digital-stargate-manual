"""Check the read-only diagnostic using exact arrays and independent controls."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

runtime, scipy_site, output=map(Path,sys.argv[1:])
sys.path[:0]=[str(runtime),str(scipy_site)]
import numpy as np
from scipy.fft import idct

root=Path(__file__).parent
analyze=runpy.run_path(str(root/"analizza.py"))["analyze"]
desired=np.zeros(512)
desired[2]=30
desired[21]=15
t=np.pad(idct(desired,norm="ortho"),(64,64),mode="edge")
h,w=len(t),576
base=np.ones((h,w))*1800
flat=base*(1+0.18*t[:,None])
drift=(1.03,0.985,1.008,1.,1.02)

def equal(actual,expected):
    if actual is None or abs(actual-expected)>2e-10:
        raise ValueError(f"{actual} != {expected}")

dark=analyze("DARK",[base+2.25*t[:,None],base,base,base,base],t)
values=dark["variants"]["originalAdu"]
for result in values["firstMinusLaterMedian"].values():
    equal(result,2.25)
for pair in values["disjointLaterPairs"]:
    for result in pair.values():
        equal(result,0)

only_drift=analyze("FLAT",[flat*value for value in drift],t)
variants=only_drift["variants"]
for result in variants["commonInteriorMeanAdu"]["firstMinusLaterMedian"].values():
    equal(result,0)
if abs(variants["originalAdu"]["firstMinusLaterMedian"]["atLeast256Rows"])<1:
    raise ValueError("Test did not include multiplicative spatial drift")

injected=[flat*value for value in drift]
injected[0]=injected[0]+3.0*t[:,None]
mixed=analyze("FLAT",injected,t)
actual=mixed["variants"]["commonInteriorMeanAdu"]["firstMinusLaterMedian"]
expected=3.0*np.median(drift)/drift[0]
for result in actual.values():
    equal(result,expected)

zero=np.zeros((h,w))
negative={}
for label,args in {
    "mixedKind":("ANY",[base]*5,t),
    "badGeometry":("DARK",[base]*5,t[:-1]),
    "flatZeroMean":("FLAT",[zero]*5,t),
}.items():
    try:
        analyze(*args)
    except ValueError as exc:
        negative[label]=str(exc)
    else:
        raise ValueError(f"Unexpected pass: {label}")

with output.open("x",encoding="utf-8",newline="\n") as out:
    print(json.dumps(dict(schema="BKL051_F06_SPLIT_DARK_FLAT_DIAGNOSTIC_FIXTURE_V1",
                          implementationSha256=sha256((root/"analizza.py").read_bytes()).hexdigest(),
                          darkRecovered=values["firstMinusLaterMedian"], multiplicativeFlatNormalizedToZero=True,
                          flatAdditiveExpected=float(expected), flatAdditiveRecovered=actual, negative=negative,
                          synthetic=True, nativeExecutions=0, scientificClosures=0),
                     indent=2,sort_keys=True,allow_nan=False),file=out)

