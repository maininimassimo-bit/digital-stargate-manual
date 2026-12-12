"""Fit the three diagnostic lines in fixed disjoint patches of an ESO MUSE cube."""
from hashlib import file_digest
import json
from pathlib import Path
import sys

runtime, cube_folder, hst_folder, output = map(Path, sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from scipy.optimize import curve_fit

manifest=json.loads((cube_folder/"ingressi.json").read_bytes())
path=cube_folder/manifest["name"]
assert path.stat().st_size==manifest["bytes"]
with path.open("rb") as stream:
    assert file_digest(stream,"sha256").hexdigest()==manifest["sha256"]
hst=json.loads((hst_folder/"ingressi.json").read_bytes())[0]
assert hst["root"]=="ib6wd2btq"
reference=hst_folder/hst["file"]
with reference.open("rb") as stream:
    assert file_digest(stream,"sha256").hexdigest()==hst["sha256"]
with fits.open(reference,memmap=True) as hdus:
    ext=next(ext for ext in hdus if ext.name=="SCI" and ext.header["CCDCHIP"]==2)
    hst_shape=(ext.header["NAXIS2"],ext.header["NAXIS1"])
    hst_wcs=WCS(ext.header,hdus).celestial

rest_lines={"n6548":6548.05,"ha":6562.80,"n6583":6583.45}
c=299792.458


def fit_line(wave, spectrum, variance, rest):
    initial=rest*(1+270/c)
    choose=(abs(wave-initial)<=7)&np.isfinite(spectrum)&np.isfinite(variance)&(variance>0)
    x=wave[choose]-initial
    z=spectrum[choose]
    s=np.sqrt(variance[choose])
    if len(x)<9:
        return {"status":"NO_VARIANCE_SUPPORT"}
    level=float(np.median(z))
    def profile(x,base,slope,peak,center,sigma):
        return base+slope*x+peak*np.exp(-.5*((x-center)/sigma)**2)
    try:
        fitted,cov=curve_fit(profile,x,z,sigma=s,absolute_sigma=True,
           p0=[level,0,max(1,float(np.max(z)-level)),0,1.3],
           bounds=([-np.inf,-np.inf,0,-3,.5],[np.inf,np.inf,np.inf,3,3.5]),
           maxfev=1500)
    except (ValueError,RuntimeError):
        return {"status":"FIT_FAILED"}
    _,_,peak,shift,sigma=fitted
    if not np.isfinite(cov).all() or abs(shift)>2.98 or sigma<.52 or sigma>3.48:
        return {"status":"FIT_BOUND_OR_INDEFINITE"}
    factor=np.sqrt(2*np.pi)
    jac=np.array([0,0,factor*sigma,0,factor*peak])
    flux=float(factor*peak*sigma)
    uncertainty=float(np.sqrt(max(0,jac@cov@jac)))
    if uncertainty<=0 or flux/uncertainty<5:
        return {"status":"SNR_BELOW_FIVE"}
    return dict(status="MEASURED",integratedFluxInCubeUnits=flux,
                conditionalFluxSigma=uncertainty,
                barycentricVelocityKmS=float((initial+shift-rest)*c/rest),
                conditionalVelocitySigmaKmS=float(np.sqrt(cov[3,3])*c/rest))


with fits.open(path,memmap=True,lazy_load_hdus=False) as hdus:
    primary, data, stat=hdus[0],hdus["DATA"],hdus["STAT"]
    p,h=primary.header,data.header
    assert p["INSTRUME"]=="MUSE" and p["PROG_ID"]=="60.A-9351(A)"
    assert p["SPECSYS"]=="BARYCENT" and h["CTYPE3"]=="AWAV" and h["CUNIT3"]=="Angstrom"
    assert stat.shape==data.shape and len(data.shape)==3
    assert all(stat.header[k]==h[k] for k in ("CTYPE3","CUNIT3","CRVAL3","CRPIX3","CD3_3"))
    cube_wcs=WCS(h).celestial
    n,ny,nx=data.shape
    full=h["CRVAL3"]+(np.arange(n)+1-h["CRPIX3"])*h["CD3_3"]
    band=np.flatnonzero((full>=6540)&(full<=6610))
    assert len(band)>45
    spectral=slice(int(band[0]),int(band[-1])+1)
    wavelength=full[spectral]
    results=[]
    for y in range(32,ny-2,64):
        for x in range(32,nx-2,64):
            sky=cube_wcs.pixel_to_world(x,y)
            hx,hy=hst_wcs.world_to_pixel(sky)
            if not (0<=hx<hst_shape[1] and 0<=hy<hst_shape[0]):
                continue
            patch=(spectral,slice(y-2,y+3),slice(x-2,x+3))
            signal=np.array(data.data[patch],dtype=np.float64)
            noise=np.array(stat.data[patch],dtype=np.float64)
            usable=np.isfinite(signal)&np.isfinite(noise)&(noise>0)
            valid=usable.all(axis=(1,2))
            summed=np.where(valid,signal.sum(axis=(1,2)),np.nan)
            variance=np.where(valid,noise.sum(axis=(1,2)),np.nan)
            fits_per_line={key:fit_line(wavelength,summed,variance,rest) for key,rest in rest_lines.items()}
            row=dict(musePixel=[x,y],ra=float(sky.ra.deg),dec=float(sky.dec.deg),fits=fits_per_line)
            if all(fits_per_line[key]["status"]=="MEASURED" for key in ("ha","n6583")):
                a,b=(fits_per_line[k]["integratedFluxInCubeUnits"] for k in ("ha","n6583"))
                row["lineRatioN6583ToHa"]=b/a
            results.append(row)
    semantics=dict(wavelengthHduType=h["CTYPE3"], wavelengthUnit=h["CUNIT3"],
                   spectralReferenceSystem=p["SPECSYS"], fluxUnit=h["BUNIT"],
                   varianceUnit=stat.header.get("BUNIT"), dimensions=list(data.shape),
                   observed=bool(results))

ratios=[r["lineRatioN6583ToHa"] for r in results if "lineRatioN6583ToHa" in r]
assert ratios
with output.open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(dict(schema="BKL046_30DOR_Eso_MUSE_LINERATIO_DIAGNOSTIC_V1",
         inputSha256=manifest["sha256"],dataset=manifest["archiveId"],headerSemantics=semantics,
         disjointPatches=len(results),measuredNiiAndHa=len(ratios),
         ratioP05MedianP95=[float(v) for v in np.quantile(ratios,[.05,.5,.95])],
         rows=results, noInterPixelCovarianceInUncertainty=True,
         psfOrBandpassTransferQualified=False, nativeExecutions=0, scientificClosures=0),
         stream,indent=2,sort_keys=True,allow_nan=False)
    stream.write("\n")

