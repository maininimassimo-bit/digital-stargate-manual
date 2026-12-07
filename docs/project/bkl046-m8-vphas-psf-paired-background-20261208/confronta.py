"""Challenge the M8 VPHAS+ 4-arcsecond result with paired sky estimators."""
import ast
from collections import Counter
from hashlib import sha256
import json
from math import erf,sqrt
from pathlib import Path
import sys

BASE=Path("O:/BKL046-M8-PSF-Assoluta-4arcsec-20261208")
DRIVER="313c99dab8afa2cb2c2b1d7fd6a450f3b9b1544370cd3b96a84c08b335da6085"
REPORT="0589d4eb72acac5526a0b973f7c1544cceb7a82529766e5959fcd0c21b455457"
MODES=("constant","plane","quadratic")


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(path,digest):
    raw=Path(path).read_bytes()
    need(sha256(raw).hexdigest()==digest,"INPUT_PIN:"+path.name)
    return raw


def local_background(np, stamp, usable, gx, gy, scale, mode):
    x=gx*scale/7.5
    y=gy*scale/7.5
    basis=[np.ones(x.shape),x,y]
    if mode=="quadratic":
        basis.extend((x*x,x*y,y*y))
    full=np.stack(basis,axis=-1)
    design=full[usable]
    data=stamp[usable]
    selected=np.ones(len(data),dtype=bool)
    for _ in range(4):
        coeff,_,rank,_=np.linalg.lstsq(design[selected],data[selected],rcond=None)
        if rank!=len(basis) or selected.sum()<.65*len(data):
            return None
        residual=data-design@coeff
        median=np.median(residual[selected])
        noise=1.4826*np.median(np.abs(residual[selected]-median))
        if noise<=1e-10:
            break
        updated=selected&(np.abs(residual-median)<=3.5*noise)
        if np.array_equal(updated,selected):
            break
        if updated.sum()<.65*len(data):
            return None
        selected=updated
    coeff,_,rank,_=np.linalg.lstsq(design[selected],data[selected],rcond=None)
    if rank!=len(basis):
        return None
    residual=data[selected]-design[selected]@coeff
    noise=1.4826*np.median(np.abs(residual-np.median(residual)))
    return full@coeff,noise


def load_profiles(source, scope):
    original="    background=np.median(stamp[ann&good])\n    noise=1.4826*np.median(np.abs(stamp[ann&good]-background))"
    need(source.count(original)==1,"BACKGROUND_INTERFACE")
    new="""    fit=background(stamp,ann&good,gx,gy,scale)
    if fit is None:
        return None,"BACKGROUND_FIT"
    background,noise=fit"""
    # Avoid a local name shadowing the injected estimator.
    new=new.replace("fit=background(","fit=fit_background(")
    altered=source.replace(original,new)
    node,=[n for n in ast.parse(altered).body if isinstance(n,ast.FunctionDef) and n.name=="profile"]
    code=compile(ast.Module(body=[node],type_ignores=[]),"paired_profile","exec")
    np=scope["np"]
    profiles={"constant":scope["profile"]}
    for mode in MODES[1:]:
        def fitter(stamp,mask,gx,gy,s,mode=mode):
            return local_background(np,stamp,mask,gx,gy,s,mode)
        isolated=dict(scope,fit_background=fitter)
        exec(code,isolated)
        profiles[mode]=isolated["profile"]
    return profiles


def synthetic(np,profiles):
    rows=[]
    scale=.21
    native=.45
    xy=(180.15,180.43)
    p=np.arange(361)
    a=scale/(sqrt(2)*native)

    def g(center):
        return .5*np.array([erf((x-center+.5)*a)-erf((x-center-.5)*a) for x in p])

    x,y=np.meshgrid((p-xy[0])*scale,(p-xy[1])*scale)
    signal=1e6*g(xy[0])[None,:]*g(xy[1])[:,None]
    for surface,floor in (("constant",np.full_like(x,250.)),
                          ("gradient",250+40*x-60*y),
                          ("curvature",250+1.1*x-1.6*y+8*x*x+2*x*y+5*y*y)):
        for mode,measure in profiles.items():
            value,reason=measure(signal+floor,lambda z:np.ones_like(signal[z],dtype=bool),xy,scale,native)
            need(reason is None,f"SYNTHETIC:{surface}/{mode}/{reason}")
            error=float(np.max(np.abs(value[0]-value[1])))
            if mode==surface or (mode=="plane" and surface=="gradient") or (mode=="quadratic" and surface=="curvature"):
                need(error<.007,"SYNTHETIC_CONTROL")
            rows.append(dict(surface=surface,estimator=mode,maxAbsoluteFractionError=error))
    return rows


