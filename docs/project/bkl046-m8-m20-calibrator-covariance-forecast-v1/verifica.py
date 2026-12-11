from collections import defaultdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

base=Path(__file__).resolve().parent
source=Path(r"O:\BKL046-M8-M20-varianza-segnale-v1")
calibrators=Path(r"O:\BKL046-CFA-M8-M20-calibratori-v1")

def sha(raw):
    return sha256(raw).hexdigest()

def pinned(path,digest):
    raw=path.read_bytes()
    assert sha(raw)==digest,path
    return raw

def load(plan):
    helper=run_path(r"O:\BKL046-ACS17979-visite-riuscite-v1\verifica-carica-17979.py")
    packages=Path(helper["np"].__file__).parent.parent
    entry=source/"misura.py"
    raw=pinned(entry,plan["sourceCode"])
    expected=pinned(source/"riscontro.json",plan["sourceReport"])
    result={"__name__":"__main__"}
    with TemporaryDirectory(dir=base) as folder:
        path=Path(folder)/"source.json"
        argv=sys.argv
        try:
            sys.argv=[str(entry),str(source/"protocollo.json"),str(calibrators),str(packages),str(path)]
            exec(compile(raw,str(entry),"exec"),result)
        finally:
            sys.argv=argv
        assert path.read_bytes()==expected
    return result

def windows(array):
    height,width=array.shape
    h,w=height//8,width//8
    return array[:h*8,:w*8].reshape(h,8,w,8).transpose(0,2,1,3).reshape(h*w,64)

def core_matrix(np,phase):
    u,v=phase
    result=np.zeros((49,64))
    for y,x in product(range(7),repeat=2):
        target=y*7+x
        for dy,wy in ((0,1-v),(1,v)):
            for dx,wx in ((0,1-u),(1,u)):
                result[target,8*(y+dy)+x+dx]=wy*wx
    np.testing.assert_allclose(result.sum(axis=1),1,rtol=0,atol=1e-14)
    return result

def aperture(np,side):
    y,x=np.mgrid[-3:4,-3:4]
    extent=np.maximum(np.abs(x),np.abs(y))
    center=extent<=side//2
    border=extent==3
    w=np.where(center,1.,np.where(border,-center.sum()/border.sum(),0.))
    np.testing.assert_allclose([w.sum(),(w*x).sum(),(w*y).sum()],[0,0,0],rtol=0,atol=1e-14)
    return w.reshape(-1)

def collect(data):
    np=data["np"]
    expected={(r["pair"],r["parity"],r["tile"]):r for r in data["rows"]}
    samples=[]
    training=defaultdict(list)
    for pair,train_pair in enumerate(data["roles"]):
        for tile,train_tile in enumerate(data["train_tiles"]):
            if bool(train_pair)!=bool(train_tile):
                continue
            for c,parity in enumerate(data["plan"]["parities"]):
                a,b=data["flats"][pair,:,tile,c]
                d1,d2=data["dark"][pair,:,tile,c]
                row=expected[pair,parity,tile]
                alpha=row["illuminationRatio"]
                valid=data["mask"][tile,c]&(a<data["plan"]["rawSaturationAdu"])&(b<data["plan"]["rawSaturationAdu"])
                assert int(valid.sum())==row["usableSamples"]
                keep=windows(valid).all(axis=1)
                assert int(keep.sum())>=48
                for kind,image in (("flat",(a-alpha*b)/np.sqrt(1+alpha*alpha)),("shortDark",(d1-d2)/np.sqrt(2))):
                    cropped=windows(image)[keep]
                    cov=np.cov(cropped,rowvar=False,ddof=1)
                    sig=np.sqrt(np.diag(cov))
                    assert np.isfinite(cov).all() and np.all(sig>0)
                    if train_pair:
                        training[parity,kind].append(cov)
                    else:
                        samples.append((parity,kind,pair,tile,len(cropped),cov,sig))
    assert len(training)==8 and all(len(rows)==72 for rows in training.values())
    assert len(samples)==408
    return samples,{key:np.mean(rows,axis=0) for key,rows in training.items()}

def main():
    assert sys.argv[1:] in ([],["--verify"])
    path=base/"protocollo.json"
    pin=(base/"protocollo.sha256").read_text().strip()
    plan=json.loads(pinned(path,pin).decode("utf-8-sig"))
    physical=load(plan)
    np=physical["np"]
    samples,models=collect(physical)
    arms={(tuple(phase),side):(core_matrix(np,phase),aperture(np,side))
          for phase in plan["phasexy"] for side in (3,5)}
    previous=Path(r"O:\BKL046-M8-M20-covarianza-aperture-calibratori-v1\riscontro.json")
    previous_rows=json.loads(pinned(previous,plan["previousTrialsSha256"]))["heldOutResults"]
    expected={(r["arm"],r["pair"],r["tile"]):r["empiricalVariance"] for r in previous_rows}
    assert len(expected)==len(previous_rows)==3264
    rows=[]
    lookup=defaultdict(list)
    for parity,kind,pair,tile,support,cov,_ in samples:
        model=models[parity,kind]
        trained_diagonal=np.diag(model)
        for (phase,side),(matrix,a) in arms.items():
            w=a@matrix
            variance=float(w@cov@w)
            predictors=dict(outputDiagonal=float(np.square(a)@np.square(matrix)@trained_diagonal),
                      sharedInputDiagonal=float(np.square(w)@trained_diagonal),trainedFull=float(w@model@w))
            assert variance>0 and min(predictors.values())>0
            if phase==(0,0):
                assert np.isclose(predictors["outputDiagonal"],predictors["sharedInputDiagonal"],rtol=1e-13,atol=1e-12)
            ratios={key:float(np.sqrt(value/variance)) for key,value in predictors.items()}
            key=f"{parity}/{kind}/{phase[0]},{phase[1]}/{side}"
            assert variance==expected[key,pair,tile]
            record=dict(arm=key,pair=pair,tile=tile,windows=support,empiricalVariance=variance,ratios=ratios)
            rows.append(record)
            lookup[key].append(record)
    assert len(rows)==3264 and len(lookup)==64
    summary={}
    for key,cohort in sorted(lookup.items()):
        assert len(cohort)==51
        results={}
        for predictor in cohort[0]["ratios"]:
            values=np.array([r["ratios"][predictor] for r in cohort])
            results[predictor]=dict(medianRatio=float(np.median(values)),
                        p90RelativeError=float(np.quantile(np.abs(values-1),.9)))
        summary[key]=results
    report=dict(protocolSha256=pin,sourceVarianceReplayIdentical=True,heldOutResults=rows,summary=summary,
        trainingPairsAndTilesDisjoint=True,heldoutVarianceUsedInPrediction=False,calibratedTransferToScience=False,nativeExecutions=0,scientificClosures=0)
    raw=(json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    output=base/"riscontro.json"
    if sys.argv[1:]:
        assert output.read_bytes()==raw
    else:
        with output.open("xb") as handle:
            handle.write(raw)
    for group in ("all","fractional"):
        selected=[value for key,value in summary.items() if group=="all" or "/0,0/" not in key]
        print(group,len(selected),json.dumps({name:dict(medianP90=float(np.median([entry[name]["p90RelativeError"] for entry in selected])),
            betterThanOutputDiagonal=sum(entry[name]["p90RelativeError"]<entry["outputDiagonal"]["p90RelativeError"] for entry in selected))
            for name in ("outputDiagonal","sharedInputDiagonal","trainedFull")}))

if __name__=="__main__":
    main()
