"""Qualify a nonnegative empirical broadening kernel using held-out SMP31 stars."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import nnls
from scipy.signal import fftconvolve


ROOT = Path(__file__).parent.parent
NATIVE = ROOT / "BKL046-DeMCELS-SMP31-recupero-reale-controllo-590s-20261206"
EMPIRICAL = ROOT / "BKL046-DeMCELS-SMP31-PSF-empirica-20261206"
FINAL = ROOT / "BKL046-DeMCELS-SMP31-PSF-empirica-ricostruzioni-20261206"
PINS = {
    "nativeCode":"619e86929c7d6b487ecbb646e101954207f4de3ed7b55790a677ec71adc3bd9c",
    "empiricalCode":"a779c92753f5c9d5a1e433e5ed18cb8e5024b6ce7a282683566c06447fb986d1",
    "finalReport":"5f4fdc21d104d3fef463d38d0ac99aed1477b8c5ec62ca6f8954fec6ad8ee86d",
}
HALF = 4
RIDGE = 1e-4
FIRST_MOMENT_PENALTY = .3
FRAME_MARKER = '        stamp=mask["load_short"](DETECTORS,rows[name],1,lambda _d,_r:frame)'
CASE_MARKER = '            cases.append({"long":name,"independent30SecondTemplate":short,'


def read(path,key):
    value=path.read_bytes()
    if sha256(value).hexdigest()!=PINS[key]:
        raise ValueError(f"{path.name}: fingerprint differs")
    return value


def scope(path,source):
    frame={"__name__":"pinned_code","__file__":str(path)}
    exec(compile(source,str(path),"exec"),frame)
    return frame


def fit(source,target,step):
    size=2*HALF+1
    bx,by=np.meshgrid(np.arange(-HALF,HALF+1),np.arange(-HALF,HALF+1))
    unit=np.eye(size**2).reshape(-1,size,size)
    columns=np.column_stack([fftconvolve(source,k,mode="same").ravel() for k in unit])
    # Normalize after fitting. A unit-mass equation and small centered
    # first-moment penalties keep a match from absorbing the astrometric fit.
    equations=np.vstack((columns,np.ones((1,size**2)),FIRST_MOMENT_PENALTY*step*bx.ravel(),
                         FIRST_MOMENT_PENALTY*step*by.ravel(),np.sqrt(RIDGE)*np.eye(size**2)))
    values=np.concatenate((target.ravel(),[1,0,0],np.zeros(size**2)))
    fitted,_=nnls(equations,values,maxiter=20*size**2)
    if fitted.sum()<=0:
        raise ValueError("Degenerate nonnegative solution")
    kernel=fitted.reshape(size,size)/fitted.sum()
    return kernel,[float((kernel*axis).sum()*step) for axis in (bx,by)]


def score(a,b,gauss,empiric,scale,broaden,aperture):
    g=broaden(a,gauss)
    e=broaden(a,empiric)
    sel=(aperture&g[1]&e[1]&b[1])
    if sel.sum()<.995*aperture.sum():
        raise ValueError("Insufficient equal support for PSF comparison")
    data=b[0][sel]
    denom=float(data.sum())
    if denom<=0:
        raise ValueError("Nonpositive target flux")
    result={}
    for name,p in (("gaussian",g),("empirical",e)):
        model=p[0][sel]
        flux=float(model.sum())
        if flux<=0:
            raise ValueError("Nonpositive matched-template flux")
        ref=data/denom
        result[name]=dict(
            scaledRms=float(np.linalg.norm(model*scale-data)/np.linalg.norm(data)),
            shapeOnlyRms=float(np.linalg.norm(model/flux-ref)/np.linalg.norm(ref)),
            signedFluxDifference=flux*scale/denom-1,
        )
    return result


def summarize(rows,metric):
    a=np.array([r["gaussian"][metric] for r in rows])
    b=np.array([r["empirical"][metric] for r in rows])
    return dict(count=len(rows),lowerEmpirical=int(np.sum(b<a)),gaussianMedian=float(np.median(a)),
                empiricalMedian=float(np.median(b)),medianPairedChange=float(np.median(b-a)))


def run():
    archive=json.loads(read(FINAL / "riscontro.json","finalReport"))
    assert archive["sourceRestorationPairs"]==17 and archive["empiricalTemplateFillQualified"] is False
    baseline=EMPIRICAL / "verifica.py"
    toolkit=scope(baseline,read(baseline,"empiricalCode"))
    step=toolkit["STEP"]
    native_path=NATIVE / "verifica.py"
    raw=read(native_path,"nativeCode").decode("utf-8")
    assert raw.count(FRAME_MARKER)==raw.count(CASE_MARKER)==1
    hook_train='        stellar_models(name, frame, sel, train, holdout, psf)\n'
    hook_eval='            evaluate(name, short, diff, scale, g["kernel"])\n'
    native=scope(native_path,raw.replace(FRAME_MARKER,hook_train+FRAME_MARKER).replace(CASE_MARKER,hook_eval+CASE_MARKER))
    library,holdouts,coverage,rows={},{},{},[]

    def stellar_models(name,frame,sources,train,held,psf):
        a,dq,wcs,_=frame
        masked=np.where(dq==0,a,np.nan)
        stamps,rejected={},{}
        for sid,p in sorted(sources):
            try:
                model=psf["width"](masked,wcs,p,0)
                c=wcs.pixel_to_world(*model["centroidXY"])
                stamps[sid]=toolkit["sample"](frame,c)
            except ValueError as exc:
                rejected[sid]=str(exc)
        library[name],summary=toolkit["kernels"]([stamps[s] for s in sorted(train&stamps.keys())])
        holdouts[name]={s:stamps[s] for s in sorted(held&stamps.keys())}
        coverage[name]=summary|{"excluded":rejected}

    def evaluate(long,short,diff,scale,gaussian):
        a,b=(library[s]["empirical"] for s in (short,long))
        g=gaussian(diff/step**2)
        e,center=fit(a,b,step)
        errors={
            tag:float(np.linalg.norm(fftconvolve(a,psf,mode="same")-b)/np.linalg.norm(b))
            for tag,psf in (("gaussian",g),("empirical",e))
        }
        stellar,rejected={},{}
        for sid in sorted(holdouts[short].keys() & holdouts[long].keys()):
            try:
                stellar[sid]=score(holdouts[short][sid],holdouts[long][sid],g,e,scale,
                                    toolkit["broaden"],toolkit["R"]<=2.5)
            except ValueError as exc:
                rejected[sid]=str(exc)
        if len(stellar)<2:
            raise ValueError("Fewer than two held-out stars after equal-support filtering")
        rows.append(dict(long=long,short=short,heldStars=stellar,rejected=rejected,
                         normalizedEmpiricalKernel=e.tolist(), empiricalKernelCentroidArcsec=center,
                         trainingKernelRms=errors,stellarScale=scale))

    native.update(stellar_models=stellar_models,evaluate=evaluate)
    actual=native["run"]()
    assert len(rows)==len(actual["cases"])==17 and len({r["long"] for r in rows})==8
    assert {(c["long"],c["short"]) for c in archive["cases"]}=={(r["long"],r["short"]) for r in rows}
    held=[v for r in rows for v in r["heldStars"].values()]
    return dict(schema="BKL046_SMP31_NONNEGATIVE_EMPIRICAL_TEMPLATE_KERNEL_HOLDOUT_V1",
                evidence=PINS,empiricalKernelSide=2*HALF+1,tangentStepArcsec=step,
                operatorIsConvolutionWithoutDeconvolution=True,heldOutStarsUsedForTraining=False,
                sourceLongExposures=8, matchedPairs=17,
                appliedEmpiricalKernelToNebularFilling=False, scientificClosure=False,
                kernelAudit=coverage,byMetric={m:summarize(held,m) for m in ("scaledRms","shapeOnlyRms")},
                byLong={l:{m:summarize([v for r in rows if r["long"]==l for v in r["heldStars"].values()],m)
                            for m in ("scaledRms","shapeOnlyRms")} for l in sorted({r["long"] for r in rows})},
                cases=rows)


if __name__=="__main__":
    result=run()
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")

