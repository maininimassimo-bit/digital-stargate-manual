"""Test whether the Gaia XP colour slope from one ZTF field predicts the other."""
from hashlib import sha256
import json
from pathlib import Path
import sys


SOURCE=Path("O:/BKL046-MARS-ZTF-XP-fotometria-v1/riscontro.json")
PIN="2ce76f4b259fb2734706cc7a13f095943e6a391b6a5ba04f4f9976433d92c5ef"
FIELDS={"Orion":255,"M20":311}
MODES=("psf","aperture3","aperture7")


def prepare(rows,count,mode,np):
    if len(rows)!=count or len({row["gaiaSource"] for row in rows})!=count:
        raise ValueError("Frozen population changed")
    x=(np.array([row["effectiveWavelengthNm"] for row in rows])-650)/10
    prediction=np.array([row["syntheticPhotonsM2Sec"] for row in rows])
    observed=np.array([row[mode]["measuredDnSec"] for row in rows])
    sectors=np.asarray([row["sector"] for row in rows])
    if not np.isfinite(x).all() or not np.isfinite(observed).all() or not np.isfinite(prediction).all() \
       or np.any(observed<=0) or np.any(prediction<=0) or not np.isin(sectors,range(4)).all():
        raise ValueError("Invalid photometric sample")
    return x,np.log(observed/prediction),sectors[:,0]//2+2*(sectors[:,1]//2)


def slope(x,y,np):
    centred=x-x.mean()
    variance=centred@centred
    if not variance>0:
        raise ValueError("No wavelength support")
    return float((centred@(y-y.mean()))/variance)


def errors(x,y,train,test,colour,np):
    normal=float(np.mean(y[train]-colour*x[train]))
    return 100*np.expm1(y[test]-normal-colour*x[test])


def metrics(values,np):
    arr=np.asarray(values)
    return dict(n=len(arr), medianPercent=float(np.median(arr)),
                p90AbsPercent=float(np.quantile(np.abs(arr),.9))) if len(arr) else dict(n=0)


def compare(input_,output,np):
    source_x,source_y,_=input_
    x,y,blocks=output
    borrowed=slope(source_x,source_y,np)
    source_domain=(x>=source_x.min())&(x<=source_x.max())
    records=[]
    groups={}
    combined={}
    for quadrant in range(4):
        test=blocks==quadrant
        train=~test
        if min(test.sum(),train.sum())<5:
            raise ValueError("Empty spatial support")
        local=slope(x[train],y[train],np)
        models={"withoutColor":0.0,"localColor":local,"borrowedColor":borrowed}
        groups[str(quadrant)]={}
        for name,coefficient in models.items():
            score=errors(x,y,train,test,coefficient,np)
            combined.setdefault(name,[]).extend(score)
            groups[str(quadrant)][name]=metrics(score[source_domain[test]],np)
            records.extend([dict(model=name,residual=float(item)) for item in score[source_domain[test]]])
        groups[str(quadrant)]["localPercentPer10Nm"]=float(100*np.expm1(local))
    return dict(trainingFieldPercentPer10Nm=float(100*np.expm1(borrowed)),
                testStarsOutsideSourceColorDomain=int((~source_domain).sum()),
                allStars={key:metrics(values,np) for key,values in combined.items()},
                sameColorDomain={key:metrics([row["residual"] for row in records if row["model"]==key],np)
                                 for key in combined}, heldOutQuadrants=groups)


def main():
    report=Path(sys.argv[1])
    sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
    import numpy as np
    raw=SOURCE.read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("Pinned Gaia XP report changed")
    x=np.arange(20,dtype=float)
    y=.2*x+8
    split=x%2==0
    assert abs(slope(x,y,np)-.2)<1e-12
    assert np.max(np.abs(errors(x,y,split,~split,.2,np)))<1e-10
    rows=json.loads(raw)["results"]
    out={}
    for method in MODES:
        orion,m20=(prepare(rows[name]["records"],size,method,np) for name,size in FIELDS.items())
        if {row["gaiaSource"] for row in rows["Orion"]["records"]}&{row["gaiaSource"] for row in rows["M20"]["records"]}:
            raise ValueError("Fields unexpectedly share catalog stars")
        out[method]={"OrionToM20":compare(orion,m20,np),"M20ToOrion":compare(m20,orion,np)}
    data=dict(schema="BKL046_MARS_ZTF_XP_CROSS_FIELD_COLOR_V1",inputSha256=PIN,results=out,
              trainedScaleOnlyOnOtherTargetQuadrants=True,conditionsParameterizedAcrossDates=False,
              nativeTrials=0,scientificClosures=0)
    with report.open("x",encoding="utf-8") as file:
        json.dump(data,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    for mode in MODES:
        for direction,result in out[mode].items():
            print(mode,direction,result["trainingFieldPercentPer10Nm"],result["sameColorDomain"])


if __name__=="__main__":
    main()
