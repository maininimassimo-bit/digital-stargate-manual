"""Propagate conditional cross-line covariance through the MUSE bandpass comparison."""
from hashlib import sha256
import json
from pathlib import Path
import sys


REFIT="BKL046-30Dor-MUSE-righe-covarianza-20261203/verifica.py"
BASE="BKL046-30Dor-MUSE-righe-covarianza-20261203/riscontro.json"
DIFF="BKL046-30Dor-MUSE-passabande-incertezza-20261203/riscontro.json"
PINS={
    REFIT:"69468ff61341c13ab519e5a1b73538a183018735ed7ff2df0f18137af813b0e7",
    BASE:"bf79f40827bb2eab9b04dab0c3c0e52b8a37ebf69d945a87dd28fcfc0800c576",
    DIFF:"a92f647dbe61c4187ce9f05ab47ae7e0b992a2c7743d6d63fe5491ae49d5a779",
}
LINES=("n6548","ha","n6583")


def need(condition,message):
    if not condition:
        raise ValueError(message)


def pinned(root,file):
    raw=(root/file).read_bytes()
    need(sha256(raw).hexdigest()==PINS[file],"SOURCE:"+file)
    return raw


def patch(source,old,new):
    need(source.count(old)==1,"REFIT_INTERFACE:"+old)
    return source.replace(old,new)


