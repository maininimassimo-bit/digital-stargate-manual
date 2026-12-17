"""Measure detector cross-dispersion profiles of the candidate SMP27 H-alpha feature."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from astropy.io import fits
import numpy as np


WINDOWS = [(6556.0,6575.0),(6557.0,6572.0),(6555.0,6577.0)]
FILES = {"o5bm30020_crj.fits": (1,), "o5bm30020_flt.fits": (1,2)}
SOURCE = "05f8dd7790f79df41aaf5c6c0e84ae4a15a27eeec76e8a09a07411d81a033db7"


def image(root, files):
    pinned=[]
    for name in FILES:
        path=root/name
        raw=path.read_bytes()
        record=files[name]
        if len(raw)!=record["bytes"] or sha256(raw).hexdigest()!=record["sha256"]:
            raise ValueError(f"{name}: FITS digest differs")
        with fits.HDUList.fromstring(raw) as hdus:
            primary=hdus[0].header
            if (primary["OPT_ELEM"],primary["APERTURE"],primary["CENWAVE"])!=("G750M","50CCD",6581):
                raise ValueError("Unexpected spectroscopic setup")
            for version in FILES[name]:
                sci=hdus["SCI",version]
                dq=hdus["DQ",version].data
                err=hdus["ERR",version].data
                h=sci.header
                if sci.shape!=(1024,1024) or (h["CTYPE1"],h["CTYPE2"])!=("WAVE","ANGLE"):
                    raise ValueError("Unexpected detector axes")
                wavelength=h["CRVAL1"]+(np.arange(1024)+1-h["CRPIX1"])*h["CD1_1"]
                scale=abs(h["CD2_2"])*3600
                pinned.append((name,version,sci.data.copy(),err.copy(),dq.copy(),wavelength,scale))
    return pinned


def half_width(values, y):
    peak=int(np.argmax(np.where((y>=526)&(y<=541),values,-np.inf)))
    half=values[peak]/2
    if half<=0:
        raise ValueError("No positive half-maximum")
    left=peak
    right=peak
    while left>0 and values[left]>half:
        left-=1
    while right<len(y)-1 and values[right]>half:
        right+=1
    if not (0<left<peak<right<len(y)-1):
        raise ValueError("Half-maximum crossings absent")
    lo=y[left]+(half-values[left])/(values[left+1]-values[left])
    hi=y[right-1]+(half-values[right-1])/(values[right]-values[right-1])
    return float(y[peak]),float(lo),float(hi)


def extract(arr,mask,wave,scale,common):
    rows=np.arange(501,566)
    flank=np.r_[475:500,568:593]
    band0=(wave>=WINDOWS[2][0])&(wave<=WINDOWS[2][1])
    base=np.array([
        np.median(arr[flank,x][mask[flank,x]]) if np.count_nonzero(mask[flank,x])>=20 else np.nan
        for x in np.flatnonzero(band0)
    ])
    if not np.all(np.isfinite(base)):
        raise ValueError("Insufficient DQ-clean flank support")
    band_flux=arr[np.ix_(rows,band0)]-base[None,:]
    supplied=common[np.ix_(rows,band0)]
    result=[]
    for lo,hi in WINDOWS:
        use=(wave[band0]>=lo)&(wave[band0]<=hi)
        n=use.sum()
        current=supplied[:,use]
        counts=current.sum(axis=1)
        if np.any(counts<0.7*n):
            raise ValueError("Insufficient common DQ-zero support")
        observed=np.where(current,band_flux[:,use],0).sum(axis=1)
        corrected=observed*n/counts
        primary=half_width(corrected,rows)
        observed_only=half_width(observed,rows)
        result.append(dict(windowNominalAngstrom=[lo,hi],columns=int(n),minimumValidColumns=int(counts.min()),
                           peakRow=primary[0],crossingsDetectorRows=list(primary[1:]),
                           supportNormalizedFwhmArcsec=(primary[2]-primary[1])*scale,
                           noSupportNormalizationFwhmArcsec=(observed_only[2]-observed_only[1])*scale,
                           detectorRows=rows.tolist(),validColumnsPerRow=counts.tolist(),
                           countsPerDetectorRow=corrected.tolist()))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    root=args.archive/"BKL046-SMP27-HST-STIS-riferimento-Halpha-20261205"
    raw=(root/"riscontro.json").read_bytes()
    if sha256(raw).hexdigest()!=SOURCE:
        raise ValueError("Source inventory differs")
    inputs=image(root,{row["file"]:row for row in json.loads(raw)["files"]})
    masks=[(dq==0)&np.isfinite(arr)&np.isfinite(err)&(err>0) for _,_,arr,err,dq,_,_ in inputs]
    common=np.logical_and.reduce(masks)
    if any(not np.array_equal(inputs[0][-2],item[-2]) for item in inputs):
        raise ValueError("Nominal spectral grids differ")
    profiles=[]
    for item,mask in zip(inputs,masks,strict=True):
        name,v,arr,_,_,wave,scale=item
        profiles.append(dict(file=name,extver=v,crossDispersionArcsecPerPixel=scale,
                             windows=extract(arr,mask,wave,scale,common)))
    report=dict(schema="BKL046_SMP27_STIS_CROSS_DISPERSION_HALPHA_V1",sourceSha256=SOURCE,
                longExposureIndividualIntegrations=2,combinedExposureIsIndependent=False,
                commonDqZeroMask=True,nominalSpectralAxisWavelengthCalibrationOmitted=True,
                shortExposureExcludedFromComparison=True,
                physicalTwoDimensionalProfileVerified=False,scientificClosuresAdded=0,profiles=profiles)
    payload=json.dumps(report,indent=2,allow_nan=False)+"\n"
    with args.output.open("x", encoding="utf-8",newline="\n") as out:
        out.write(payload)


if __name__=="__main__":
    main()
