"""Project spatially extracted ESO/MUSE spectra into the archived WFC3 filters."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import warnings

STARS={
    "4661271072268077952":("7952","9b5f79dd4c1445d9d97be635ab821b21348c282157884b1a56125e332ae66e8d"),
    "4661271076597871488":("1488","efbab4e6e60bf3a1c1aa5115582ae7feb591f56537d7ac0fdad88dd0a82d884d"),
    "4661271076629345152":("5152","f969cc73376a742c85801e5296cad5cbdddbf5b358e77872cc19a3cbca26aeef"),
}
ESO_CSV="428e9c2f75ec407d41c284581da7393f14422ca7846eb72b51eb648ec9366598"
GAIA="83d15dbde6f4db54b5a32072503022eac270dd9856606e9d0ac4b4e2ea6cc3a8"
DID="ivo://eso.org/ID?ADP.2021-03-22T08:24:27.277"
CENTROID_LIMIT_ARCSEC=.35


def read(path,sha):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def position(data,x,y,wave):
    limits=(wave>=5100)&(wave<=5300)
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",message="All-NaN slice encountered",category=RuntimeWarning)
        image=np.nanmedian(data[limits],axis=0)
    j,i=np.mgrid[:image.shape[0],:image.shape[1]]
    rr=(i-x)**2+(j-y)**2
    mask=(rr<=25)&np.isfinite(image)
    if mask.sum()<40:
        raise ValueError("Invalid spatial footprint")
    xg,yg,z=i[mask],j[mask],image[mask]
    med=np.median(z)
    amplitude=float(np.max(z)-med)
    if amplitude<=0:
        raise ValueError("No positive optical continuum")
    def residual(p):
        a,b,dx,dy,s=p
        return (a*np.exp(-((xg-dx)**2+(yg-dy)**2)/(2*s**2))+b-z)/amplitude
    fit=least_squares(residual,(amplitude,med,x,y,1.8),
                      bounds=([0,-np.inf,x-2,y-2,.7],[np.inf,np.inf,x+2,y+2,4.0]))
    if not fit.success:
        raise ValueError("Centroid fit failed")
    _,_,cx,cy,s=fit.x
    return cx,cy,s,float(np.hypot(cx-x,cy-y))


def astrometry(path,gaia,epoch):
    with fits.open(path,memmap=False) as image:
        data,var=image["DATA"].data,image["STAT"].data
        h=image["DATA"].header
        if data.shape!=var.shape or h["CTYPE3"]!="AWAV" or h["CUNIT3"]!="angstrom":
            raise ValueError("Unexpected MUSE axes")
        air=h["CRVAL3"]+(np.arange(data.shape[0])+1-h["CRPIX3"])*h["CD3_3"]
        ra,dec,pmra,pmdec=gaia
        ra+=pmra*(epoch-2016)/(3_600_000*np.cos(np.deg2rad(dec)))
        dec+=pmdec*(epoch-2016)/3_600_000
        wcs=WCS(h,naxis=2)
        x,y=wcs.all_world2pix([[ra,dec]],0)[0]
        cx,cy,s,displacement=position(data,x,y,air)
        scale=float(3600*np.sqrt(abs(np.linalg.det(wcs.pixel_scale_matrix))))
        offset=displacement*scale
        return dict(gaiaXY=[float(x),float(y)],fitXY=[cx,cy],
                    offsetArcsec=offset,fitFwhmArcsec=2.35482*s*scale,
                    fitAtPositionBound=bool(np.isclose(abs(cx-x),2) or np.isclose(abs(cy-y),2)),
                    waveAirAngstrom=[float(air[0]),float(air[-1])],
                    astrometricCheckPassed=bool(offset<=CENTROID_LIMIT_ARCSEC))


def main(root,work):
    eso=list(csv.DictReader(read(work/"eso-cubi.csv",ESO_CSV).decode().splitlines()))
    product,=[x for x in eso if x["obs_publisher_did"]==DID]
    mjd=(float(product["t_min"])+float(product["t_max"]))/2
    epoch=Time(mjd,format="mjd",scale="utc").jyear
    gaia={}
    for line in read(root/"BKL046-SPCC-WFC3-conteggi-v667/ngc1850-gaia-asu.tsv",GAIA).decode().splitlines():
        terms=line.split("\t")
        if terms[0].strip() in STARS:
            gaia[terms[0].strip()]=tuple(map(float,terms[1:5]))
    stars={}
    for sid,(suffix,pin) in STARS.items():
        path=work/f"muse-{suffix}.fits"
        read(path,pin)
        stars[sid]=dict(fits=path.name,fitsSha256=pin,**astrometry(path,gaia[sid],epoch))
    print(json.dumps(dict(schema="BKL046-NGC1850-ESO-MUSE-cutouts-v682",
                          esoProduct=DID,epochApproximation=epoch,
                          centroidLimitArcsec=CENTROID_LIMIT_ARCSEC,stars=stars,
                          sourcesPassingCentroidCheck=sum(star["astrometricCheckPassed"] for star in stars.values()),
                          ratiosComputed=False,scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[3])
    import numpy as np
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning,WCS
    from scipy.optimize import least_squares
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]),Path(sys.argv[2]))