def main(root,archive):
    source=pinned(root,REFIT).decode("utf-8-sig")
    previous=json.loads(pinned(root,BASE))
    derivatives=json.loads(pinned(root,DIFF))
    need([tuple(row[:2]) for row in derivatives["parameterOrder"]]==
         [(line,name) for line in LINES for name in ("integratedFluxInCubeUnits","barycentricVelocityKmS")],
         "DERIVATIVE_ORDER")
    joints={}

    def influence(np,wave,weighted,covariance,fitted,fitcov,initial,rest,c):
        _,_,peak,center,sigma=fitted
        distance=wave-center
        profile=np.exp(-0.5*(distance/sigma)**2)
        jac=np.column_stack((np.ones_like(wave),wave,profile,
                             peak*profile*distance/sigma**2,peak*profile*distance**2/sigma**3))
        factors=np.linalg.cholesky(covariance)
        design=np.linalg.solve(factors,jac)
        transfer,_,rank,_=np.linalg.lstsq(design,np.linalg.solve(factors,np.eye(len(wave))),rcond=None)
        need(rank==5,"LINE_DESIGN_RANK")
        shape=np.sqrt(2*np.pi)
        transform=np.array([[0,0,shape*sigma,0,shape*peak],[0,0,0,c/rest,0]])
        response=transform@transfer
        approx=response@covariance@response.T
        original=transform@fitcov@transform.T
        relative=float(np.max(abs(np.diag(approx)/np.diag(original)-1)))
        return wave+initial,weighted,response,relative

    def keep_joint(np,x,y,window,step,rho,models,fits):
        if not all(fits[key]["status"]=="MEASURED" for key in LINES):
            return
        need(set(models)==set(LINES),"UNEXPECTED_LINE_FITS")
        covariance=np.zeros((6,6))
        for i,k in enumerate(LINES):
            wa,sa,ra,_=models[k]
            for j,l in enumerate(LINES):
                wb,sb,rb,_=models[l]
                separation=np.abs(wa[:,None]-wb[None,:])/step
                lag=np.rint(separation).astype(int)
                need(np.max(abs(separation-lag))<1e-8,"CROSS_LINE_SPECTRAL_GRID")
                covariance[2*i:2*i+2,2*j:2*j+2]=ra@(sa[:,None]*sb[None,:]*rho**lag)@rb.T
        covariance=(covariance+covariance.T)/2
        sig=np.sqrt(np.diag(covariance))
        reported=np.array([fits[k][name] for k in LINES
                           for name in ("conditionalFluxSigma","conditionalVelocitySigmaKmS")])
        need(np.allclose(sig,reported,rtol=3e-5,atol=0),"LINE_MARGINAL_SCI_PY")
        corr=covariance/(sig[:,None]*sig[None,:])
        need(np.linalg.eigvalsh(corr).min()>=-1e-10,"LINE_COVARIANCE_INDEFINITE")
        key=(int(x),int(y),tuple(window))
        need(key not in joints,"DUPLICATE_JOINT_APERTURE")
        joints[key]=dict(correlation=corr,marginals=sig,
                         marginalVarianceReplayMaxRel=max(models[k][-1] for k in LINES))

    source=patch(source,"        def correlated_fit(model, wave, signal, *, sigma, **options):",
                            "        models={}\n        active={}\n"
                            "        def correlated_fit(model, wave, signal, *, sigma, **options):")
    source=patch(source,"            return original(model, wave, signal, sigma=covariance, **options)",
        "            fitted,fitcov=original(model, wave, signal, sigma=covariance, **options)\n"
        '            line,rest=active["line"],active["rest"]\n'
        '            c=scope["c"]\n'
        "            models[line]=influence(np,wave,weighted,covariance,fitted,fitcov,rest*(1+270/c),rest,c)\n"
        "            return fitted,fitcov")
    source=patch(source,'            fits = {key: fit_line(wavelength, summed, variance, rest)\n                    for key, rest in rest_lines.items()}',
        '            fits={}\n'
        '            for key,rest in rest_lines.items():\n'
        '                active.update(line=key,rest=rest)\n'
        '                fits[key]=fit_line(wavelength,summed,variance,rest)\n'
        '            keep_joint(np,x,y,row["window"],step,rho,models,fits)')
    end='with output.open("x", encoding="utf-8", newline="\\n") as stream:'
    need(source.count(end)==1,"REFIT_OUTPUT_INTERFACE")
    scope=dict(__name__="muse_line_joint",influence=influence,keep_joint=keep_joint)
    saved=sys.argv
    try:
        sys.path.insert(0,str(root/"BKL046-N6-PSF-scipy-1.16.3/site"))
        sys.argv=[str(root/REFIT),str(root/"BKL046-ACS-WFC-runtime-7.2.0"),
                  str(archive/"BKL046-30Dor-MUSE-cubo-ESO-20261203"),
                  str(archive/"BKL046-F656N-30Dor-visite-riservate-v708"),
                  str(root/"BKL046-30Dor-MUSE-rumore-empirico-20261203/riscontro.json"),str(root)]
        exec(compile(source[:source.index(end)],str(root/REFIT),"exec"),scope)
    finally:
        sys.argv=saved
    np=scope["scope"]["np"]
    need(scope["diagnostics"]==previous["rows"] and len(joints)==10,"ORIGINAL_REFIT_REPLAY")
    result=[]
    for (x,y,window),joint in sorted(joints.items()):
        targets=[row for row in derivatives["rows"] if row["pixel"]==[x,y] and tuple(row["noiseWindow"])==window]
        need(len(targets)==4,"PASSBAND_EPOCH_ROSTER")
        j=np.asarray([row["derivativesPerMarginalSigma"] for row in targets])
        cov=j@joint["correlation"]@j.T
        variances=np.diag(cov)
        need((variances>0).all(),"PROPAGATED_VARIANCE")
        sigma=np.sqrt(variances)
        epoch_cov=cov/(sigma[:,None]*sigma[None,:])
        rows=[]
        for row,uncertainty in zip(targets,sigma,strict=True):
            need(uncertainty<=row["arbitraryCorrelationStdUpper"]+1e-15,"MARGINAL_BOUND")
            rows.append(dict(hstId=row["hstId"],nominal=row["nominal"],
                             independentConditionalSigma=row["diagonalStd"],jointConditionalSigma=float(uncertainty),
                             arbitraryCorrelationUpper=row["arbitraryCorrelationStdUpper"]))
        result.append(dict(pixel=[x,y],noiseWindow=window,parametersCorrelation=joint["correlation"].tolist(),
                           marginalVarianceReplayMaxRel=joint["marginalVarianceReplayMaxRel"],
                           epochCorrelation=epoch_cov.tolist(),passband=rows))
    return dict(schema="BKL046_MUSE_LINE_JOINT_CONDITIONAL_PROPAGATION_V1",pins=PINS,
                results=result,apertureScenarios=len(result),epochComparisons=4*len(result),
                conditionedOnSpectralAr1AndLocalGaussianModels=True,spectralCrossLineCovarianceIncluded=True,
                crossApertureSpatialCovarianceIncluded=False,absoluteCalibrationQualified=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
