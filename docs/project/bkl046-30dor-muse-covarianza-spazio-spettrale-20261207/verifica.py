"""Compare spatial-only and separable AR(1) predictions outside their fitted window."""
from hashlib import sha256
import json
from pathlib import Path
import sys


DRIVER="BKL046-30Dor-MUSE-Covarianza-Spaziale-Riservata-20261207/verifica.py"
BASE="BKL046-30Dor-MUSE-Covarianza-Spaziale-Riservata-20261207/riscontro.json"
PINS={
    DRIVER:"72b1877e5f45fcec5defcf57a19a432779e80b2c5e2ff6ae06c6d709a2a65324",
    BASE:"b40763ef2ca7c86a5c46ebb57329a765394f82bab4e34270edaeb3a84b328772",
}


def need(condition,message):
    if not condition:
        raise ValueError(message)


def pinned(root,file):
    raw=(root/file).read_bytes()
    need(sha256(raw).hexdigest()==PINS[file],"SOURCE:"+file)
    return raw


def main(root,archive):
    source=pinned(root,DRIVER).decode("utf-8-sig")
    previous=json.loads(pinned(root,BASE))
    evidence=[]

    def audit(np,pixel,window,training,test,train,indices,label,matrix,observed):
        waves=train["wave"]
        sums=train["variance"][:,indices].sum(axis=1)
        signal=train["signal"][:,indices].sum(axis=1)
        inputs=observed(waves,signal,sums,np.ones(len(waves)-1,dtype=bool))
        rho=inputs["lag1"]
        need(rho is not None and abs(rho)<1,"SPECTRAL_AR1")
        w=test["wave"]
        var=test["variance"][:,indices]
        sums=var.sum(axis=1)
        y=test["signal"][:,indices].sum(axis=1)
        weights=np.sqrt(var/sums[:,None])
        projected=weights@matrix[np.ix_(indices,indices)]@weights.T
        step=float(np.median(np.diff(w)))
        lag=np.rint(np.abs(w[:,None]-w[None,:])/step).astype(int)
        need(np.max(np.abs(np.abs(w[:,None]-w[None,:])/step-lag))<1e-8,"VALID_SPECTRAL_CHANNELS")
        design=np.column_stack((np.ones_like(w),w-w.mean()))/np.sqrt(sums[:,None])
        q,_=np.linalg.qr(design)
        residual=np.eye(len(w))-q@q.T
        measured=observed(w,y,sums,np.ones(len(w)-1,dtype=bool))["rms"]
        measure=np.sqrt(np.sum((residual@(y/np.sqrt(sums)))**2)/(len(w)-2))
        need(abs(measure-measured)<1e-11,"HELD_CONTINUUM_REPLAY")
        scores={}
        for prefix,covariance in (("spatialOnly",np.diag(np.diag(projected))),("separable",projected*rho**lag)):
            model=residual@covariance@residual
            dof=len(w)-2
            mean=float(np.trace(model)/dof)
            spread=float(np.sqrt(2*np.sum(model**2))/dof)
            need(mean>0. and spread>0.,"MOMENT_MODEL_INVALID")
            scores[prefix]=dict(predictedRms=mean**.5,fractionalError=mean**.5/measured-1,
                                conditionalVarianceScaleSpread=spread,
                                conditionalMomentDisplacement=(measured**2-mean)/spread)
        evidence.append(dict(pixel=list(pixel),heldWindow=list(window),trainingWindow=list(training),
                             aperture=label,observedRms=measured,trainingLag1=float(rho),scores=scores))

    hook="            sizes[label]=dict(observedRms=actual,predictions=estimates,"
    need(source.count(hook)==1,"SPATIAL_DRIVER_INTERFACE")
    source=source.replace(hook,"            audit(np,pixel,window,training,test,observations[pixel,training],indices,label,same,observed)\n"+hook)
    scope=dict(__name__="muse_spatio_spectral",audit=audit)
    exec(compile(source,str(root/DRIVER),"exec"),scope)
    actual=scope["main"](root,archive)
    need(actual==previous and len(evidence)==36,"SPATIAL_REPLAY")
    summary={}
    for aperture in ("1x1","3x3","5x5"):
        trials=[row for row in evidence if row["aperture"]==aperture]
        scores={}
        for name in ("spatialOnly","separable"):
            errors=sorted(row["scores"][name]["fractionalError"] for row in trials)
            absolute=sorted(abs(error) for error in errors)
            scores[name]=dict(medianAbsoluteError=(absolute[5]+absolute[6])/2,
                              range=[errors[0],errors[-1]])
        summary[aperture]=scores
    return dict(schema="BKL046_MUSE_SEPARABLE_COVARIANCE_HELD_SPECTRAL_V1",pins=PINS,
                results=evidence,summary=summary,gaussianMomentDiagnosticOnly=True,
                bothCovarianceTermsTrainedOnOtherWindow=True,nativeExecutions=0,scientificClosures=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
