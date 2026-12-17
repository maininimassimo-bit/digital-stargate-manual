"""Compare blank-aperture spectral residuals against diagonal FITS STAT."""
import hashlib
import io
import itertools
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.io import fits
import numpy as np


INJECTION_SHA = "dd8d204cbd060a823ae9f39bfae24a6ddf10368a331950c5aee9815fb1d39d45"
REFERENCE_ANGSTROM = 4865.3359
PSF_FWHM_ANGSTROM = 3.2


def mad_scale(values):
    return float(1.4826 * np.median(np.abs(values-np.median(values))))


def stencil(wave, variance, center):
    profile = np.exp(-4*np.log(2)*((wave-center)/PSF_FWHM_ANGSTROM)**2)
    profile /= profile.sum()*np.median(np.diff(wave))
    design = np.column_stack((profile,np.ones(len(wave)),wave-center))
    return np.linalg.pinv(design/np.sqrt(variance[:,None]))[0]/np.sqrt(variance)


def compare(cube, stat, wave, target, peak_list, windows, step, radius):
    stamp = []
    for dx,dy in itertools.product(range(-42,43,step),repeat=2):
        if not 10 <= np.hypot(dx,dy) <= 48:
            continue
        x,y=np.rint(target+[dx,dy]).astype(int)
        if x-radius<0 or y-radius<0 or x+radius>=cube.shape[2] or y+radius>=cube.shape[1]:
            continue
        if np.min(np.hypot(peak_list[:,0]-x,peak_list[:,1]-y)) <= radius+2:
            continue
        j,i=np.mgrid[y-radius:y+radius+1,x-radius:x+radius+1]
        core=np.hypot(i-x,j-y)<=radius
        values=cube[:,j[core],i[core]]
        errors=stat[:,j[core],i[core]]
        if not (np.isfinite(values).all() and np.isfinite(errors).all() and (errors>0).all()):
            continue
        stamp.append((x,y,values.sum(axis=1),errors.sum(axis=1)))
    if len(stamp)<12:
        raise ValueError(f"{len(stamp)} blank apertures survived masking")
    outputs=[]
    for band_name in ("continuumBlue","continuumRed"):
        lo,hi=windows[band_name]
        choose=(wave>=lo)&(wave<=hi)
        centers=[float(c) for c in wave[choose] if lo+3.1 < c < hi-3.1]
        for center in centers:
            spectra,formal,counts=[],[],[]
            for x,y,observed,variance in stamp:
                weight=stencil(wave[choose],variance[choose],center)
                signal=float(weight@observed[choose])
                sigma=float(np.sqrt((weight**2)@variance[choose]))
                spectra.append(signal/sigma)
                formal.append(sigma)
                counts.append(signal)
            outputs.append(dict(side=band_name, pseudoLineCenterAirAngstrom=center, independentSpatialApertures=len(stamp),
                medianIntegratedNativeUnits=float(np.median(counts)), robustIntegratedNativeUnits=mad_scale(counts),
                medianFormalIntegratedNativeUnits=float(np.median(formal)),
                ratioRobustToFormal=mad_scale(spectra), sampleMedianNormalized=float(np.median(spectra))))
    core=np.arange(np.argmin(abs(wave-REFERENCE_ANGSTROM))-3,np.argmin(abs(wave-REFERENCE_ANGSTROM))+4)
    line=[]
    for x,y,observed,variance in stamp:
        weight=stencil(wave[core],variance[core],REFERENCE_ANGSTROM)
        line.append(float(weight@observed[core]))
    return dict(radiusPixel=radius, gridSeparationPixel=step,
        positionsXY=[[int(x),int(y)] for x,y,*_ in stamp], pseudoLines=outputs,
        actualHbetaBlankApertureRange=list(map(float,np.percentile(line,[10,50,90]))),
        actualHbetaBlankApertureRobustDispersion=mad_scale(line))


def main(root, output):
    injection=root/"BKL046-NGC1850-MUSE-Hbeta-iniezione-cubi-617-20261205"/"inietta-cubi.py"
    assert hashlib.sha256(injection.read_bytes()).hexdigest()==INJECTION_SHA
    code=runpy.run_path(str(injection))
    acq,metadata,_,narrow,peaks=code["inputs"](root)
    target=metadata["piano.json"]["sourceId"]
    by_role,_,_=narrow["select_profiles"](metadata["profili"],target)
    windows=metadata["finestra"]["spectralWindowsAirAngstrom"]
    rows=[]
    for role in ("earlier","later"):
        row=metadata["intervalli.json"][role]
        raw=code["pinned"](acq/row["name"],row["sha256"])
        with fits.open(io.BytesIO(raw)) as ff:
            data=ff["DATA"].data.astype(float)
            stat=ff["STAT"].data.astype(float)
            wave=np.array(by_role[role]["wavelengthAirAngstrom"])
            blue,red=(windows[k] for k in ("continuumBlue","continuumRed"))
            side=((wave>=blue[0])&(wave<=blue[1]))|((wave>=red[0])&(wave<=red[1]))
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore",message="All-NaN slice encountered",category=RuntimeWarning)
                observed=peaks(np.nanmedian(data[side],axis=0))[:350,1:]
            center=np.array(by_role[role]["targets"][target]["predictedXY"])
            configurations=[compare(data,stat,wave,center,observed,windows,step,radius)
                            for radius,step in ((2,7),(3,9))]
            reports=[v for c in configurations for v in c["pseudoLines"]]
            assert len(reports)>=8
            rows.append(dict(role=role,inputSha256=row["sha256"],configurations=configurations))
    out=dict(schema="BKL046_MUSE_HBETA_LOCAL_NOISE_617_V1",injectionSourceSha256=INJECTION_SHA,
             neighbouringAperturesAreSeparatedWithinEachGrid=True, differentGridsMayOverlap=True,
             residualFaintSourcesExcluded=False, nebularSignalExcluded=False,
             fullSpatialSpectralCovarianceMeasured=False, lineFluxLimitQualified=False, rows=rows)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(out,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
