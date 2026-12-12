"""Measure STIS cross-dispersion profiles from paired public G750M data."""
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import warnings

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np


INVENTORY = "929ab818dd6fa0eeab43831cc5c7dcdcf3327250f9412d02ea156547da9efe45"
WINDOWS = ((6556,6575),(6557,6572),(6555,6577))
POSITION_SEARCH_ROWS = 12


def read(path, digest, size=None):
    raw=path.read_bytes()
    assert (size is None or size==len(raw)) and sha256(raw).hexdigest()==digest, path
    return raw


def widths(y, values, nominal):
    peak=int(np.argmax(np.where(abs(y-nominal)<=POSITION_SEARCH_ROWS,values,-np.inf)))
    half=values[peak]/2
    assert half>0
    above=values>=half
    xlo=peak
    while xlo>0 and above[xlo]:
        xlo-=1
    xhi=peak
    while xhi<len(values)-1 and above[xhi]:
        xhi+=1
    assert 0<xlo<peak<xhi<len(values)-1
    lo=float(y[xlo]+(half-values[xlo])/(values[xlo+1]-values[xlo]))
    hi=float(y[xhi-1]+(half-values[xhi-1])/(values[xhi]-values[xhi-1]))
    return dict(peakRow=int(y[peak]),crossingsDetectorRows=[lo,hi],
                detachedRowsAboveHalfMaximum=int(np.count_nonzero(above[:xlo])+np.count_nonzero(above[xhi+1:])))


def spectrogram(path,row):
    with fits.open(io.BytesIO(read(path,row["sha256"],row["bytes"]))) as ff:
        primary=ff[0].header
        assert (primary["OPT_ELEM"],primary["APERTURE"],primary["CENWAVE"])==("G750M","50CCD",6581)
        sci=ff["SCI",1]
        h=sci.header
        assert sci.shape==(1024,1024) and (h["CTYPE1"],h["CTYPE2"],h["DISPAXIS"])==("WAVE","ANGLE",1)
        wave=h["CRVAL1"]+(np.arange(sci.shape[1])+1-h["CRPIX1"])*h["CD1_1"]
        return dict(file=row["file"],rate=sci.data.astype(float)/h["EXPTIME"],
                    err=ff["ERR",1].data.copy(),dq=ff["DQ",1].data.copy(),wave=wave,
                    arcsecPerRow=abs(h["CD2_2"])*3600,angle=h["ORIENTAT"]%360,
                    apertureAngle=h["PA_APER"]%360,exposure=h["EXPTIME"],
                    wavelengthCalStatus={k:primary.get(k) for k in ("WAVECORR","X2DCORR","DISPCORR")})


def analyze(root,obj):
    root=root/"fits"/obj["target"]
    ref, =[r for r in obj["hst"] if r["opticalElement"]=="MIRVIS"]
    target=SkyCoord(*obj["hstTargetJ2000"],unit=("hourangle","deg"))
    with fits.open(io.BytesIO(read(root/ref["file"],ref["sha256"],ref["bytes"]))) as ff:
        wcs=WCS(ff["SCI",1].header).celestial
        x,y=map(float,wcs.world_to_pixel(target))
        direct_angle=wcs.pixel_to_world(x,y).position_angle(wcs.pixel_to_world(x,y+1)).deg
    nominal=round(y)
    items=[spectrogram(root/r["file"],r) for r in obj["hst"] if r["opticalElement"]=="G750M"]
    first,second=items
    assert np.array_equal(first["wave"],second["wave"])
    assert first["arcsecPerRow"]==second["arcsecPerRow"]
    assert abs((first["angle"]-second["angle"]+180)%360-180)<.15
    assert max(abs((item[key]-direct_angle+180)%360-180) for item in items
               for key in ("angle","apertureAngle"))<.15
    wave=first["wave"]
    yrows=nominal+np.arange(-32,33)
    outer=nominal+np.r_[-66:-41,42:67]
    assert outer.min()>=0 and outer.max()<first["rate"].shape[0]
    masks=[(item["dq"]==0)&np.isfinite(item["rate"])&np.isfinite(item["err"])&(item["err"]>0) for item in items]
    common=np.logical_and.reduce(masks)
    results=[]
    for item, mask in zip(items,masks,strict=True):
        windows=[]
        for lo,hi in WINDOWS:
            indices=np.flatnonzero((wave>=lo)&(wave<=hi))
            base=[]
            for column in indices:
                field=item["rate"][outer,column][mask[outer,column]]
                assert len(field)>=20
                base.append(np.median(field))
            clean=common[np.ix_(yrows,indices)]
            n=clean.sum(axis=1)
            assert np.min(n)>=.7*len(indices),obj["target"]
            signal=item["rate"][np.ix_(yrows,indices)]-np.array(base)[None,:]
            counts=np.where(clean,signal,0).sum(axis=1)
            normalized=counts*len(indices)/n
            shape=widths(yrows,normalized,nominal)
            without=widths(yrows,counts,nominal)
            fwhm=np.diff(shape["crossingsDetectorRows"])[0]*item["arcsecPerRow"]
            windows.append(dict(windowNominalAngstrom=[lo,hi],minDqCleanColumns=int(n.min()),
               availableColumns=len(indices),validColumnsPerRow=n.tolist(),rows=yrows.tolist(),
               countsPerSecondPerRow=normalized.tolist(),shape=shape,
               fwhmArcsec=float(fwhm),
               withoutSupportNormalizationFwhmArcsec=float(np.diff(without["crossingsDetectorRows"])[0]*item["arcsecPerRow"])))
        results.append({k:item[k] for k in ("file","arcsecPerRow","angle","apertureAngle","exposure","wavelengthCalStatus")}
                       |dict(windows=windows))
    return dict(target=obj["target"],catalogueSkyPosition=obj["hstTargetJ2000"], directXY=[x,y],
                directYPositionAngle=direct_angle,profiles=results)


def main(root,out):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    inv=json.loads(read(root/"acquisizione.json",INVENTORY))
    reports=[analyze(root,obj) for obj in inv["report"]]
    result=dict(schema="BKL046_DEMCELS_STIS_PN_HALPHA_CROSS_DISPERSION_V1",acquisitionSha256=INVENTORY,
                commonDqZeroMask=True,physicalTwoDimensionalProfileVerified=False,
                wavelengthConfirmedFromCalibrationLines=False,scientificClosuresAdded=0,targets=reports)
    with out.open("x", encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
