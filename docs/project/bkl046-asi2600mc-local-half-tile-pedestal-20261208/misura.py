"""Check whether residual flat background transfers to the excluded half of a tile."""
from collections import defaultdict
import gzip
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

PIN="9b0d91b89c56d7910ec3a1d06f855248b146e060a41e68e94ab6e4cea908cc8b"


def read(path, expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def encode(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def main(runtime,archives,calibration,pedestal,signal_path,prior,output):
    plan=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    read(prior/"protocollo.json",plan["jointPolicySha256"])
    code=read(prior/"misura.py",plan["jointCodeSha256"]).decode()
    previous=json.loads(read(prior/"riscontro.json",plan["jointReceiptSha256"]))
    source={(row["pair"],row["tile"],row["band"],row["phase"]):row for row in previous["rows"]}
    assert len(source)==1260
    anchor="        assert test["
    assert code.count(anchor)==1
    code=code.replace(anchor,'        spatial(tile, band, phase, pair, residual, models[plan["frozenVarianceModel"]] if "frozenVarianceModel" in plan else models["linearPerParity"])\n'+anchor)
    sys.path.insert(0,str(runtime))
    import numpy as np

    ny,nx=plan["nativeBlocks"]
    assert nx==ny==21 and plan["gapBlocksPerAxis"]==1
    x,y=[axis.ravel() for axis in np.meshgrid(np.arange(nx),np.arange(ny))]
    design=np.column_stack([np.ones(nx*ny),(x-10)/10,(y-10)/10])
    splits={}
    for axis,coordinate in (("x",x),("y",y)):
        low,high=coordinate<10,coordinate>10
        assert low.sum()==high.sum()==210 and not (low&high).any()
        assert abs(float(coordinate[low].max())-float(coordinate[high].min()))==2
        splits[axis,"lower"]=(low,high)
        splits[axis,"upper"]=(high,low)

    results=[]
    def spatial(tile,band,phase,pair,residual,variance):
        fixture=source[pair,tile,band,phase]
        assert variance==fixture["models"][plan["frozenVarianceModel"]]["predictedVarianceAdu2"]
        assert residual.shape==(nx*ny,) and variance>0
        cut=plan["nominalZCut"]
        for (axis,direction),(learn,test) in splits.items():
            coef,_,rank,_=np.linalg.lstsq(design[learn],residual[learn],rcond=None)
            assert rank==3
            predictors=dict(otherTilesOnly=0,localMedian=np.median(residual[learn]),localPlane=design[test]@coef)
            models={}
            for name,predicted in predictors.items():
                scores=(residual[test]-predicted)/np.sqrt(variance)
                models[name]=dict(meanZ=float(scores.mean()),varianceZ=float(np.var(scores,ddof=1)),
                                  exceedances=int(np.sum(abs(scores)>cut)))
            results.append(dict(tile=tile,band=band,phase=phase,pair=pair,axis=axis,trainingSide=direction,
                                trainingSamples=int(learn.sum()),heldSamples=int(test.sum()),models=models))

    scope=dict(__file__=str(prior/"misura.py"),__name__="asi_spatial_held",spatial=spatial)
    exec(compile(code,scope["__file__"],"exec"),scope)
    with TemporaryDirectory(prefix="ASI2600-local-held-") as directory:
        replay=Path(directory)/"riscontro.json"
        scope["main"](runtime,archives,calibration,pedestal,signal_path,replay)
        read(replay,plan["jointReceiptSha256"])
    assert len(results)==5040
    grouped=defaultdict(list)
    for row in results:
        grouped[row["phase"],row["axis"]].append(row)
    summary={}
    for (phase,axis),rows in sorted(grouped.items()):
        results_by_model={}
        for name in plan["models"]:
            by_pair=[]
            for pair in range(7):
                group=[row for row in rows if row["pair"]==pair]
                by_pair.append(sum(row["models"][name]["exceedances"] for row in group)/sum(row["heldSamples"] for row in group))
            z=[row["models"][name]["meanZ"] for row in rows]
            results_by_model[name]=dict(exceedanceFraction=float(np.mean(by_pair)),wholePairFractions=by_pair,
                                        medianAbsoluteHalfMeanZ=float(np.median(np.abs(z))))
        summary[f"{phase}-{axis}"]=results_by_model
    details=gzip.compress(encode(results),mtime=0)
    report=dict(schema="BKL046_ASI2600MC_LOCAL_PEDESTAL_TRANSFER_V1",protocolSha256=PIN,fullyReplayedJointBaseline=True,
                groups=summary,heldSplits=len(results),wholeExposurePairs=7,detailsSha256=sha256(details).hexdigest(),
                oneSession=True,calibratedCoverageAccepted=False,nativeExecutions=0,scientificClosures=0)
    with output.with_suffix(".json.gz").open("xb") as f:
        f.write(details)
    with output.open("xb") as f:
        f.write(encode(report))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))