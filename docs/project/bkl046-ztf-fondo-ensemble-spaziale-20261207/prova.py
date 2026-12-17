"""Compare spatially ensembled diffuse backgrounds against the frozen full-field fit."""
from hashlib import sha256
import json
from pathlib import Path
import sys


DRIVER="BKL046-ZTF-Fondo-Controllo-Spaziale-Tre-Campi-20261207/verifica.py"
BASE="BKL046-ZTF-Fondo-Controllo-Spaziale-Tre-Campi-20261207/riscontro.json"
PINS={
    DRIVER:"8a808bd48eb09d1c8f3d02d17852daDE16be70e1fc4f716e02c7ba7873959763".lower(),
    BASE:"997a1e956f59128041bcd9124cdac9750c32f94ac4f0c9ba13f3255c730ac375",
}


def need(condition,message):
    if not condition:
        raise ValueError(message)


def pinned(root,file):
    raw=(root/file).read_bytes()
    need(sha256(raw).hexdigest()==PINS[file],"SOURCE:"+file)
    return raw


def patch(source,old,new):
    need(source.count(old)==1,"INTERFACE:"+old)
    return source.replace(old,new)


def main(root):
    source=pinned(root,DRIVER).decode("utf-8-sig")
    previous=json.loads(pinned(root,BASE))
    evidence={}

    def aggregate(np,field,key,label,hold,aperture,far,benchmark,baseline,actual,original_signal,full_ratio,predictions):
        row=dict(case=key,amplitudeDn=float(label),heldIndex=hold,folds=len(predictions),fullFieldSpuriousFraction=baseline,
                 fullFieldSignalRecovery=full_ratio)
        if len(predictions)!=4:
            row["state"]="INSUFFICIENT_ENSEMBLE_SUPPORT"
        else:
            p0,p1,p2=np.median(np.asarray(predictions),axis=0)
            fake=p0-p1
            response=(actual-original_signal)+p0-p2
            row.update(state="MEASURED",ensembleSpuriousFraction=float(fake[aperture].sum()/benchmark),
                       ensembleSignalRecovery=float(response[aperture].sum()/benchmark),
                       ensembleFarAbsoluteP90Dn=float(np.percentile(np.abs(fake[far]),90)) if far.any() else None)
        evidence.setdefault(field,[]).append(row)

    source=patch(source,"aperture,far,benchmark,baseline):",
                         "aperture,far,benchmark,baseline,actual,full_ratio):")
    source=patch(source,"        folds=[]","        folds=[]\n        predictions=[]")
    source=patch(source,"            effect=design@(fits[0]-fits[1])",
        "            injected_coeff=np.linalg.lstsq(subset[~changed],actual[training][~changed],rcond=None)[0]\n"
        "            predictions.append([design@fits[0],design@fits[1],design@injected_coeff])\n"
        "            effect=design@(fits[0]-fits[1])")
    source=patch(source,'        outcomes=[row["apertureSpuriousFraction"]',
        "        benchmark_fraction=float(baseline[aperture].sum()/benchmark)\n"
        "        aggregate(np,field,key,label,hold,aperture,far,benchmark,benchmark_fraction,actual,original[hold],full_ratio,predictions)\n"
        '        outcomes=[row["apertureSpuriousFraction"]')
    source=patch(source,"ys,aperture,far,benchmark,effect)",
        "ys,aperture,far,benchmark,effect,injected[hold],earlier['perNight'][hold]['adaptiveFluxRatio'])")
    scope=dict(__name__="m20_background_ensemble",aggregate=aggregate)
    exec(compile(source,str(root/DRIVER),"exec"),scope)
    actual=scope["check_fields"](root)
    need(actual==previous and set(evidence)=={"Orion","M20","Cygnus"},"OMISSION_REPLAY")
    summary={}
    for field,cases in evidence.items():
        measured=[case for case in cases if case["state"]=="MEASURED"]
        need(len(cases)==len(previous["result"][field]),"ENSEMBLE_ROSTER")
        def metrics(prefix):
            fake=[abs(row[prefix+"SpuriousFraction"]) for row in measured]
            lost=[abs(1-row[prefix+"SignalRecovery"]) for row in measured]
            need(all(a>=0 and b>=0 for a,b in zip(fake,lost,strict=True)),"METRIC_VALUE")
            return dict(maxAbsoluteSpuriousFraction=max(fake),maxAbsoluteRecoveryError=max(lost),
                        casesWithinFivePercentForBoth=sum(a<=.05 and b<=.05 for a,b in zip(fake,lost,strict=True)))
        summary[field]=dict(measured=len(measured),total=len(cases),fullField=metrics("fullField"),
                            ensemble=metrics("ensemble"))
    return dict(schema="BKL046_ZTF_DIFFUSE_DONOR_BACKGROUND_ENSEMBLE_V1",pins=PINS,
                method="Pixelwise median of four affine predictions trained with different omitted quadrants.",
                heldRecoveredResponseAndDonorOnlyArtifactEvaluated=True,
                fields=evidence,summary=summary,scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
