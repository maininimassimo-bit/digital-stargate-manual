"""Compare row and column pedestal prediction on unseen ASI2600MC tiles."""
from collections import defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

PIN="37b53ca96a367b023e0a63cea639d63b6fc6ff2305cd83564ec246ffd8b54564"


def read(path, expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def encode(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def main(runtime,archives,calibration,historical,flat_prior,control,output):
    plan=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    receipt=json.loads(read(control/"riscontro.json",plan["controlReceiptSha256"]))
    read(control/"protocollo.json",plan["controlProtocolSha256"])
    geometry=json.loads(read(calibration/"riscontro.json",plan["tileGeometryReportSha256"]))
    prior_details=gzip.decompress(read(control/"riscontro.json.gz",receipt["detailsSha256"]))
    old={(r["series"],r["tile"],r["band"],r["phase"],r["pair"],r["axis"],r["trainingSide"]):r
         for r in json.loads(prior_details)}
    assert len(old)==receipt["heldSplits"]==15120
    sys.path.insert(0,str(runtime))
    import numpy as np

    layout=np.array(geometry["tiles"])
    assert layout.shape==(9,2) and len({tuple(row) for row in layout})==9
    neighbors={}
    for i,(x,y) in enumerate(layout):
        col=np.flatnonzero((layout[:,0]==x)&(np.arange(len(layout))!=i)).tolist()
        row=np.flatnonzero((layout[:,1]==y)&(np.arange(len(layout))!=i)).tolist()
        assert len(row)==len(col)==2 and i not in row+col and not set(row).intersection(col)
        neighbors[i]=dict(sameSensorRow=row,sameSensorColumn=col)

    code=read(control/"misura.py",plan["controlCodeSha256"]).decode()
    anchor="            residual=held-pedestal[pair]"
    assert code.count(anchor)==1
    code=code.replace(anchor,"            evaluate(group,tile,band,phase,pair,held,variance,pedestal[pair],inputs,splits)\n"+anchor)
    rows=[]
    def evaluate(group,tile,band,phase,pair,held,variance,baseline,inputs,splits):
        predictions=dict(allOtherTiles=baseline)
        for label,indices in neighbors[tile].items():
            predictions[label]=float(np.median([inputs[group,i,band,phase][1][pair].mean() for i in indices]))
        for (axis,direction),(_,test) in splits.items():
            previous=old[group,tile,band,phase,pair,axis,direction]
            assert int(test.sum())==previous["heldSamples"]
            counts={name:int(np.sum(abs((held[test]-location)/np.sqrt(variance))>plan["nominalZCut"]))
                    for name,location in predictions.items()}
            assert counts["allOtherTiles"]==previous["exceedances"]["otherTilesOnly"]
            rows.append(dict(series=group,tile=tile,band=band,phase=phase,pair=pair,axis=axis,trainingSide=direction,
                             heldSamples=int(test.sum()),predictedPedestalAdu=predictions,exceedances=counts))

    scope=dict(__file__=str(control/"misura.py"),__name__="asi_directional_tiles",evaluate=evaluate)
    exec(compile(code,scope["__file__"],"exec"),scope)
    with TemporaryDirectory(prefix="ASI2600-cross-tile-") as directory:
        replay=Path(directory)/"riscontro.json"
        scope["main"](runtime,archives,calibration,historical,flat_prior,replay)
        read(replay,plan["controlReceiptSha256"])
    assert len(rows)==len(old)

    blocks=defaultdict(list)
    for row in rows:
        blocks[row["series"],row["phase"],row["axis"]].append(row)
    summary={}
    for (group,phase,axis),cases in sorted(blocks.items()):
        results={}
        for name in plan["models"]:
            whole=[]
            for pair in range(7):
                kept=[row for row in cases if row["pair"]==pair]
                whole.append(sum(row["exceedances"][name] for row in kept)/sum(row["heldSamples"] for row in kept))
            results[name]=dict(exceedanceFraction=float(np.mean(whole)),wholePairFractions=whole)
        summary[f"{group}/{phase}/{axis}"]=results
    details=gzip.compress(encode(rows),mtime=0)
    report=dict(schema="BKL046_ASI2600MC_CROSS_TILE_DIRECTIONAL_PEDESTAL_V1",protocolSha256=PIN,summary=summary,
                heldSplits=len(rows),wholePairsPerSeries=7,detailsSha256=sha256(details).hexdigest(),
                noTargetTileInFit=True,calibratedCoverageAccepted=False,physicalCauseEstablished=False,
                scientificClosures=0,nativeExecutions=0)
    with output.with_suffix(".json.gz").open("xb") as f:
        f.write(details)
    with output.open("xb") as f:
        f.write(encode(report))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))