"""Compare paired Square reductions against the identical projected Gaia reference."""
import csv
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import runpy

ROOT=Path(__file__).parent.parent
FLAT=ROOT/"BKL046-CFA-M42-Square-flat-20261205/verifica.py"
REF=ROOT/"BKL046-M42-GaiaDR4-Canon40D-20261205/verifica.py"
FLAT_PIN="f08782b4e5edd2741036b92d1f3263f451564161a90b9cadf0114fba1563ceb9"
REF_PIN="086a6d856519b11ca6ccd15943bbf53505da812abb8c60f3dd464d4f4cb2ddf7"


def check(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs for {path.name}")
    return raw


def reference(np):
    check(REF,REF_PIN)
    tool=runpy.run_path(str(REF))
    read=tool["pinned"]
    raw=read(REF.parent/"jiang-camspec.txt","jiang")
    lines=raw.decode("utf-8-sig").splitlines()
    green=np.asarray([float(x) for x in lines[lines.index("Canon 40D")+2].split()])
    with np.load(BytesIO(read(ROOT/"BKL046-M42-GaiaDR4-XP-calibrati-20261205/campioni.npz","samples"))) as spectrum:
        ids=[str(i) for i in spectrum["sourceId"]]
        wavelength,flux,error,corr=(spectrum[k] for k in ("wavelengthNm","flux","fluxError","correlation"))
    matches=list(csv.DictReader(StringIO(read(ROOT/"BKL046-M42-GaiaDR4-ponte-fotometria-20261205/dr4-crossmatch.csv","cross").decode())))
    to_dr4={r["dr3_source_id"]:r["source_id"] for r in matches if r["probable_match"]=="true"}
    history=list(csv.DictReader(StringIO(read(ROOT/"BKL046-M42-GaiaXP-verdi-20261205/gaia-xp.csv","history").decode())))
    variables={r["source_id"] for r in history if r["phot_variable_flag"]=="VARIABLE"}
    cohort=json.loads(read(ROOT/"BKL046-CFA-M42-originali-controllo-20261204/dettaglio-fotometria-gaia.json","held"))
    if set(cohort["sourceIds"])!=set(to_dr4) or set(ids)!=set(to_dr4.values()):
        raise ValueError("Reference identity differs")
    positions=np.asarray([ids.index(to_dr4[s]) for s in cohort["sourceIds"]])
    integral,err=tool["project"](np,wavelength,flux,error,corr,green,0)
    return integral[positions],err[positions],np.asarray([s not in variables for s in cohort["sourceIds"]])


def observe(np,cube,aperture,sky,held):
    predicted,model_error,nonvariable=reference(np)
    shared=np.logical_and.reduce([pair[1][:,1]>1e-14 for pair in cube.values()])
    values=np.full((44,len(cube)),np.nan)
    for star in np.flatnonzero(nonvariable):
        crop,bg=shared[star]&aperture,shared[star]&sky
        if crop.sum()<.98*aperture.sum() or bg.sum()<.98*sky.sum():
            continue
        for index,(flux,weight) in enumerate(cube.values()):
            sample=flux[star,1,crop]/weight[star,1,crop]
            background=np.median(flux[star,1,bg]/weight[star,1,bg])
            value=(sample-background).sum()*.25
            if np.isfinite(value) and value>0:
                values[star,index]=value
    eligible=np.isfinite(values).all(axis=1)
    fit,test=eligible&~held,eligible&held
    if fit.sum()<10 or test.sum()<10:
        raise ValueError("Fewer than ten stars in a paired comparison group")
    result={"trainingCommon":int(fit.sum()),"heldCommon":int(test.sum()),
            "heldGaiaRandomErrorP90Mag":float(np.quantile(model_error[test]/predicted[test]*2.5/np.log(10),.9)),
            "variants":{}}
    residuals={}
    for index,key in enumerate(cube):
        frac,flat=key
        logratio=2.5*np.log10(predicted[eligible]/values[eligible,index])
        training=~held[eligible]
        zp=np.median(logratio[training])
        residuals[key]=residual=logratio[~training]-zp
        result["variants"][f"pixfrac_{frac}_flat_{str(flat).lower()}"]={
            "medianAbsoluteMag":float(np.median(np.abs(residual))),
            "p90AbsoluteMag":float(np.quantile(np.abs(residual),.9)),
        }
    for option in (False,True):
        a,b=residuals[.7,option],residuals[1.,option]
        result[f"pixfracDifferenceFlat_{str(option).lower()}"]={
            "maxPairedAbsoluteChangeMag":float(np.max(np.abs(a-b))),
            "heldImprovedAt0p7":int(np.count_nonzero(np.abs(a)<np.abs(b))),
            "deltaP90AbsoluteMag":float(np.quantile(np.abs(a),.9)-np.quantile(np.abs(b),.9)),
        }
    return result


def main():
    raw=check(FLAT,FLAT_PIN).decode("utf-8")
    old='"build_flat":build_flat, "variation":variation}'
    if raw.count(old)!=1:
        raise ValueError("Flat evaluation hook differs")
    raw=raw.replace(old,'"build_flat":build_flat, "variation":observe}')
    raw=raw.replace("BKL046_M42_SQUARE_PROVISIONAL_FLAT_V1","BKL046_M42_SQUARE_GAIA_REFERENCE_V1")
    namespace={"__file__":str(FLAT),"__name__":"pinned_m42_flat","observe":observe}
    exec(compile(raw,str(FLAT),"exec"),namespace)
    namespace["main"]()


if __name__=="__main__":
    main()