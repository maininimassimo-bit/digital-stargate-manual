from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys


def pinned(path, expected):
    value=path.read_bytes()
    if sha256(value).hexdigest()!=expected:
        raise ValueError(f"Different source {path.name}")
    return value


def main():
    directory,runtime,support,archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    sys.path.append(str(support))
    import numpy as np
    from astropy.io import fits
    from scipy.optimize import curve_fit, minimize

    source=archive/"BKL046-30Dor-MUSE-cubo-ESO-20261203"
    manifest=json.loads(pinned(source/"ingressi.json","f5ae987a32d14a50a97465830be18be4b1fd1097edb6bbba9f3200a02916cc3e"))
    raw=pinned(source/"verifica.py","47441fb20540bba1392d6869c242065b53250f6d4c1f4a8d40f60f5019fe8b0b").decode()
    _,mark,part=raw.partition("\nrest_lines=")
    fit_source,mark2,_=part.partition("\nwith fits.open(path,memmap=True,lazy_load_hdus=False)")
    if not mark or not mark2:
        raise ValueError("Pinned line model not found")
    error_log=[]
    def traced(*args,**kwargs):
        try:
            return curve_fit(*args,**kwargs)
        except (RuntimeError, ValueError) as error:
            error_log.append(str(error))
            raise
    ns={"np":np,"curve_fit":traced}
    exec(compile("rest_lines="+fit_source,str(source/"verifica.py"),"exec"),ns)
    prior=json.loads(pinned(source/"riscontro.json","a7e6a4e3f35bfe8caf20e24a3b512e8798484a202551790875e00f65a7bf543d"))
    path=source/manifest["name"]
    with path.open("rb") as stream:
        if path.stat().st_size != manifest["bytes"] or file_digest(stream,"sha256").hexdigest()!=manifest["sha256"]:
            raise ValueError("Different MUSE cube")
    rest=ns["rest_lines"]["ha"]
    c=ns["c"]
    initial=rest*(1+270/c)

    def alternative(wave,data,variance,window):
        keep=(np.abs(wave-initial)<=window)&np.isfinite(data)&np.isfinite(variance)&(variance>0)
        x=wave[keep]-initial
        z=data[keep]
        noise=np.sqrt(variance[keep])
        if len(x)<9:
            return dict(windowAngstrom=window,points=len(x),status="NO_VARIANCE_SUPPORT")
        def profile(params):
            center,width=params
            q=np.exp(-.5*((x-center)/width)**2)
            X=np.column_stack((np.ones(len(x)),x,q))
            coef=np.linalg.lstsq(X/noise[:,None],z/noise,rcond=None)[0]
            if coef[2]<0:
                coef[:2]=np.linalg.lstsq(X[:,:2]/noise[:,None],z/noise,rcond=None)[0]
                coef[2]=0
            return float(np.sum(((X@coef-z)/noise)**2)),coef
        grid=[(dx,width) for dx in np.linspace(-3,3,25) for width in np.linspace(.5,3.5,25)]
        best=min(grid,key=lambda params:profile(params)[0])
        scale=max(1.,profile(best)[0])
        solved=minimize(lambda params:profile(params)[0]/scale,best,
                        bounds=[(-3,3),(.5,3.5)],method="L-BFGS-B")
        if not solved.success or profile(solved.x)[0]>profile(best)[0]+1e-8:
            raise ValueError("Profile optimizer failed: "+str(solved.message))
        shift,width=solved.x
        chisq,coeff=profile(solved.x)
        return dict(windowAngstrom=window,points=len(x),status="FIT_DIAGNOSTIC",flux=float(np.sqrt(2*np.pi)*coeff[2]*width),
                    barycentricVelocityKmS=float((initial+shift-rest)*c/rest),
                    sigmaAngstrom=float(width),nearBound=bool(abs(shift)>2.98 or width<.52 or width>3.48),
                    reducedChiSquare=float(chisq/(len(x)-5)))

    reports=[]
    with fits.open(path,memmap=True,lazy_load_hdus=False) as hdus:
        data,stat=hdus["DATA"],hdus["STAT"]
        h=data.header
        if hdus[0].header["SPECSYS"]!="BARYCENT" or h["CTYPE3"]!="AWAV" or stat.shape!=data.shape:
            raise ValueError("Different spectral coordinate")
        full=h["CRVAL3"]+(np.arange(data.shape[0])+1-h["CRPIX3"])*h["CD3_3"]
        band=np.flatnonzero((full>=6540)&(full<=6610))
        sl=slice(int(band[0]),int(band[-1])+1)
        for row in prior["rows"]:
            x,y=row["musePixel"]
            patch=(sl,slice(y-2,y+3),slice(x-2,x+3))
            signal=np.array(data.data[patch],dtype=np.float64)
            noise=np.array(stat.data[patch],dtype=np.float64)
            valid=(np.isfinite(signal)&np.isfinite(noise)&(noise>0)).all(axis=(1,2))
            summed=np.where(valid,signal.sum(axis=(1,2)),np.nan)
            variance=np.where(valid,noise.sum(axis=(1,2)),np.nan)
            error_log.clear()
            original=ns["fit_line"](full[sl],summed,variance,rest)
            historical=row["fits"]["ha"]
            if original["status"] != historical["status"] or (
                    original["status"]=="MEASURED" and not all(
                        np.isclose(original[k],v,rtol=1e-4,atol=1e-5)
                        for k,v in historical.items() if k!="status")):
                raise ValueError(f"Previous H-alpha result mismatch {(x,y)}: {original} vs {historical}")
            fits_=[alternative(full[sl],summed,variance,w) for w in (6,7,8)]
            reports.append(dict(pixel=[x,y],previous=original,previousErrors=list(error_log),profileFits=fits_))
            print([x,y],original["status"],error_log,[(round(f["flux"]),round(f["reducedChiSquare"],1),f["nearBound"]) if "flux" in f else f for f in fits_])
    result=dict(schema="BKL046_30DOR_MUSE_HALPHA_PROFILE_REPLAY_V1",cubeSha256=manifest["sha256"],
                priorStatusesReproduced=True, priorMeasuredValuesRelativeTolerance=1e-4,profileSolutions=reports,qualifiedScientificFlux=False,
                covarianceInterPixelModeled=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
