"""Check whether known filament geometry predicts an unsafe affine background fit."""
from hashlib import sha256
import json
from pathlib import Path
import sys


DRIVER="BKL046-ZTF-Filamenti-Segnale-Spurio-Maschera-20261207/controllo-nullo.py"
BASE="BKL046-ZTF-Filamenti-Segnale-Spurio-Maschera-20261207/riscontro.json"
ENSEMBLE="BKL046-ZTF-Fondo-Ensemble-Spaziale-20261207/riscontro.json"
PINS={
    DRIVER:"95d4f419803cda851d282797ba47348d9d07fabfe3f54bb38990702db186d08b",
    BASE:"8b42ccd64e5bb77439f55da515309a161c75c8c3f71b9112d75eb17f3cdb1e97",
    ENSEMBLE:"c3534409de672ce33b7359287cf3b4b9b444deee0a3ec0e9485f9120f0f99f12",
}
ROOTS=(
    "BKL046-ZTF-Filamenti-Forma-Maschera-20261207/fonti",
    "BKL046-ZTF-Fondo-Guadagno-Notti-20261207",
    "BKL046-ACS-WFC-runtime-7.2.0",
    "BKL046-ZTF-Filamenti-Iniezione-Pixel-20261207",
    "BKL046-ZTF-Filamenti-Maschera-Da-Altre-Notti-20261207",
    "BKL046-ZTF-Filamenti-Campo-Indipendente-20261207",
)
LIMIT=.05


def need(condition,message):
    if not condition:
        raise ValueError(message)


def pinned(root,file):
    raw=(root/file).read_bytes()
    need(sha256(raw).hexdigest()==PINS[file],"SOURCE:"+file)
    return raw


def predicted_response(np,design,shape,aperture,usable):
    if not aperture.any() or usable.sum()<12 or np.linalg.matrix_rank(design[usable])!=3:
        return None
    fit=np.linalg.lstsq(design[usable],shape[usable],rcond=None)[0]
    return float((shape[aperture]-design[aperture]@fit).sum()/shape[aperture].sum())


def decision(values):
    return all(value is not None and abs(1-value)<=LIMIT for value in values)


def main(root):
    source=pinned(root,DRIVER).decode("utf-8-sig")
    previous=json.loads(pinned(root,BASE))
    ensemble=json.loads(pinned(root,ENSEMBLE))["fields"]
    forecasts={}

    def predict(np,field,key,mask_for,original,design,x,y,shape,aperture,frozen):
        # The inputs end here. No injected level, flux outcome, or brightness enters the forecast.
        groups=(x>=np.median(x)).astype(int)+2*(y>=np.median(y)).astype(int)
        full=[predicted_response(np,design,shape,aperture,~row) for row in frozen]
        omissions=[[] for _ in full]
        for g in range(4):
            training=groups!=g
            if int(training.sum())<12 or np.linalg.matrix_rank(design[training])!=3:
                for values in omissions:
                    values.append(None)
                continue
            try:
                masks=mask_for(original[:,training],design[training],x[training],y[training])
            except ValueError as error:
                if str(error)!="Nonpositive residual scale":
                    raise
                for values in omissions:
                    values.append(None)
                continue
            for n,mask in enumerate(masks):
                usable=training.copy()
                usable[training]=~mask
                omissions[n].append(predicted_response(np,design,shape,aperture,usable))
        need((field,key) not in forecasts,"FORECAST_REPEATED")
        forecasts[field,key]=(full,omissions)

    hook="        cases = {}\n        for amplitude"
    need(source.count(hook)==1,"NULL_DRIVER_HOOK")
    source=source.replace(hook,"        guard_predict(np,field,key,mask_for,original,design,xs,ys,expected,aperture,starting)\n"+hook)
    end='with output.open("x", encoding="utf-8", newline="\\n") as writer:'
    need(source.count(end)==1,"NULL_DRIVER_OUTPUT")
    scope=dict(__name__="m20_background_forecast",guard_predict=predict)
    saved=sys.argv
    try:
        sys.argv=[str(root/DRIVER),*[str(root/p) for p in ROOTS],str(root)]
        exec(compile(source[:source.index(end)],str(root/DRIVER),"exec"),scope)
    finally:
        sys.argv=saved
    need(scope["report"]==previous,"ORIGINAL_NULL_REPLAY")
    result={}
    for field,cases in ensemble.items():
        rows=[]
        for case in cases:
            key,held=case["case"],case["heldIndex"]
            response,omitted=forecasts[field,key]
            full=response[held]
            folds=omitted[held]
            need(len(folds)==4 and case["state"]=="MEASURED","TRUTH_SUPPORT")
            # The frozen code also records the exact donor-only control for this exposure.
            truth=previous["fields"][field]["cases"][key][str(int(case["amplitudeDn"]))]["perNight"][held]
            need(truth["apertureSpuriousFractionOfCounterfactualSignal"]==case["fullFieldSpuriousFraction"],
                 "NULL_CROSSCHECK")
            actual=decision([case["fullFieldSignalRecovery"]]) and abs(case["fullFieldSpuriousFraction"])<=LIMIT
            rows.append(dict(case=key,heldIndex=held,amplitudeDn=case["amplitudeDn"],predictedFullResponse=full,
                predictedWithOmissions=folds,fullOnlyAccept=decision([full]),allQuadrantsAccept=decision([full,*folds]),
                observedAdaptiveRecovery=case["fullFieldSignalRecovery"],
                observedDonorOnlyFraction=case["fullFieldSpuriousFraction"],observedPassBoth=actual))
        observers={}
        for rule in ("fullOnlyAccept","allQuadrantsAccept"):
            accepted=sum(row[rule] for row in rows)
            false_accept=sum(row[rule] and not row["observedPassBoth"] for row in rows)
            missed=sum(not row[rule] and row["observedPassBoth"] for row in rows)
            observers[rule]=dict(accepted=accepted,falseAccept=false_accept,missedPass=missed,
                                 trueAccept=accepted-false_accept)
        result[field]=dict(rows=rows,summary=observers,total=len(rows))
    need(sum(item["total"] for item in result.values())==112,"FORECAST_ROSTER")
    return dict(schema="BKL046_ZTF_DIFFUSE_GEOMETRY_FORECAST_V1",pins=PINS,
                threshold=LIMIT,independentField="Cygnus",usesKnownMorphology=True,
                usesInjectedPixelValuesToDecide=False,result=result,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
