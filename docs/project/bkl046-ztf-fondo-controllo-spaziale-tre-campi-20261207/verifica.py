"""Stress-test donor-mask artifacts by omitting entire background-fit quadrants."""
from hashlib import sha256
import json
from pathlib import Path
import sys


DRIVER="BKL046-ZTF-Filamenti-Segnale-Spurio-Maschera-20261207/controllo-nullo.py"
BASE="BKL046-ZTF-Filamenti-Segnale-Spurio-Maschera-20261207/riscontro.json"
PINS={
    DRIVER:"95d4f419803cda851d282797ba47348d9d07fabfe3f54bb38990702db186d08b",
    BASE:"8b42ccd64e5bb77439f55da515309a161c75c8c3f71b9112d75eb17f3cdb1e97",
}
ROOTS=(
    "BKL046-ZTF-Filamenti-Forma-Maschera-20261207/fonti",
    "BKL046-ZTF-Fondo-Guadagno-Notti-20261207",
    "BKL046-ACS-WFC-runtime-7.2.0",
    "BKL046-ZTF-Filamenti-Iniezione-Pixel-20261207",
    "BKL046-ZTF-Filamenti-Maschera-Da-Altre-Notti-20261207",
    "BKL046-ZTF-Filamenti-Campo-Indipendente-20261207",
)


def need(condition,message):
    if not condition:
        raise ValueError(message)


def pinned(root,file):
    raw=(root/file).read_bytes()
    need(sha256(raw).hexdigest()==PINS[file],"SOURCE:"+file)
    return raw


def check_fields(root):
    source=pinned(root,DRIVER).decode("utf-8-sig")
    previous=json.loads(pinned(root,BASE))
    evidence={}

    def omitted(np,mask_for,field,key,label,hold,original,donor,design,x,y,aperture,far,benchmark,baseline):
        need(np.array_equal(original[hold],donor[hold]),"HELD_NIGHT_INJECTION")
        gx,gy=np.median(x),np.median(y)
        spatial=(x>=gx).astype(int)+2*(y>=gy).astype(int)
        folds=[]
        for g in range(4):
            training=spatial!=g
            subset=design[training]
            if training.sum()<12 or np.linalg.matrix_rank(subset)!=3:
                folds.append(dict(quadrant=g,state="INSUFFICIENT_OMISSION_TRAINING"))
                continue
            try:
                base=mask_for(original[:,training],subset,x[training],y[training])[hold]
                changed=mask_for(donor[:,training],subset,x[training],y[training])[hold]
            except ValueError as error:
                if str(error)!="Nonpositive residual scale":
                    raise
                folds.append(dict(quadrant=g,state="NONPOSITIVE_SCALE"))
                continue
            fits=[]
            for select in (~base,~changed):
                if select.sum()>=12 and np.linalg.matrix_rank(subset[select])==3:
                    fits.append(np.linalg.lstsq(subset[select],original[hold,training][select],rcond=None)[0])
            if len(fits)!=2:
                folds.append(dict(quadrant=g,state="MASKED_TRAINING_INSUFFICIENT"))
                continue
            effect=design@(fits[0]-fits[1])
            folds.append(dict(quadrant=g,state="MEASURED",trainingCells=int(training.sum()),
                omittedApertureCells=int((aperture & ~training).sum()),changedMaskCells=int((base!=changed).sum()),
                apertureMeanSpuriousLevelDn=float(effect[aperture].mean()),
                apertureSpuriousFraction=float(effect[aperture].sum()/benchmark),
                farP90AbsoluteDn=float(np.percentile(np.abs(effect[far]),90)) if far.any() else None))
        outcomes=[row["apertureSpuriousFraction"] for row in folds if row["state"]=="MEASURED"]
        evidence.setdefault(field,[]).append(dict(case=key,amplitudeDn=float(label),heldIndex=hold,
            apertureCells=int(aperture.sum()),baselineFraction=float(baseline[aperture].sum()/benchmark),
            sensitivityRange=[min(outcomes),max(outcomes)] if outcomes else None,folds=folds))

    start='                per_night.append({\n                    "state": "MEASURED"'
    need(source.count(start)==1,"NULL_TEST_INTERFACE")
    source=source.replace(start,"                check_omission(np,mask_for,field,key,label,hold,original,donor_only,design,xs,ys,aperture,far,benchmark,effect)\n"+start)
    end='with output.open("x", encoding="utf-8", newline="\\n") as writer:'
    need(source.count(end)==1,"NULL_TEST_OUTPUT_INTERFACE")
    source=source[:source.index(end)]
    scope=dict(__name__="m20_background_spatial",check_omission=omitted)
    saved=sys.argv
    try:
        # The parent expects a destination argument but the write is replaced by in-memory verification.
        sys.argv=[str(root/DRIVER),*[str(root/p) for p in ROOTS],str(root)]
        exec(compile(source,str(root/DRIVER),"exec"),scope)
    finally:
        sys.argv=saved
    need(scope["report"]==previous and set(evidence)=={"Orion","M20","Cygnus"},"ORIGINAL_NULL_COMPLETENESS")
    for field,items in evidence.items():
        expected=sum(
            row["state"]=="MEASURED"
            for levels in previous["fields"][field]["cases"].values()
            for item in levels.values()
            for row in item.get("perNight",[]))
        need(len(items)==expected,"FOLD_ROSTER:"+field)
    return dict(schema="BKL046_ZTF_DIFFUSE_DONOR_MASK_SPATIAL_OMISSION_V1",
                pins=PINS,domain=list(evidence),result=evidence,classification="SPATIAL_SENSITIVITY_NOT_CONFIDENCE_INTERVAL",
                fixedMeasurementSupport=True,heldNightReceivesNoInjection=True,scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=check_fields(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
