from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys


REPLAY_PIN="fbaf9f2667a07e1c63eb27c5d913e067a76cd4376ab7f48193b236f641024b07"
RECEIPT_PIN="e538a58028adee50f3075e64a11c4ccd24e23b129978fe55b780f683f506e7c3"
M8_PIN="218ffd7a24a87da24798e76ee6165f212b96029394a11cbcb89ff6425690b15b"
GAUSS_RADIUS=1.959963984540054


def read_pin(path,pin):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Frozen source differs: {Path(path).name}")
    return raw


def main():
    directory,physical,packages,dll = map(Path,sys.argv[1:])
    replay=physical/"BKL046-CFA-IC1805-risoluzione-trasferita-20261203"
    baseline=json.loads(read_pin(replay/"riscontro.json",RECEIPT_PIN))
    m8folder=physical/"BKL046-CFA-M8-M20-rumore-apertura-v1"
    m8=json.loads(read_pin(m8folder/"riscontro.json",M8_PIN))
    frozen=read_pin(replay/"verifica.py",REPLAY_PIN).decode("utf-8-sig")
    body,token,_=frozen.partition('with output.open("x",encoding="utf-8",newline="\\n") as f:')
    if not token:
        raise ValueError("Pinned read-only replay boundary differs")
    folders=[physical/f"BKL046-CFA-IC1805-{suffix}" for suffix in
             ("risoluzione-v1","v1","stelle-v1","verdi-v1","copertura-v1")]
    parameters=[*folders,physical/"BKL046-CFA-M8-M20-interpolazione-v1"/"compare.py",
                folders[1]/"rawpy-wheel",dll,packages,
                physical/"BKL046-CFA-M8-M20-risoluzione-v1"/"riscontro.json",directory/"unused.json"]
    saved=sys.argv
    scope={}
    try:
        sys.argv=[str(path) for path in (replay/"verifica.py",*parameters)]
        exec(compile(body,str(replay/"verifica.py"),"exec"),scope)
    finally:
        sys.argv=saved
    if json.loads(json.dumps(scope["rows"]))!=baseline["rows"]:
        raise ValueError("Regional transfer report did not replay")
    np=scope["np"]
    weights=scope["weights"]
    locations=scope["location"]
    captures=defaultdict(list)
    for (parity,cal,star,*_),windows in scope["captured"].items():
        captures[(parity,cal)].append((star,windows))
    rows=[]
    method_indices={"bilinear":2,"drop1Matched":3,"drop07Matched":4}
    for (parity,cal), samples in sorted(captures.items()):
        for held_out in sorted(set(locations.values())):
            train=[(star,v) for star,v in samples if locations[star]!=held_out]
            test=[(star,v) for star,v in samples if locations[star]==held_out]
            row_counts=dict(trainWindows=len(train),testWindows=len(test),
                trainTracks=len({star for star,_ in train}),testTracks=len({star for star,_ in test}))
            if set(star for star,_ in train).intersection(star for star,_ in test):
                raise ValueError("A stellar track crosses the split")
            if row_counts["testTracks"]<4 or len(test)<20:
                rows.append(dict(parity=parity,calibration=cal,heldOut=held_out,**row_counts,
                                 status="INSUFFICIENT_REGIONAL_SUPPORT"))
                continue
            training=np.asarray([sample for _,sample in train])
            held=np.asarray([sample for _,sample in test])
            for method,index in method_indices.items():
                a,b=training[:,index,:],held[:,index,:]
                for side in (3,5):
                    w=weights(side)
                    train_aperture=a@w
                    test_aperture=b@w
                    center=float(train_aperture.mean())
                    full=float(np.std(train_aperture,ddof=1))
                    diagonal=float(np.sqrt(np.var(a,axis=0,ddof=1)@(w*w)))
                    expected_cov=float(w@np.cov(a,rowvar=False,ddof=1)@w)
                    np.testing.assert_allclose(full**2,expected_cov,rtol=1e-12)
                    observed=float(np.std(test_aperture,ddof=1))
                    if min(full,diagonal,observed)<=0:
                        raise ValueError("Aperture scale is nonpositive")
                    variants={"diagonal":diagonal,"trainingCovariance":full}
                    if method=="bilinear":
                        factor=m8["summary"][parity]["byCoreSide"][str(side)]["bilinearByParity"][cal]["covarianceFactor"]
                        variants["m8TransferredFactor"]=diagonal*factor
                    result={}
                    for key,std in variants.items():
                        z=(test_aperture-center)/std
                        result[key]=dict(predictedStdAdu=std,predictedToObservedRatio=std/observed,
                                         absLogScaleError=float(abs(np.log(std/observed))),
                                         fractionWithinNormal95=float(np.mean(abs(z)<=GAUSS_RADIUS)))
                    rows.append(dict(parity=parity,calibration=cal,heldOut=held_out,method=method,side=side,
                        **row_counts,status="MEASURED",observedStdAdu=observed,
                        testMeanMinusTrainingAdu=float(test_aperture.mean()-center),predictions=result))
    summary=[]
    for method in method_indices:
        for side in (3,5):
            group=[row for row in rows if row.get("method")==method and row.get("side")==side]
            if not group:
                raise ValueError("Missing validation group")
            summary.append(dict(method=method,side=side,measuredFolds=len(group),
                models={key:dict(
                    medianAbsLogScaleError=float(np.median([r["predictions"][key]["absLogScaleError"] for r in group])),
                    medianFractionWithinNormal95=float(np.median([r["predictions"][key]["fractionWithinNormal95"] for r in group])),
                    fractionOfFoldsWithLowerScaleErrorThanDiagonal=float(np.mean([
                        r["predictions"][key]["absLogScaleError"]<r["predictions"]["diagonal"]["absLogScaleError"]
                        for r in group])))
                for key in group[0]["predictions"]}))
    out=dict(schema="BKL046_IC1805_CFA_HELD_OUT_APERTURE_COVARIANCE_V1",
             reconstructedExactRegionalBaseline=True,trainingAndTestTracksDisjoint=True,
             sourceReceiptSha256=RECEIPT_PIN,m8BilinearReceiptSha256=M8_PIN,
             rows=rows,summary=summary,independentExposureSequenceOfM8=True,
             independentStarsWithinSameIC1805Exposures=False,nativePixInsightExecutions=0,scientificClosures=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as f:
        json.dump(out,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()

