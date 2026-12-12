"""Stress-test MUSE narrow-band colours with chromatic PSF fitting."""

import hashlib
import io
import json
from pathlib import Path
import sys
import warnings
import zipfile

BASE_PIN = "5ec101d698e518415f364f05c7cd1d221a16e95b67a6812eb955fefe0ff17ca8"
REPORT_PIN = "ebf96f13ec2cdcd99cff5c8076ae3134526d0ddbf7b9805e6bd5ba45a89112a0"
# Radius in arcsec, Moffat beta, order of the fitted background.
MODELS = ((.8,2.5,1),(1.05,2.5,1),(1.25,2.5,1),(1.05,3.5,1),(1.05,2.5,2))


def load_bytes(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def moffat(x,y,dx,dy,fwhm,beta):
    alpha = fwhm/(2*np.sqrt(2**(1/beta)-1))
    return (beta-1)/(np.pi*alpha**2)*(1+((x-dx)**2+(y-dy)**2)/alpha**2)**(-beta)


def design(x,y,dx,dy,fwhm,beta,order):
    columns = [moffat(x,y,dx,dy,fwhm,beta),np.ones(x.size),x,y]
    if order==2:
        columns.extend((x*x,x*y,y*y))
    return np.column_stack(columns)


def continuum(image, good, air, centre):
    use = abs(air-centre)<30
    stack = np.where(good[use],image[use],np.nan)
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",message="All-NaN slice encountered",category=RuntimeWarning)
        return np.nanmedian(stack,axis=0)


def shape_fit(frame,x,y,beta,order):
    good = np.isfinite(frame)
    x,y,z = x[good],y[good],frame[good]
    norm = float(np.percentile(z,95)-np.percentile(z,15))
    if norm<=0 or len(z)<20:
        raise ValueError("Unusable spatial fit")
    def residual(params):
        basis = design(x,y,*params,beta,order)
        amp = np.linalg.lstsq(basis,z,rcond=None)[0]
        return (basis@amp-z)/norm
    bounds = ([-.25,-.25,.25],[.25,.25,1.15])
    fit = least_squares(residual,(0,0,.65),bounds=bounds,loss="soft_l1",f_scale=.1)
    if not fit.success:
        raise ValueError("PSF optimizer failed")
    dx,dy,fwhm = fit.x
    limited = bool(np.any(fit.active_mask))
    return fit.x,dict(centroidArcsec=[float(dx),float(dy)],fwhmArcsec=float(fwhm),
                      rmsRelativeToContinuum=float(np.sqrt(np.mean(residual(fit.x)**2))),
                      parameterAtBound=limited)


def estimate(image, variance, good, basis, use):
    flux = np.full(len(image),np.nan)
    for k in np.flatnonzero(use):
        ok = good[k]
        if ok.sum() < max(basis.shape[1]+4,.8*len(ok)):
            continue
        w = np.sqrt(1/variance[k,ok])
        a = basis[ok]*w[:,None]
        y = image[k,ok]*w
        coeff,_,rank,_ = np.linalg.lstsq(a,y,rcond=None)
        if rank == basis.shape[1]:
            flux[k] = coeff[0]
    return flux


def extract(base, datafile, sid, centre, passbands):
    with fits.open(io.BytesIO(base["pinned"](datafile,sid)),memmap=False) as hdus:
        image,var = hdus["DATA"].data,hdus["STAT"].data
        h = hdus["DATA"].header
        air = h["CRVAL3"]+(np.arange(image.shape[0])+1-h["CRPIX3"])*h["CD3_3"]
        wcs = WCS(h,naxis=2)
        cx,cy = wcs.all_world2pix([centre],0)[0]
        scale = 3600*np.sqrt(abs(np.linalg.det(wcs.pixel_scale_matrix)))
        y,x = np.mgrid[:image.shape[1],:image.shape[2]]
        x,y = (x-cx)*scale,(y-cy)*scale
        good = np.isfinite(image)&np.isfinite(var)&(var>0)
        wave,_ = base["vacuum"](air)
        trials = {}
        for radius,beta,order in MODELS:
            patch = x*x+y*y <= radius**2
            spectra = {}
            for band,(tw,tr) in passbands.items():
                centroid = np.sum(tw*tr)/np.sum(tr)
                frame = continuum(image[:,patch],good[:,patch],air,centroid)
                shape,params = shape_fit(frame,x[patch],y[patch],beta,order)
                basis = design(x[patch],y[patch],*shape,beta,order)
                flux = estimate(image[:,patch],var[:,patch],good[:,patch],basis,abs(wave-centroid)<160)
                counts,coverage = base["synthetic"](air,flux,tw,tr)
                spectra[band] = dict(counts=counts,responseCoverage=coverage,**params)
            eligible = all(t["responseCoverage"]>=.995 and t["counts"]>0
                           and not t["parameterAtBound"] for t in spectra.values())
            ratios = {b:t["counts"]/spectra["F656N"]["counts"] for b,t in spectra.items() if b!="F656N"} if eligible else None
            trials[f"{radius}/{beta}/{order}"] = dict(eligible=eligible,ratios=ratios,filters=spectra)
        return trials


def main(root):
    parent = root/"BKL046-SPCC-NGC1850-MUSE-rapporti-v684"
    ns = dict(np=np)
    exec(compile(load_bytes(parent/"confronta.py",BASE_PIN),"v684/confronta.py","exec"),ns)
    prior = json.loads(load_bytes(parent/"riscontro.json",REPORT_PIN))
    source_a,source_b = ns["A"],ns["B"]
    registration = root/"BKL046-SPCC-NGC1850-MUSE-registrazione-v683"
    reg = json.loads(ns["pinned"](registration/"riscontro.json","registration"))
    xp = json.loads(ns["pinned"](root/"BKL046-SPCC-NGC1850-XP-v668/riscontro.json","xp"))
    throughput = ns["pinned"](root/"BKL046-SPCC-WFC3-narrowband-v663/UVIS-stsci.zip","throughputs")
    passbands = {}
    with zipfile.ZipFile(io.BytesIO(throughput)) as archive:
        for name in ns["BANDS"]:
            raw = archive.read(f"wfc3_uvis2_{name.lower()}.txt")
            if hashlib.sha256(raw).hexdigest() != xp["filterSha256"][name]:
                raise ValueError("Unexpected throughput")
            passbands[name] = np.loadtxt(io.BytesIO(raw)).T
    stars = {}
    for entry in reg["targetDiagnostic"]:
        sid = entry["sourceId"]
        if sid in (source_a,source_b):
            stars[sid] = extract(ns,registration/f"ricentrato-{sid}.fits",sid,entry["cutoutCenterWorld"],passbands)
    models = [m for m in stars[source_a] if all(data[m]["eligible"] for data in stars.values())]
    contrasts = {}
    for band, ref in prior["comparisons"].items():
        psf = {m:stars[source_b][m]["ratios"][band]/stars[source_a][m]["ratios"][band] for m in models}
        residuals = [h/m-1 for h in ref["hst"].values() for m in psf.values()]
        contrasts[band] = dict(psf=psf, apertureRange=[min(ref["muse"].values()),max(ref["muse"].values())],
                               hstOverPsfMinusOne=[min(residuals),max(residuals)] if residuals else None)
    print(json.dumps(dict(schema="BKL046-MUSE-PSF-v685",eligibleModels=models,stars=stars,
                          comparison=contrasts,scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[2])
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning,WCS
    from scipy.optimize import least_squares
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]))