def main(raw_dir,output):
    prior=json.loads(pinned(BASE/"riscontro.json",REPORT))
    raw=pinned(BASE/"verifica.py",DRIVER)
    source=raw.decode("utf-8-sig")
    env=dict(__name__="m8_paired_psf")
    exec(compile(source,str(BASE/"verifica.py"),"exec"),env)
    np=env["np"]
    profiles=load_profiles(source,env)
    negative_control=synthetic(np,profiles)
    captured=[]

    def summarize(matrix):
        bias=np.median(matrix,axis=0)
        q=np.percentile(np.abs(matrix),90,axis=0)
        return dict(medianBias=bias.tolist(),p90AbsoluteError=q.tolist(),
                    withinTolerance=bool(np.max(np.abs(bias))<=.03 and np.max(q)<=.08))

    def paired(rows,image,valid,wcs,native_sigma):
        coordinates,scale=rows
        all_errors={mode:[] for mode in MODES}
        all_reasons={mode:Counter() for mode in MODES}
        common=[]
        for coordinate in coordinates:
            errors={}
            for mode in MODES:
                result,reason=profiles[mode](image,valid,coordinate,scale,native_sigma)
                if reason is None:
                    errors[mode]=result[0]-result[1]
                    all_errors[mode].append(errors[mode])
                else:
                    all_reasons[mode][reason]+=1
            if len(errors)==len(MODES):
                common.append(errors)
        original=dict(heldCandidates=len(coordinates),acceptedStars=len(all_errors["constant"]),
                      rejections=dict(all_reasons["constant"]),trainingNativeSigmaArcsec=native_sigma)
        if len(all_errors["constant"])<8:
            original.update(status="INSUFFICIENT_HELD_STARS")
        else:
            unpaired=summarize(all_errors["constant"])
            status="WITHIN_TOLERANCE" if unpaired.pop("withinTolerance") else "RESIDUAL_EXCEEDS_TOLERANCE"
            original.update(unpaired,status=status)
        result=dict(heldCandidates=len(coordinates),commonStars=len(common),
                    acceptedByMode={mode:len(v) for mode,v in all_errors.items()},
                    rejectedByMode={mode:dict(v) for mode,v in all_reasons.items()})
        if len(common)>=8:
            result["paired"]={mode:summarize([item[mode] for item in common]) for mode in MODES}
        captured.append((original,result))
        return result

    env["fold"]=paired
    cat="BKL046-M8-ZTF-Gaia-Copertura-20261207/gaia.csv"
    import csv
    from io import StringIO
    gaia={r["source_id"]:r for r in csv.DictReader(StringIO(env["pinned"](cat).decode("ascii")))}
    visual=env["vphas"](raw_dir,gaia)
    old_folds=[detector[label] for band in visual for ccd,detector in prior["visual"][band].items()
               for label in ("trainSouth","trainNorth")]
    need(len(old_folds)==len(captured)==36,"ROSTER")
    for band,ccds in visual.items():
        for key,folds in ccds.items():
            for label,record in folds.items():
                current,= [original for original,r in captured if r is record]
                need(current==prior["visual"][band][key][label],"CONSTANT_BASELINE_REPLAY")
    result=dict(schema="BKL046_M8_VPHAS_PSF_PAIRED_BACKGROUND_V1",
                inputDriverSha256=DRIVER,inputReportSha256=REPORT,annulusArcsec=[5.5,7.5],
                robustClipMad=3.5,minRobustRetainedFraction=.65,
                minPairedHeldStars=8,targetFwhmArcsec=4,constantBaselineReplayed=True,
                referenceVphasZtfPsfQualified=False,scientificClosures=0,nativeExecutions=0,
                syntheticControls=negative_control,visual=visual)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
