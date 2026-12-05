"""Compare the NGC 1850 target with each held-out control under matched normalization."""
from hashlib import sha256
import json
from itertools import product
from math import expm1, isfinite, log
from pathlib import Path
from statistics import median
import sys

source, output = map(Path, sys.argv[1:])
digest = "e5137ad1bc54d14526f775698bffe39ca45adb4286e2b63201cf56c97dc035a3"
raw = source.read_bytes()
if sha256(raw).hexdigest() != digest:
    raise ValueError("Frozen flux extraction differs")
data = json.loads(raw)
target, reference = data["star"], data["reference"]
visits = data["rawFluxCounts"]
baseline = visits[reference]
controls = sorted(set(baseline) - {target})
models = sorted(baseline[target])
assert len(controls)==len(models)==5 and len(visits)==3 and data["scientificClosures"]==0
bands = (("F673N","F502N"),("F673N","F656N"),("F502N","F656N"))


def logs(rows, model, num, den):
    output = {}
    for star in (target,*controls):
        assert sorted(rows[star])==sorted(baseline[star])==models
        flux = [look[star][model][band]["full"] for look in (rows,baseline) for band in (num,den)]
        if not all(isfinite(x) and x>0 for x in flux):
            raise ValueError("Invalid passband integral")
        output[star] = (log(flux[0])-log(flux[1]))-(log(flux[2])-log(flux[3]))
    return output


def compare(rows,num,den):
    result = {}
    for m in models:
        drift = logs(rows,m,num,den)
        trials = []
        for held in controls:
            others = [drift[c] for c in controls if c!=held]
            normalizer = median(others)
            t = drift[target]-normalizer
            c = drift[held]-normalizer
            trials.append({"heldOut":held,"targetPercent":100*expm1(t),
                           "heldOutPercent":100*expm1(c),"targetLargerAbsoluteLogDeviation":abs(t)>abs(c)})
        target_values = [t["targetPercent"] for t in trials]
        result[m]={"trials":trials,"targetPercentRange":[min(target_values),max(target_values)],
                   "targetExceedsHeldOut":sum(t["targetLargerAbsoluteLogDeviation"] for t in trials)}
    return result


result = {}
for visit, rows in sorted(visits.items()):
    if visit==reference:
        continue
    assert set(rows)==set(baseline)
    result[visit]={f"{a}/{b}":compare(rows,a,b) for a,b in bands}
assert len(result)==2
report = {"schema":"BKL046_NGC1850_HELD_OUT_CONTROL_VISIT_SENSITIVITY_V1",
          "sourceSHA256":digest,"target":target,"reference":reference,
          "heldOutControls":len(controls),"comparisonCount":len(result)*len(bands)*len(models)*len(controls),
          "visits":result,"independentInstrumentReference":False,"scientificClosure":False,
          "scope":"Shared normalization from four remaining controls in each trial. Descriptive and overlapping trials; different target and control brightness."}
with output.open("x", encoding="utf-8", newline="\n") as f:
    json.dump(report,f,indent=2,sort_keys=True)
    f.write("\n")
