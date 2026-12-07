"""Estimate spatial covariance from one line-free MUSE window and test the other."""
from hashlib import sha256
import json
from pathlib import Path
import sys


SOURCE="BKL046-30Dor-MUSE-rumore-empirico-20261203"
DRIVER=SOURCE+"/verifica.py"
PROTOCOL=SOURCE+"/protocollo.json"
BASE=SOURCE+"/riscontro.json"
PINS={
    DRIVER:"09a0dc0f68557cca569b19464f1b9e18f3c98e3e49f0869b4c209caf0abf569f",
    PROTOCOL:"818a459bc5b93039b36d52309ce548ce3e19d9249a72449eef22e53524417857",
    BASE:"8d2c8e1d4778cb08957f9929feac6c133002141f76b7c12e6d819a414da4425e",
}


def need(condition,message):
    if not condition:
        raise ValueError(message)


def pinned(root,file):
    raw=(root/file).read_bytes()
    need(sha256(raw).hexdigest()==PINS[file],"SOURCE:"+file)
    return raw


def capture(np,wave,signal,variance):
    x=wave-wave.mean()
    design=np.column_stack((np.ones_like(x),x))
    sigma=np.sqrt(variance)
    residual=np.empty_like(signal)
    for k in range(signal.shape[1]):
        matrix=design/sigma[:,k,None]
        rhs=signal[:,k]/sigma[:,k]
        coef,_,rank,_=np.linalg.lstsq(matrix,rhs,rcond=None)
        need(rank==2,"SPAXEL_CONTINUUM_RANK")
        residual[:,k]=rhs-matrix@coef
    covariance=residual.T@residual/(len(x)-2)
    need(np.linalg.eigvalsh(covariance).min()>-1e-10,"SPATIAL_MATRIX")
    return covariance


def main(root,archive):
    source=pinned(root,DRIVER).decode("utf-8-sig")
    previous=json.loads(pinned(root,BASE))
    pinned(root,PROTOCOL)
    observations={}

    def collect(np,row,w,s,v):
        key=tuple(row["pixel"]),tuple(row["window"])
        need(key not in observations and s.shape==v.shape==(36,25),"WINDOW_ROSTER")
        observations[key]=dict(wave=w,signal=s,variance=v,matrix=capture(np,w,s,v))

    hook='            row.update(state="EVALUATED", sum=summed, spaxels=singles,'
    need(source.count(hook)==1,"SPECTRAL_DRIVER_INTERFACE")
    source=source.replace(hook,"            collect(np,row,w,s,v)\n"+hook)
    end='with output.open("x", encoding="utf-8", newline="\\n") as stream:'
    need(source.count(end)==1,"SPECTRAL_OUTPUT_INTERFACE")
    scope=dict(__name__="muse_spatial_held",collect=collect)
    saved=sys.argv
    try:
        sys.argv=[str(root/DRIVER),str(root/"BKL046-ACS-WFC-runtime-7.2.0"),
                  str(archive/"BKL046-30Dor-MUSE-cubo-ESO-20261203"),
                  str(root/PROTOCOL),str(root)]
        exec(compile(source[:source.index(end)],str(root/DRIVER),"exec"),scope)
    finally:
        sys.argv=saved
    np=scope["np"]
    observed=scope["measure"]
    need(scope["rows"]==previous["rows"] and len(observations)==12,"ORIGINAL_NOISE_REPLAY")
    windows=sorted({window for _,window in observations})
    xy=np.column_stack(np.unravel_index(np.arange(25),(5,5)))
    distance=np.sum(abs(xy[:,None,:]-xy[None,:,:]),axis=2)
    center=range(6,19)
    keeps={"1x1":np.array([12]),"3x3":np.array([k for k in center if k%5 in (1,2,3)]),
           "5x5":np.arange(25)}
    result=[]
    for (pixel,window),test in observations.items():
        training=next(option for option in windows if option!=window)
        same=observations[pixel,training]["matrix"]
        other=np.mean([row["matrix"] for (point,band),row in observations.items()
                       if band==training and point!=pixel],axis=0)
        held=test["matrix"]
        diag=np.sqrt(np.diag(held))
        corr=held/(diag[:,None]*diag[None,:])
        models={"stat":np.eye(25),"heldApertureDiagonal":np.diag(np.diag(same)),
                "heldWindowSpatial":same,"heldWindowAndApertureSpatial":other}
        sizes={}
        for label,indices in keeps.items():
            w=test["wave"]
            v=test["variance"][:,indices]
            signal=test["signal"][:,indices]
            summed=v.sum(axis=1)
            sigma=np.sqrt(v)
            basis=np.column_stack((np.ones_like(w),w-w.mean()))/np.sqrt(summed[:,None])
            q,_=np.linalg.qr(basis)
            leverage=np.sum(q*q,axis=1)
            actual=observed(w,signal.sum(axis=1),summed,np.ones(len(w)-1,dtype=bool))["rms"]
            estimates={}
            for name,matrix in models.items():
                projected=np.einsum("ni,ij,nj->n",sigma,matrix[np.ix_(indices,indices)],sigma)/summed
                predicted=float(np.sqrt((projected*(1-leverage)).sum()/(len(w)-2)))
                estimates[name]=dict(rms=predicted,fractionalError=predicted/actual-1)
            target_matrix=held[np.ix_(indices,indices)]
            parts=np.einsum("ni,ij,nj->n",sigma,target_matrix,sigma)
            diagonals=(v*np.diag(target_matrix)).sum(axis=1)
            sizes[label]=dict(observedRms=actual,predictions=estimates,
                heldWindowDescriptiveOffDiagonalFraction=float(np.mean((parts-diagonals)/parts)))
        result.append(dict(pixel=list(pixel),heldWindow=list(window),trainingWindow=list(training),
            sizes=sizes,medianNeighborCorr=float(np.median(corr[distance==1])),
            medianDistantCorr=float(np.median(corr[distance>=4])),
            heldWindowNormalizedSpatialCovariance=held.tolist()))
    summary={}
    for label in keeps:
        summary[label]={}
        for name in models:
            errors=np.array([row["sizes"][label]["predictions"][name]["fractionalError"] for row in result])
            summary[label][name]=dict(medianAbsoluteFractionalError=float(np.median(abs(errors))),
                                      rangeSigned=[float(errors.min()),float(errors.max())])
    return dict(schema="BKL046_MUSE_SPATIAL_COVARIANCE_HELD_SPECTRAL_WINDOWS_V1",pins=PINS,
                results=result,summary=summary,spatialCovarianceMeasuredOnContinuumResiduals=True,
                crossSpectralCovarianceOfPredictionsIncluded=False,
                separateFromEmpiricalApertureRmsUsedInLineFits=True,absoluteNoiseModelQualified=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
