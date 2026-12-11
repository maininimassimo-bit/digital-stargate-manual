"""Separate slope flexibility from reference choice in the M51 spatial test."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

base=Path("O:/")
root=Path(__file__).parent
PINS={
    "protocol":"fe3a80ad137c8ff3caa0877ac852c51ef6ed757ce7d2f0fdcf2f71c6053acb01",
    "spatialProgram":"6caf071b9b062c41e310c31a9142931548fd05c2aa8b063cf7210d46e772f892",
    "spatialReport":"2eb16ed4e07ca5bce58eb4013fa06bebfda2e6ce7eb5f48d8ec65b4db72090a7",
    "cameraProgram":"fd5310881095e52ece2b9c055f74d99ff85c3ba1f303c08a9875344f8b288d56",
    "cameraReport":"7afcc6dd7188b29474492163672734af3b08446f0931a7b2a561d45761404ff8",
}


def pinned(path,name):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError(f"{name} pin differs")
    return raw


protocol=json.loads(pinned(root/"protocollo.json","protocol"))
folder=base/"BKL046-M51-Colore-Verifica-Spaziale-20261207"
script=folder/"verifica-spaziale.py"
text=pinned(script,"spatialProgram").decode("utf-8-sig")
prefix,delim,_=text.partition("\nreport={}")
assert delim
env={"__file__":str(script)}
exec(compile(prefix,str(script),"exec"),env)
prior=json.loads(pinned(folder/"riscontro-finale.json","spatialReport"))
np=env["np"]
lab=base/"BKL046-M51-risposta-EOS6D-20261203"
lab_driver=lab/"verifica.py"
pinned(lab_driver,"cameraProgram")
laboratory=runpy.run_path(str(lab_driver))
curve,rounding=laboratory["replay_curve"](np,laboratory["checked"](lab,laboratory["CAMERA_PINS"]))
previous_lab=json.loads(pinned(lab/"riscontro.json","cameraReport"))
assert rounding==previous_lab["replayedPublishedCurveMaximumRoundingError"]


def read_lab_color(low,high,photon):
    wave=env["wave"]
    use=(wave>=low)&(wave<=high)
    grid=wave[use]
    flux=env["raw"][:,use]
    weight=grid if photon else 1.
    bands=[np.trapezoid(flux*weight*np.interp(grid,curve[:,0],curve[:,j]),grid,axis=1) for j in (3,1)]
    assert np.all(np.asarray(bands)>0)
    return -2.5*np.log10(bands[0]/bands[1])


names=("direct","bilinear")


def train_model(ref,fit,test,kind):
    x=ref[fit]
    observed=np.asarray([env["colors"][name] for name in names])
    y=observed[:,0,fit]
    centered=x-x.mean()
    squared=centered@centered
    if squared<=0:
        raise ValueError("Degenerate color calibration")
    branches=(y-y.mean(axis=1,keepdims=True))@centered/squared
    if kind=="sharedLinear":
        slopes=np.repeat(branches.mean(),2)
    elif kind=="separateLinear":
        slopes=branches
    else:
        slopes=np.ones(2)
    adjust=y-slopes[:,None]*x
    intercepts=np.median(adjust,axis=1) if kind=="unitMedian" else adjust.mean(axis=1)
    errors=observed[:,:,test]-intercepts[:,None,None]-slopes[:,None,None]*ref[test]
    return slopes,intercepts,errors


def p90(errors):
    return np.quantile(abs(errors),.9,axis=-1)


references={
    "rectangularNominal":env["read_color"](0),
    "irradiance400to720":read_lab_color(400,720,False),
    "irradiance410to690":read_lab_color(410,690,False),
    "lambdaWeightStress400to720":read_lab_color(400,720,True),
}
for name,ref in references.items():
    hash_fit=env["fitting"]
    for kind in ("unitMedian","separateLinear"):
        old_kind="offset" if kind=="unitMedian" else "linear"
        _,_,errors=train_model(ref,hash_fit,~hash_fit,kind)
        recorded=(env["prior"]["comparisonsByShiftNm"]["0"] if name=="rectangularNominal"
                  else previous_lab["results"][name])[old_kind]["methods"]
        np.testing.assert_allclose(p90(errors),[recorded[route]["heldOutP90Mag"] for route in names],
                                   rtol=0,atol=2e-15)

guard=protocol["spatialGuardArcsec"]
assert guard==90 and env["protocol"]["minimumFit"]==12 and env["protocol"]["minimumHeldout"]==8
result={}
for reference,ref in references.items():
    fits={}
    for kind in protocol["models"]:
        families={}
        for family,regions in env["families"].items():
            folds={}
            reservoir=[]
            for name,test in regions.items():
                fit=~test & (env["distance"][:,test].min(axis=1)>=guard)
                nfit,ntest=int(fit.sum()),int(test.sum())
                if nfit<12 or ntest<8:
                    folds[name]=dict(state="INSUFFICIENT",fit=nfit,tested=ntest)
                    continue
                assert env["distance"][np.ix_(fit,test)].min()>=guard
                slopes,intercepts,errors=train_model(ref,fit,test,kind)
                scores=p90(errors)
                delta=(scores[1]-scores[0]).tolist()
                folds[name]=dict(state="MEASURED",fit=nfit,tested=ntest,deltaMagByFrame=delta,
                                  slopes=slopes.tolist(),interceptsMag=intercepts.tolist())
                if reference=="rectangularNominal" and kind in ("unitMedian","separateLinear"):
                    old_kind="offset" if kind=="unitMedian" else "linear"
                    old_fold=prior["comparisonByShiftNm"]["0"][old_kind][str(guard)][family]["folds"][name]
                    assert old_fold["fit"]==nfit and old_fold["tested"]==ntest
                    np.testing.assert_allclose(delta,old_fold["bilinearMinusDirectP90Mag"],rtol=0,atol=2e-15)
                reservoir.append(errors)
            combined=None
            if len(reservoir)==len(regions):
                assert sum(row["tested"] for row in folds.values())==58
                first,second=p90(np.concatenate(reservoir,axis=2))
                combined=(second-first).tolist()
            families[family]=dict(folds=folds,uniqueStarOutOfRegionDeltaMag=combined)
        fits[kind]=families
    result[reference]=fits
report=dict(schema="BKL046_M51_XP_SPATIAL_SHARED_SLOPE_RESULT_V1",pins=PINS,
    fixedStars=58,firstFrameOnlyFit=True,previousRectangleAndLabHashSplitsReplayed=True,
    previousRectangleSpatialFoldsReplayed=True,laboratoryResponseFromDifferentOpticalTrain=True,
    spectralReferences=list(references),results=result,nativeExecutions=0,scientificClosures=0)
with Path(sys.argv[1]).open("x", encoding="utf-8",newline="\n") as writer:
    json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")
