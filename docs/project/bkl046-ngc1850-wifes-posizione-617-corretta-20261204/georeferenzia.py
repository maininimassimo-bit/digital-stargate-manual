"""Locate approximate published footprint by registering the background to DSS2."""
import csv
import json
from hashlib import sha256
from pathlib import Path
import sys

HERE=Path(__file__).parent
sys.path[:0]=["O:/BKL046-ACS-WFC-runtime-7.2.0",
             str(HERE.parent/"BKL046-F656N-NGC6440-pairability-20261204/runtime-scipy")]
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
import numpy as np
from PIL import Image
from scipy import ndimage, signal, optimize

REFERENCE_SHA="bd291fb26b83171bfbc640dae43653cbf4570c66c841ab488dc3858e0f402161"
FIGURE_SHA="e1779d6f4f2d90c693786164656a16bf1779c846ade04ba2aa5810d1006a50d3"
# Pixel rectangles measured in the page rendering with an allowance on line thickness.
FIELDS={"WAGGS":[769,799,868,952],"field1":[830,869,931,1020],
        "field2":[830,738,931,891],"field3":[744,857,844,1008],
        "field5":[657,794,758,946],"field6":[658,955,758,1107],
        "field7":[732,1162,885,1262]}
CATALOG_PIN="9b99a6e835dc3a09b3caac0ac508c920045d3976f1318a70ca54d90cdf5c56c4"


def read(path,pin):
    if sha256(path.read_bytes()).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return path


def contrast(raw, low, high, sigma):
    normalized=np.clip((raw-low)/(high-low),0,1)**.55
    return (ndimage.gaussian_filter(normalized,sigma)
            -ndimage.gaussian_filter(normalized,4.0))


