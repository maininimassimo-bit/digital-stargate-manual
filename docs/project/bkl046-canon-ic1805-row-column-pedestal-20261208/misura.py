"""Evaluate same-row and same-column pedestal transfer on an independent Canon dataset."""
from collections import defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

PIN="fb7bd9dc038d1c0c0add9a1b23bf200d7f01467fdf78037d76cfae9bda372621"


def read(path, expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def encode(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def main(runtime,canon,vc,historical,asi_path,output):
    plan=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    base=json.loads(read(historical/"protocollo.json",plan["historicalPolicySha256"]))
    asi=json.loads(read(asi_path,plan["asiRowReceiptSha256"]))
    assert len(base["tilesTopLeftYX"])==9 and asi["noTargetTileInFit"]
    old=json.loads(gzip.decompress(read(historical/"tutti-gli-esiti.json.gz",plan["historicalDarkDetailsSha256"])))
    code=read(historical/"verifica.py",plan["historicalDriverSha256"]).decode()
    for before,after in [
         ('(("biases",1,5),("darks",60,8))','(("biases",1,5),("darks",60,8),("flats",2.5,flat_policy["wholePairs"]))'),
         ('            eligible=[r for r in candidates if (r["iso"],r["secondsNumerator"],r["secondsDenominator"])==(800,exposure,1)]',
          '            header=(flat_policy["iso"],flat_policy["secondsNumerator"],flat_policy["secondsDenominator"]) if group=="flats" else (800,exposure,1)\n'
          '            eligible=[r for r in candidates if (r["iso"],r["secondsNumerator"],r["secondsDenominator"])==header]'),
         ('                    frames.append([img[y:y+size,x:x+size].copy() for y,x in plan["tilesTopLeftYX"]])',
          '                    cutouts=[img[y:y+size,x:x+size].copy() for y,x in plan["tilesTopLeftYX"]]\n'
          '                    if group=="flats" and any(window.max()>=decoded.white_level for window in cutouts):\n'
          '                        raise ValueError("Flat samples reach the RAW white level")\n'
          '                    frames.append(cutouts)'),
         ('                            models={}',
          '                            observe(group,tile,band,pair,phase,sums[pair],predictions["sharedWeights"])\n'
          '                            models={}'),
    ]:
        assert code.count(before)==1,before
        code=code.replace(before,after)
    samples={}
    def observe(group,tile,band,pair,phase,sums,variance):
        key=group,tile,band,pair,phase
        assert key not in samples and variance>0
        samples[key]=(sums,variance)

    scope=dict(__file__=str(historical/"verifica.py"),__name__="canon_flat_extension",flat_policy=plan["canonFlatMetadata"],
               observe=observe)
    exec(compile(code,scope["__file__"],"exec"),scope)
    with TemporaryDirectory(prefix="Canon-IC1805-flats-held-") as directory:
        replay=Path(directory)/"base"
        scope["main"](runtime,canon,vc,historical/"protocollo.json",replay)
        merged=json.loads(gzip.decompress((replay/"tutti-gli-esiti.json.gz").read_bytes()))
    assert [row for row in merged if row["series"] in ("biases","darks")]==old
    import numpy as np

    geometry=base["tilesTopLeftYX"]
    fits={}
    for i,(y,x) in enumerate(geometry):
        same_row=[j for j,(yy,xx) in enumerate(geometry) if yy==y and j!=i]
        same_col=[j for j,(yy,xx) in enumerate(geometry) if xx==x and j!=i]
        assert len(same_row)==len(same_col)==2 and not set(same_row)&set(same_col)
        fits[i]=dict(allOtherTiles=[j for j in range(len(geometry)) if j!=i],
                     sameSensorRow=same_row,sameSensorColumn=same_col)
    details=[]
    for (group,tile,band,pair,phase),(values,variance) in samples.items():
        others={}
        for i in fits[tile]["allOtherTiles"]:
            key=group,i,band,pair,phase
            if key in samples:
                others[i]=float(samples[key][0].mean())
        if len(others)!=8:
            details.append(dict(series=group,tile=tile,band=band,pair=pair,phase=phase,status="INCOMPLETE_OTHER_TILES"))
            continue
        locations={name:float(np.median([others[i] for i in indices])) for name,indices in fits[tile].items()}
        locations["noPedestal"]=0.0
        counts={name:int(np.sum(abs((values-loc)/np.sqrt(variance))>plan["nominalZCut"])) for name,loc in locations.items()}
        details.append(dict(series=group,tile=tile,band=band,pair=pair,phase=phase,status="EVALUATED",
                            sums=len(values),exceedances=counts))
    summary={}
    groups=defaultdict(list)
    for row in details:
        groups[row["series"],row["phase"]].append(row)
    for (group,phase),rows in sorted(groups.items()):
        valid=[row for row in rows if row["status"]=="EVALUATED"]
        result={}
        for model in plan["models"]:
            whole={}
            for pair in sorted({row["pair"] for row in valid}):
                kept=[row for row in valid if row["pair"]==pair]
                whole[str(pair)]=sum(row["exceedances"][model] for row in kept)/sum(row["sums"] for row in kept)
            result[model]=dict(wholePairFractions=whole,exceedanceFraction=(
                float(np.mean(list(whole.values()))) if whole else None))
        summary[f"{group}/{phase}"]=dict(evaluated=len(valid),insufficient=len(rows)-len(valid),models=result)
    payload=gzip.compress(encode(details),mtime=0)
    report=dict(schema="BKL046_CANON_IC1805_DIRECTIONAL_PEDESTAL_TRANSFER_V1",protocolSha256=PIN,summary=summary,
                historicalNonilluminatedRowsReplayed=len(old),heldCases=len(details),detailsSha256=sha256(payload).hexdigest(),
                physicallyMatchedDarkFlat=False,calibratedCoverageAccepted=False,
                scientificClosures=0,nativeExecutions=0)
    with output.with_suffix(".json.gz").open("xb") as f:
        f.write(payload)
    with output.open("xb") as f:
        f.write(encode(report))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))