"""Compare the held flat uncertainty scale with the local pedestal model fixed."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

PIN="4fa3348d1b9280750d71a7969f1b2d78986097143bf943c1457f5b6ee0ffd9c0"


def read(path, expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def main(runtime,archives,calibration,pedestal,signal_path,output):
    plan=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    earlier=json.loads(read(pedestal/"riscontro.json",plan["pedestalReceiptSha256"]))
    read(pedestal/"protocollo.json",plan["pedestalProtocolSha256"])
    signal=json.loads(read(signal_path,plan["signalReceiptSha256"]))
    scores={(row["pair"],row["tile"],row["band"]):row for row in signal["holdoutRows"]}
    assert len(scores)==len(signal["holdoutRows"])==252
    code=read(pedestal/"verifica.py",plan["pedestalDriverSha256"]).decode()
    anchor="            modes = {}"
    assert code.count(anchor)==1
    code=code.replace(anchor,'            observe(tile, band, phase, pair, held, shared, variance, predicted["medianOtherTiles"])\n'+anchor)
    tests=[]
    source_rows={(row["pair"],row["tile"],row["band"],row["phase"]):row for row in earlier["rows"]}

    def observe(tile,band,phase,pair,held,shared,variance,location):
        import numpy as np
        spec=scores[pair,tile,band]
        baseline=source_rows[pair,tile,band,phase]
        assert location==baseline["modes"][plan["center"]]["predictedLocation"]
        models={key:spec["outcomes"][key]["predictedVarianceAdu2"]*shared for key in ("constantPerParity","linearPerParity")}
        models["historicalSameTileOtherPairs"]=variance
        residual=held-location
        measured=float(np.var(residual,ddof=1))
        assert measured>0
        test={}
        for key,predicted in models.items():
            assert predicted>0
            values=residual/np.sqrt(predicted)
            test[key]=dict(predictedVarianceAdu2=float(predicted),varianceRatio=predicted/measured,
                           exceedances=int(np.sum(abs(values)>plan["nominalZCut"])))
        assert test["historicalSameTileOtherPairs"]["exceedances"]==baseline["modes"][plan["center"]]["exceedances"]
        tests.append(dict(tile=tile,band=band,phase=phase,pair=pair,samples=len(held),outsideTrainingSignal=spec["outsideTrainingSignal"],
                          measuredVarianceAdu2=measured,models=test))

    scope=dict(__file__=str(pedestal/"verifica.py"),__name__="asi_pedestal_replay",observe=observe)
    exec(compile(code,scope["__file__"],"exec"),scope)
    with TemporaryDirectory(prefix="ASI2600-joint-predictor-") as directory:
        replay=Path(directory)/"riscontro.json"
        scope["main"](runtime,archives,calibration,replay)
        read(replay,plan["pedestalReceiptSha256"])
    assert len(tests)==len(source_rows)==1260

    import numpy as np
    summary={}
    for phase in range(5):
        phase_rows=[row for row in tests if row["phase"]==phase]
        summary[str(phase)]={}
        for key in plan["models"]:
            by_pair=[]
            for pair in range(7):
                group=[row for row in phase_rows if row["pair"]==pair]
                by_pair.append(sum(row["models"][key]["exceedances"] for row in group)/sum(row["samples"] for row in group))
            ratios=np.asarray([row["models"][key]["varianceRatio"] for row in phase_rows])
            summary[str(phase)][key]=dict(wholePairFractions=by_pair,exceedanceFraction=float(np.mean(by_pair)),
                                         medianVarianceRatio=float(np.median(ratios)),
                                         medianAbsoluteVarianceError=float(np.median(abs(ratios-1))),
                                         p95AbsoluteVarianceError=float(np.percentile(abs(ratios-1),95)))
    result=dict(schema="BKL046_ASI2600MC_PEDESTAL_AND_VARIANCE_CHECK_V1",protocolSha256=PIN,rows=tests,summary=summary,
                chronologicalFlatPairs=7,heldCases=len(tests),lightLevels=1,calibratedCoverageAccepted=False,
                doseLinearityQualified=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))