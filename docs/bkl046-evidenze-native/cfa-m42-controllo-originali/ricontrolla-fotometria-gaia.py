"""Recalculate the key holdout statistics without the measurement runtime."""
from hashlib import sha256
from pathlib import Path
from statistics import median
import json
import math
import sys

root=Path(sys.argv[1])
raw=(root/"dettaglio-fotometria-gaia.json").read_bytes()
detail=json.loads(raw)
report=json.loads((root/"riscontro-fotometria-gaia.json").read_bytes())
ids=detail["sourceIds"]
assert len(ids)==len(set(ids))==report["kept"]
train=[sha256(i.encode("ascii")).digest()[0]%2==0 for i in ids]
assert train==detail["trainingMask"] and sum(train)==report["train"]
flux=detail["fluxNativeADU"]


def p95(values):
    data=sorted(values)
    index=.95*(len(data)-1)
    low=math.floor(index)
    return data[low]+(data[low+1]-data[low])*(index-low)


checked=[]
for n in range(3):
    for k in range(2):
        all_flux=[[sum(frame[k][n]) for frame in series] for series in flux]
        relative=[[f/median(series) for f in series] for series in all_flux]
        normalize=[median(value for value,fit in zip(epoch,train) if fit) for epoch in zip(*relative)]
        error=[100*abs(value/gain-1) for series,fit in zip(relative,train) if not fit
               for value,gain in zip(series,normalize)]
        colors=[[frame[k][n][0]/frame[k][n][1] for frame in series]
                for series,fit in zip(flux,train) if not fit]
        phase=[100*abs(value/median(series)-1) for series in colors for value in series]
        target=report["measurementsCompared"][n*2+k]
        assert math.isclose(p95(error),target["testAbsoluteRelativeErrorPercent"][3],abs_tol=1e-10)
        assert math.isclose(p95(phase),target["testAbsolutePhaseRatioErrorPercent"][3],abs_tol=1e-10)
        if k==1:
            dark_delta=[100*(sum(frame[1][n])/sum(frame[0][n])-1)
                        for series,fit in zip(flux,train) if not fit for frame in series]
            assert math.isclose(p95(dark_delta),target["pairedDarkChangePercent"][3],abs_tol=1e-10)
        checked.append([target["variant"],target["radiusSensorPixels"],len(error)])
receipt=dict(
    schema="BKL046_M42_GAIA_CFA_RELATIVE_PHOTOMETRY_REPLAY_V1",
    detailsSha256=sha256(raw).hexdigest(),
    independentlyRecomputed=checked,
    tolerancePercent=1e-10
)
with (root/"replica-fotometria-gaia.json").open("x",encoding="utf-8",newline="\n") as out:
    print(json.dumps(receipt,indent=2),file=out)
print(json.dumps(receipt))