def main():
    catalog=HERE.parent/"BKL046-SPCC-NGC1850-MUSE-cromatico-v693/catalogo-kamann.tsv"
    rows=list(csv.DictReader((line for line in read(catalog,CATALOG_PIN).read_text(encoding="utf-8").splitlines()
                             if line.strip() and not line.startswith("#")),delimiter="\t"))
    matches=[r for r in rows if r["Id"].strip()=="617" and r["GaiaEDR3"].strip()=="4661271076597871488"]
    if len(matches)!=1:
        raise ValueError("ID 617 and Gaia counterpart did not match uniquely")
    selected=matches[0]
    sky=SkyCoord(float(selected["RAJ2000"]),float(selected["DEJ2000"]),unit="deg",frame="fk5").icrs
    target=(sky.ra.deg,sky.dec.deg)
    previous=SkyCoord(77.16764207754,-68.75697328359,unit="deg",frame="icrs")
    pdf=np.array(Image.open(read(HERE/"figura-4-2.png",FIGURE_SHA)).convert("RGB"))[604:1326,466:1135]
    gray=pdf.astype(float).mean(axis=-1)/255
    colour=pdf.max(axis=-1)-pdf.min(axis=-1)>14
    mask=~ndimage.binary_dilation(colour,iterations=9)
    with fits.open(read(HERE/"dss2-red.fits",REFERENCE_SHA),memmap=False) as src:
        d=src[0].data.astype(float)
        w=WCS(src[0].header).celestial
    q=np.percentile(d,(20,99.5))
    dss=contrast(d[::-1],*q,.55)
    best=[]
    for rot in range(4):
        for mirror in (False,True):
            source=np.rot90(np.fliplr(dss) if mirror else dss,rot)
            for s in np.linspace(.225,.285,25):
                f=ndimage.zoom(gray,s,order=1)
                m=ndimage.zoom(mask.astype(float),s,order=0)>0
                t=contrast(f,.08,.92,.6)*m
                t-=m*t[m].mean()
                corr=signal.fftconvolve(source,t[::-1,::-1],mode="valid")
                ss=signal.fftconvolve(source*source,m[::-1,::-1].astype(float),mode="valid")
                mu=signal.fftconvolve(source,m[::-1,::-1].astype(float),mode="valid")
                corr/=np.sqrt(np.maximum(1e-10,(ss-mu*mu/m.sum())*(t*t).sum()))
                k,l=np.unravel_index(corr.argmax(),corr.shape)
                best.append((float(corr[k,l]),rot,mirror,float(s),int(l),int(k)))
    best.sort(reverse=True)
    ncc, rotation, mirror, fraction, x0, y0 = best[0]
    opposite=next(item for item in best if item[1:3]!=best[0][1:3])
    if (rotation,mirror)!=(0,False) or ncc<.45 or opposite[0]>.25:
        raise ValueError("No unique coarse registration")
    fy,fx=np.mgrid[8:gray.shape[0]-8:4,8:gray.shape[1]-8:4]
    geometric_mask=(np.abs(fx-342)>131)|(np.abs(fy-287)>142)
    image=contrast(gray,.08,.92,2.4)
    reference_samples=image[fy,fx]
    optical=mask[fy,fx]&geometric_mask
    alternating=((fx//84+fy//84)%2).astype(bool)
    a0=np.array([fraction,0.,0.,fraction,x0,y0])
    bounds=[(.24,.265),(-.009,.009),(-.009,.009),(.24,.265),(x0-12,x0+12),(y0-12,y0+12)]

    def match(params, subset):
        matrix=params[:4].reshape(2,2)
        xy=np.stack((fx[subset],fy[subset]),axis=0)
        x,y=matrix@xy+params[4:,None]
        source=ndimage.map_coordinates(dss,[y,x],order=1,mode="constant",cval=0.)
        return float(np.corrcoef(reference_samples[subset],source)[0,1])

    coords=w.world_to_pixel_values(*target)
    dss_target=np.array([float(coords[0]),d.shape[0]-1-float(coords[1])])
    fits_=[]
    for subset in (optical, optical&alternating, optical&~alternating):
        fit=optimize.minimize(lambda x:-match(x,subset),a0,bounds=bounds,method="Powell",
                              options=dict(xtol=1e-8,ftol=1e-9))
        if not fit.success:
            raise ValueError("Footprint registration failed")
        params=fit.x
        matrix=params[:4].reshape(2,2)
        point=np.linalg.solve(matrix,dss_target-params[4:])+np.array([466.,604.])
        comparison=optical&~subset if np.any(optical&~subset) else subset
        c=float(match(params,comparison))
        if c<.35:
            raise ValueError("Insufficient independent tile agreement")
        distances={}
        for name,(left,top,right,bottom) in FIELDS.items():
            px,py=point
            dx,dy=max(left-px,px-right,0),max(top-py,py-bottom,0)
            inside=dx==dy==0
            nominal=-(min(px-left,right-px,py-top,bottom-py)) if inside else np.hypot(dx,dy)
            distances[name]=round(float(nominal),6)
        fits_.append({"samples":int(subset.sum()),"fitCorrelation":float(-fit.fun),
                      "disjointCorrelation":c,"pdfTargetPixel":point.tolist(),
                      "signedDistanceFromApproximateEdgesPdfPixels":distances})

    report={"schema":"BKL046_NGC1850_WIFES_PUBLISHED_FOOTPRINT_V1",
            "referenceFitsSha256":REFERENCE_SHA,"figurePngSha256":FIGURE_SHA,
            "targetIcrsDegrees":target,"catalogSha256":CATALOG_PIN,"gaiaSource":"4661271076597871488",
            "earlierCoordinateSeparationArcsec":float(sky.separation(previous).arcsec),
            "catalogF438w":float(selected["F438w"]),"catalogF438wError":float(selected["e_F438w"]),"coarseCorrelation":ncc,
            "bestOtherOrientationCorrelation":opposite[0],"footprintRectangles":FIELDS,
            "fits":fits_,"pixelScalePdfApproxArcsec":.2525,
            "wifesCubeWcsVerified":False,"independentSourceSpectrumVerified":False,
            "methodScope":"publication figure astrometry with DSS2 plate and disjoint tile fits; not an IFU exposure WCS"}
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=out)
    print(json.dumps(report,sort_keys=True))

if __name__=="__main__":
    main()
