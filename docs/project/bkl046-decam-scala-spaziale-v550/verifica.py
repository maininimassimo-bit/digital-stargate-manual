import hashlib
import json
import sys
from pathlib import Path

here=Path(__file__).parent
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np

raw=(here.parent/"BKL046-DECam-S12-scala-fotometrica-v549/riscontro.json").read_bytes()
sha=lambda data:hashlib.sha256(data).hexdigest()
if sha(raw)!="9ef600692f4ca2acd5063432d1c93b831800d0fae9ce3533e9c482b610b19ea8":
    raise ValueError("Frozen cohort differs")
data=json.loads(raw)["results"]["backgroundSensitivity"]["pairs"]
plan_raw=(here/"protocollo.json").read_bytes()


def fit_surface(design, value, train):
    keep=train.copy()
    for iteration in range(4):
        beta,_,rank,_=np.linalg.lstsq(design[keep],value[keep],rcond=None)
        if rank!=3:
            raise ValueError("Spatial model not identifiable")
        if iteration==3:
            return beta,int(keep.sum())
        residual=value-design@beta
        mid=float(np.median(residual[keep]))
        mad=float(np.median(np.abs(residual[keep]-mid)))
        if mad==0:
            return beta,int(keep.sum())
        keep=train&(np.abs(residual-mid)<=4*1.4826*mad)
        if keep.sum()<15:
            raise ValueError("Insufficient control support after clipping")


output=[]
for pair in data:
    rows=pair["controlPoints"]
    if len(rows)!=160:
        raise ValueError("Control coverage differs")
    pos=np.array([[r["x"],r["y"]] for r in rows],dtype=float)
    design=np.column_stack((np.ones(len(rows)),pos[:,0]/2048-.5,pos[:,1]/4096-.5))
    halves=np.array([r["half"] for r in rows])
    measured={rad:np.log([row["ratios"][rad] for row in rows]) for rad in ("8","12")}
    measured["pairedGrowth"]=measured["8"]-measured["12"]
    splits=[]
    for split in (0,1):
        train=halves==split
        hold=~train
        if min(train.sum(),hold.sum())<15:
            raise ValueError("Insufficient split support")
        comparisons={}
        for radius, value in measured.items():
            baseline=float(np.median(value[train]))
            p0=float(np.quantile(np.abs(np.exp(value[hold]-baseline)-1),.95))
            if radius in ("8","12"):
                original=pair["relativeCalibration"][split]["radii"][radius]["heldP95"]
                if not np.isclose(p0,original,rtol=0,atol=1e-14):
                    raise ValueError("Original scalar result differs")
            beta,kept=fit_surface(design,value,train)
            pred=design[hold]@beta
            p1=float(np.quantile(np.abs(np.exp(value[hold]-pred)-1),.95))
            comparisons[radius]={"constantHeldP95":p0,"spatialHeldP95":p1,
                                 "coefficients":beta.tolist(),"trainingKept":kept}
        splits.append({"split":split,"training":int(train.sum()),"held":int(hold.sum()),
                       "comparisons":comparisons})
    output.append({"archiveMd5":pair["archiveMd5"],"splits":splits,
                   "spatialScaleQualified":all(split["comparisons"][rad]["spatialHeldP95"]<=.05
                                               for split in splits for rad in ("8","12"))})
print(json.dumps({"schema":"BKL046_DECAM_HELD_SPATIAL_PHOTOMETRIC_SCALE_V1","protocolSha256":sha(plan_raw),
                  "results":output,"longFluxRecoveryMeasured":False,"scientificClosure":False},
                 indent=2,sort_keys=True))
