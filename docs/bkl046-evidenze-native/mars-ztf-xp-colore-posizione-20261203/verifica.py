from hashlib import sha256
import json
from pathlib import Path
import sys

INPUT="2ce76f4b259fb2734706cc7a13f095943e6a391b6a5ba04f4f9976433d92c5ef"
MODES=("psf","aperture3","aperture7")
MODELS={"flat":(0,), "color":(0,1), "position":(0,2,3), "additive":(0,1,2,3)}


def analyze(rows, expected, np):
    sectors=np.asarray([r["sector"] for r in rows])
    if len(rows)!=expected or len({r["gaiaSource"] for r in rows})!=expected or sectors.shape!=(expected,2):
        raise ValueError("Archived inventory differs")
    if not np.isin(sectors,range(4)).all():
        raise ValueError("Invalid sector coordinates")
    x,y=sectors.T
    wavelength=np.asarray([r["effectiveWavelengthNm"] for r in rows])
    flux=np.asarray([r["syntheticPhotonsM2Sec"] for r in rows])
    if not np.isfinite(wavelength).all() or not np.isfinite(flux).all() or (flux<=0).any():
        raise ValueError("Invalid Gaia XP sample")
    predictors=np.column_stack([np.ones(expected),(wavelength-650)/10,x-1.5,y-1.5])
    result={}
    for mode in MODES:
        observed=np.asarray([r[mode]["measuredDnSec"] for r in rows])
        if not np.isfinite(observed).all() or (observed<=0).any():
            raise ValueError("Invalid source photometry")
        target=np.log(observed/flux)
        scores={}
        for name,groups in (("quadrants",x//2+2*(y//2)),("xStrips",x),("yStrips",y)):
            scores[name]={}
            for model,columns in MODELS.items():
                matrix=predictors[:,columns]
                residual=np.full(expected,np.nan)
                folds=[]
                for group in range(4):
                    test=groups==group
                    train=~test
                    if min(train.sum(),test.sum())<5:
                        raise ValueError("Insufficient spatial block")
                    params,_,rank,_=np.linalg.lstsq(matrix[train],target[train],rcond=None)
                    if rank!=len(columns):
                        raise ValueError("Rank-deficient training fixture")
                    residual[test]=100*np.expm1(target[test]-matrix[test]@params)
                    valid_range=[float(wavelength[train].min()),float(wavelength[train].max())]
                    out_of_range=int(((wavelength[test]<valid_range[0]) |
                                      (wavelength[test]>valid_range[1])).sum())
                    folds.append({"group":group,"scored":int(test.sum()),
                                  "colorOutsideTraining":out_of_range,
                                  "medianResidualPercent":float(np.median(residual[test])),
                                  "colorCoefficientPercentPer10Nm":float(100*np.expm1(params[1]))
                                              if 1 in columns else None})
                if not np.isfinite(residual).all():
                    raise ValueError("Missing out-of-block residual")
                scores[name][model]={"p90AbsPercent":float(np.percentile(abs(residual),90)),
                                     "groups":folds}
        result[mode]=scores
    return result


def main(source, deps, protocol, output):
    sys.path.insert(0,str(deps))
    import numpy as np
    raw=source.read_bytes()
    if sha256(raw).hexdigest()!=INPUT:
        raise ValueError("Archived XP report hash differs")
    rows=json.loads(raw)["results"]
    report={"inputSha256":INPUT,"protocolSha256":sha256(protocol.read_bytes()).hexdigest(),
            "fields":{name:analyze(rows[name]["records"], count, np)
                      for name,count in (("Orion",255),("M20",311))},
            "nativeExecutions":0,"scientificClosures":0}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report,stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
