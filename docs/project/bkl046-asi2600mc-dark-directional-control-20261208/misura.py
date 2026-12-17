"""Run spatially held flat-background estimators on illuminated and dark real exposures."""
from collections import defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

PIN="ef8894c2702c18dea921f14ecf9271cbc3deaf120ea78ead6deeff97fbbfa9cd"


def read(path, expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def encode(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def main(runtime,archives,calibration,historical,flat_prior,output):
    plan=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    read(historical/"protocollo.json",plan["historicalProtocolSha256"])
    old_flat=json.loads(read(flat_prior,plan["priorLocalFlatSha256"]))
    assert old_flat["wholeExposurePairs"]==7 and old_flat["heldSplits"]==5040
    code=read(historical/"verifica.py",plan["historicalDriverSha256"]).decode()
    series='SERIES = {"dark":("Darks_180s.zip","Dark",180), "shortDark":("Offsets_3s.zip","Bias",3)}'
    sample="                    empirical=np.var(sums,axis=1,ddof=1)"
    assert code.count(series)==code.count(sample)==1
    code=code.replace(series,series[:-1]+', "flat":("Flats_3s.zip","Flat",3)}')
    code=code.replace(sample,sample+"\n                    observe(group,tile,band,phase,scalar,sums,full_factor)")
    inputs={}

    def observe(group,tile,band,phase,scalar,sums,full_factor):
        key=group,tile,band,phase
        assert key not in inputs
        inputs[key]=(scalar,sums,full_factor)

    scope=dict(__file__=str(historical/"verifica.py"),__name__="asi_directional_controls",observe=observe)
    exec(compile(code,scope["__file__"],"exec"),scope)
    established=json.loads(gzip.decompress(read(historical/"tutti-gli-esiti.json.gz",plan["archivedDarkDetailsSha256"])))
    with TemporaryDirectory(prefix="ASI2600-directional-control-") as directory:
        replay=Path(directory)/"base"
        scope["main"](runtime,archives,calibration,historical/"protocollo.json",replay)
        merged=json.loads(gzip.decompress((replay/"tutti-gli-esiti.json.gz").read_bytes()))
    assert [row for row in merged if row["series"] in ("dark","shortDark")]==established
    assert len(inputs)==3*9*4*5
    import numpy as np

    ny,nx=plan["nativeBlocks"]
    assert nx==ny==21 and plan["gapBlocksPerAxis"]==1
    x,y=[axis.ravel() for axis in np.meshgrid(np.arange(nx),np.arange(ny))]
    design=np.column_stack([np.ones(nx*ny),(x-10)/10,(y-10)/10])
    splits={}
    for axis,coordinate in (("x",x),("y",y)):
        low,high=coordinate<10,coordinate>10
        assert low.sum()==high.sum()==210 and not (low&high).any()
        splits[axis,"lower"]=(low,high)
        splits[axis,"upper"]=(high,low)
    rows=[]
    for (group,tile,band,phase),(scale,sums,shared) in inputs.items():
        assert sums.shape==(7,nx*ny)
        others=np.stack([inputs[group,i,band,phase][1].mean(axis=1) for i in range(9) if i!=tile])
        pedestal=np.median(others,axis=0)
        for pair,held in enumerate(sums):
            mask=np.arange(len(sums))!=pair
            variance=float(scale[mask].mean()*shared)
            assert variance>0
            residual=held-pedestal[pair]
            for (axis,direction),(learn,test) in splits.items():
                coef,_,rank,_=np.linalg.lstsq(design[learn],residual[learn],rcond=None)
                assert rank==3
                predictors=dict(otherTilesOnly=0,localMedian=np.median(residual[learn]),localPlane=design[test]@coef)
                cut=plan["nominalZCut"]
                counts={name:int(np.sum(abs((residual[test]-predicted)/np.sqrt(variance))>cut))
                        for name,predicted in predictors.items()}
                rows.append(dict(series=group,tile=tile,band=band,phase=phase,pair=pair,axis=axis,trainingSide=direction,
                                 heldSamples=int(test.sum()),exceedances=counts))
    assert len(rows)==15120
    grouped=defaultdict(list)
    for row in rows:
        grouped[row["series"],row["phase"],row["axis"]].append(row)
    summary={}
    for (group,phase,axis),cases in sorted(grouped.items()):
        results={}
        for name in ("otherTilesOnly","localMedian","localPlane"):
            whole=[]
            for pair in range(7):
                blocks=[row for row in cases if row["pair"]==pair]
                whole.append(sum(row["exceedances"][name] for row in blocks)/sum(row["heldSamples"] for row in blocks))
            results[name]=dict(exceedanceFraction=float(np.mean(whole)),wholePairFractions=whole)
        summary[f"{group}/{phase}/{axis}"]=results
    details=gzip.compress(encode(rows),mtime=0)
    report=dict(schema="BKL046_ASI2600MC_DIRECTIONAL_PEDESTAL_DARK_CONTROL_V1",protocolSha256=PIN,summary=summary,
                historicalDarkRowsReplayed=len(established),heldSplits=len(rows),wholePairsPerSeries=7,
                matchedDurationControlAndDark180=True,detailsSha256=sha256(details).hexdigest(),
                varianceEstimatorIdenticalAcrossSeries=True,physicalCauseEstablished=False,calibratedCoverageAccepted=False,
                scientificClosures=0,nativeExecutions=0)
    with output.with_suffix(".json.gz").open("xb") as f:
        f.write(details)
    with output.open("xb") as f:
        f.write(encode(report))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))