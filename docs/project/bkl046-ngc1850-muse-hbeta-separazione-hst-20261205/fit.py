import hashlib
import io
import itertools
import json
from pathlib import Path
import sys
import warnings

from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np
from scipy.optimize import least_squares


def checked(path,sha):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError(f"{path.name}: inconsistent SHA-256")
    return raw


def psf(x,y,coords,fwhm,beta):
    alpha=fwhm/(2*np.sqrt(2**(1.0/beta)-1))
    delta=(x[:,None]-coords[:,0])**2+(y[:,None]-coords[:,1])**2
    return ((beta-1)/(np.pi*alpha**2))*np.power(1+delta/alpha**2,-beta)


def bg(x,y,degree):
    cols=[np.ones_like(x),x/10,y/10]
    if degree==2:
        cols.extend((x*x/100,x*y/100,y*y/100))
    return np.column_stack(cols)


def solve(design, spectra, error):
    if spectra.ndim==1:
        spectra=spectra[None,:]
        error=error[None,:]
    weighted=design[None,:,:]/error[:,:,None]
    rhs=spectra/error
    result=[]
    for a,b in zip(weighted,rhs,strict=True):
        amp,_,rank,_=np.linalg.lstsq(a,b,rcond=None)
        if rank!=a.shape[1]:
            raise ValueError("Degenerate design matrix")
        result.append(amp)
    return np.array(result)


def model_matrix(x,y,background,delta,offsets,width,beta):
    return np.column_stack((psf(x,y,offsets+delta,width,beta),background))


def continuum_geometry(x,y,background,delta_neighbours,width_bounds,beta,white,noise):
    low,high=width_bounds
    def objective(p):
        matrix=model_matrix(x,y,background,p[:2],delta_neighbours,p[2],beta)
        weights=solve(matrix,white,noise)[0]
        return (matrix@weights-white)/noise
    options=[least_squares(objective,[0,0,initial],bounds=([-1.3,-1.3,low],[1.3,1.3,high]),
                           ftol=1e-10,xtol=1e-10,gtol=1e-10,max_nfev=160)
             for initial in (3.0,4.7)]
    converged=[r for r in options if r.success and np.isfinite(r.cost)]
    if not converged:
        raise ValueError("Continuum geometry fit failed")
    best=min(converged,key=lambda r:r.cost)
    return best.x,float(best.cost)


def extract(wave,band,flux):
    continuum=band["continuumBlue"]|band["continuumRed"]
    widths={}
    fit=np.polynomial.polynomial.polyfit(wave[continuum]-4870,flux[continuum],deg=1)
    baseline=np.polynomial.polynomial.polyval(wave-4870,fit)
    if np.any(baseline<=0):
        return dict(status="NONPOSITIVE_CONTINUUM")
    normalized=flux/baseline
    for name in ("lineCore","lineAndWings"):
        widths[name]=float(np.sum(1-normalized[band[name]])*np.median(np.diff(wave)))
    return dict(status="MEASURED",equivalentWidthsAngstrom=widths,normalizedTargetProfile=normalized.tolist())


def measure(path,role,shape_result,centroid_result,offsets,windows,plan):
    data_bytes=checked(path,shape_result["sha256"])
    with fits.open(io.BytesIO(data_bytes),memmap=False) as ff:
        cube=ff["DATA"].data.astype(float)
        var=ff["STAT"].data.astype(float)
        hdr=ff["DATA"].header
        assert hdr["CTYPE3"]=="AWAV"
        wcs=WCS(hdr,naxis=2)
        scale=float(3600*np.sqrt(abs(np.linalg.det(wcs.pixel_scale_matrix))))
        center=np.array(centroid_result)
        ra,dec=wcs.all_pix2world([center],0)[0]
        positions=np.array([ra,dec])+np.array(offsets)/np.array([3600*np.cos(np.deg2rad(dec)),3600])
        transformed=wcs.all_world2pix(positions,0)-center
        assert np.linalg.norm(transformed[0])<1e-7
        wave=hdr["CRVAL3"]+(np.arange(cube.shape[0])+1-hdr["CRPIX3"])*hdr["CD3_3"]
        band={name:(wave>=lo)&(wave<=hi) for name,(lo,hi) in windows.items()}
        continuum=band["continuumBlue"]|band["continuumRed"]
        use=continuum|band["lineAndWings"]
        wave=wave[use]
        band={name:valid[use] for name,valid in band.items()}
        continuum=continuum[use]
        cx,cy=map(round,center)
        x_grid,y_grid=np.meshgrid(np.arange(cx-12,cx+13),np.arange(cy-12,cy+13))
        values=cube[use,cy-12:cy+13,cx-12:cx+13]
        errors=np.sqrt(var[use,cy-12:cy+13,cx-12:cx+13])
        if values.shape[1:]!=(25,25):
            raise ValueError("Stamp outside original cube")
        rows=[]
        for radius,beta,degree in itertools.product(plan["fitRadiusArcsec"],plan["psfBeta"],plan["backgroundDegree"]):
            mask=(np.hypot(x_grid-center[0],y_grid-center[1])*scale<=radius)&(
                np.isfinite(values)&np.isfinite(errors)&(errors>0)).all(axis=0)
            x,y=x_grid[mask]-center[0],y_grid[mask]-center[1]
            raw,err=values[:,mask],errors[:,mask]
            background=bg(x,y,degree)
            white=raw[continuum].mean(axis=0)
            white_error=np.linalg.norm(err[continuum],axis=0)/np.count_nonzero(continuum)
            p,cost=continuum_geometry(x,y,background,transformed,(.39/scale,1.45/scale),beta,white,white_error)
            assert np.isfinite(p).all()
            base=dict(fitRadiusArcsec=radius,beta=beta,backgroundDegree=degree,validSpatialPixels=int(mask.sum()),
                      fwhmArcsec=float(p[2]*scale),centroidShiftPixel=p[:2].tolist(),continuumCost=cost)
            for name in plan["models"]:
                variants=plan["nearestRadialOffsetSensitivityArcsec"] if name=="target_plus_three_HST_neighbours" else [0]
                for radial_delta in variants:
                    offs=transformed.copy() if name=="target_plus_three_HST_neighbours" else transformed[:1]
                    if radial_delta:
                        nearest=int(np.argmin(np.linalg.norm(offs[1:],axis=1))+1)
                        offs[nearest]+=(radial_delta/scale)*offs[nearest]/np.linalg.norm(offs[nearest])
                    matrix=model_matrix(x,y,background,p[:2],offs,p[2],beta)
                    coeff=solve(matrix,raw,err)
                    cond=np.linalg.cond(matrix/np.linalg.norm(matrix,axis=0))
                    row=extract(wave,band,coeff[:,0])
                    rows.append(base|dict(model=name,nearestRadialDeltaArcsec=radial_delta,
                                          columnNormalizedCondition=float(cond))|row)
        return dict(role=role,inputSha256=shape_result["sha256"],wavelengthAirAngstrom=wave.tolist(),cases=rows)


def main():
    directory, acquisition, profiles, crowding, output=map(Path,sys.argv[1:])
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    prior=json.loads(checked(profiles,"d43b829331a2895fd759bcf5a00a3b919d785049a4c7b16a4ffc426edcf39f11"))
    crowd=json.loads(checked(crowding,"eeeff60ce2fe7b378a297e8b7fd3539d4f56ba5df248c9c5f4a26152c92df019"))
    provenance=json.loads(checked(acquisition/"intervalli.json","26c38f420c9fe4d28c2fd071adc38bb774a598880802a61cddad5e8396b1d72e"))
    original=json.loads(checked(acquisition/"piano.json","aa81e64bce20aaecb77147bdcf5fbc658e53b5c49d332008893932e80af63ce7"))
    plan_raw=(directory/"piano.json").read_bytes()
    plan=json.loads(plan_raw)
    offsets=[[0,0]]+[n["source"]["eastNorthArcsec"] for n in crowd["frames"][0]["knownHstNeighbours"]]
    result=[]
    for role in prior["results"]:
        name=role["role"]
        assert role["registration"]["accepted"]
        item=provenance[name]
        point=role["targets"][plan["sourceId"]]["predictedXY"]
        result.append(measure(acquisition/item["name"],name,item,point,offsets,original["spectralWindowsAirAngstrom"],plan))
    data=dict(schema="BKL046_MUSE_HBETA_HST_NEIGHBOURS_V1",planSha256=hashlib.sha256(plan_raw).hexdigest(),
              neighbourOffsetsArcsec=offsets[1:],observations=result,unresolvedContaminationExcluded=False,
              intrinsicLineSeparated=False,independentSpectrumQualified=False)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
