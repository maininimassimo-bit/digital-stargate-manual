import hashlib
import json
from pathlib import Path
import re
import sys
import warnings

from astropy.io import fits
from astropy.time import Time
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np
from scipy.ndimage import maximum_filter, median_filter
from scipy.optimize import brentq


PIN={
    "ibch01vgq_flt.fits":"afc92dbdab0d8b471dcaabd0eef378459a83e4fffc3dd9a2763ae62330aafdca",
    "ibch01vhq_flt.fits":"ffea8fd8f488375db5e2745837d70cf6af0c268ccbce790c3bc91aee44a197cb",
    "incrocio-stsci.txt":"f8b03d606ffadadac8ed174e483c06e7bee8c7a6b95619a6c31e15a8be4c63d0",
    "UVIS_G280_CCD1_V2.conf":"58e64a41fafd43bc05df28f89e6477a065a05fdcf296f9edc4257eae013337e8",
    "WFC3.UVIS.G280.CCD1.m1.sens.2021.fits":"8b4557dcf89c1ce701403dbeab7cc9596cc087eb5aad635819bd97ed74d18bf3",
    "WFC3.UVIS.G280.CCD1.p1.sens.2021.fits":"2b1806c83b5df0001cae514fe1c216b525563aa8eb62779bb9bb137519fe910c",
}


def pinned(directory,name):
    p=directory/name
    with p.open("rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest()==PIN[name],name
    return p


def coefficients(path):
    groups={}
    for line in path.read_text().splitlines():
        terms=line.split()
        match=re.fullmatch(r"(DISP[XYL])_([+-]1)_(\d+)",terms[0]) if terms else None
        if match:
            name,order,idx=match.groups()
            values=[float(v) for v in terms[1:]]
            assert len(values) in (1,6)
            groups.setdefault((order,name),{})[int(idx)]=values
    expected={(order,function) for order in ("+1","-1") for function in ("DISPX","DISPY","DISPL")}
    assert set(groups)==expected
    result={}
    for key,rows in groups.items():
        assert sorted(rows)==list(range(len(rows)))
        result[key]=[rows[i] for i in range(len(rows))]
    return result


def evaluated(group,xy):
    x,y=xy
    field=[1,x,y,x*x,x*y,y*y]
    return np.array([sum(c*v for c,v in zip(row,field)) for row in group])


def polynomial(conf,order,xy):
    return [evaluated(conf[order,f],xy) for f in ("DISPX","DISPY","DISPL")]


def trace_at(coefficients,lambda_vac,origin):
    x,y,wavelength=coefficients
    domain=np.linspace(0,1,1001)
    values=np.polynomial.polynomial.polyval(domain,wavelength)-lambda_vac
    changes=np.flatnonzero(values[1:]*values[:-1]<0)
    if len(changes)!=1:
        return None
    i=changes[0]
    t=brentq(lambda p:np.polynomial.polynomial.polyval(p,wavelength)-lambda_vac,domain[i],domain[i+1])
    offset=np.array([np.polynomial.polynomial.polyval(t,x),np.polynomial.polynomial.polyval(t,y)])
    check=float(np.polynomial.polynomial.polyval(t,wavelength))
    if abs(check-lambda_vac)>1e-6:
        raise ValueError("Inverse wavelength solution did not close")
    return origin+offset,t


def corners(position,shape,margin):
    x,y=position
    return bool(margin<=x<shape[1]-margin and margin<=y<shape[0]-margin)


def peak_at(ff,world):
    sci=ff["SCI"]
    wcs=WCS(sci.header,fobj=ff)
    xy=wcs.all_world2pix([world],0)[0]
    x,y=np.rint(xy).astype(int)
    patch=sci.data[y-4:y+5,x-4:x+5].astype(float)
    flag=ff["DQ"].data[y-4:y+5,x-4:x+5]
    assert patch.shape==(9,9)
    j,i=np.mgrid[y-4:y+5,x-4:x+5]
    valid=np.isfinite(patch)&(flag==0)
    near=np.hypot(i-xy[0],j-xy[1])<=2
    where=np.unravel_index(np.argmax(np.where(valid&near,patch,-np.inf)),patch.shape)
    core=(abs(i-i[where])<=1)&(abs(j-j[where])<=1)&valid
    level=np.median(patch[valid])
    weights=np.where(core,np.maximum(patch-level,0),0)
    assert weights.sum()>0
    return xy,np.array([(weights*i).sum()/weights.sum(),(weights*j).sum()/weights.sum()])


def project_centres(conf,direct,origin,maximum_dq=0):
    image=direct["SCI"].data.astype(float)
    valid=np.isfinite(image)&(direct["DQ"].data<=maximum_dq)
    filled=np.where(valid,image,0)
    signal=filled-median_filter(filled,size=7)
    candidates=valid&(filled==maximum_filter(filled,size=5))&(signal>0)
    ranks=sorted(((float(signal[y,x]),int(x),int(y)) for y,x in np.argwhere(candidates)),reverse=True)[:360]
    return [(v,np.array([x,y])+origin) for v,x,y in ranks]


def trace_background(ff,xy):
    sci=ff["SCI"].data
    dq=ff["DQ"].data
    x,y=np.rint(xy).astype(int)
    if not corners(xy,sci.shape,9):
        return None
    values=sci[y-7:y+8,x-2:x+3].astype(float)
    flags=dq[y-7:y+8,x-2:x+3]
    clean=np.isfinite(values)&(flags==0)
    sky=np.r_[0:4,11:15]
    core=np.r_[6:9]
    reference=values[sky][clean[sky]]
    central=values[core][clean[core]]
    return dict(validCorePixels=int(len(central)),validBackgroundPixels=int(len(reference)),
                finiteSignedNetElectrons=None if not len(central) or not len(reference)
                else float(np.sum(central-np.median(reference))))


def main():
    directory,output=map(Path,sys.argv[1:])
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    config=coefficients(pinned(directory,"incrocio-stsci.txt"))
    assert config==coefficients(pinned(directory,"UVIS_G280_CCD1_V2.conf"))
    lambdas={"HbetaBlue":4848.0,"Hbeta":4866.695,"HbetaRed":4882.0,"Halpha":6570.02}
    with fits.open(pinned(directory,"ibch01vgq_flt.fits"),memmap=False) as direct, fits.open(
                   pinned(directory,"ibch01vhq_flt.fits"),memmap=False) as grism:
        ref,obs=direct[0].header,grism[0].header
        assert (ref["FILTER"],ref["APERTURE"],obs["FILTER"],obs["EXPTIME"])==("F606W","G280-REF","G280",600.0)
        assert ref["PROPOSID"]==obs["PROPOSID"]==11923
        headers=direct["SCI"].header,grism["SCI"].header
        assert all(h["CCDCHIP"]==1 for h in headers)
        offsets=[-np.array([h["LTV1"],h["LTV2"]]) for h in headers]
        assert np.array_equal(*offsets)
        year=Time((ref["EXPSTART"]+ref["EXPEND"])/2,format="mjd",scale="utc").jyear
        ra,dec=77.16855186683,-68.76546284541
        world=[ra+1.604*(year-2016)/(3_600_000*np.cos(np.deg2rad(dec))),dec-.735*(year-2016)/3_600_000]
        gaia,peak=peak_at(direct,world)
        absolute=peak+offsets[0]
        other_origins=project_centres(config,direct,offsets[0])
        shape=grism["SCI"].data.shape
        records={}
        response={}
        for order, tag in (("+1","p1"),("-1","m1")):
            name=f"WFC3.UVIS.G280.CCD1.{tag}.sens.2021.fits"
            with fits.open(pinned(directory,name)) as sensitivity:
                w=sensitivity[1].data["WAVELENGTH"].astype(float)
                s=sensitivity[1].data["SENSITIVITY"].astype(float)
            allowed=w[s>.01*s.max()]
            response[order]=(float(allowed.min()),float(allowed.max()))
            model=polynomial(config,order,absolute)
            records[order]={}
            for line,lambda_vac in lambdas.items():
                choice=trace_at(model,lambda_vac,absolute)
                if choice is None:
                    records[order][line]=dict(status="NO_UNIQUE_ROOT")
                    continue
                full,t=choice
                xy=full-offsets[1]
                records[order][line]=dict(status="ON_SUBARRAY" if corners(xy,shape,0) else "OUTSIDE_SUBARRAY",
                    wavelengthVacuumAngstrom=lambda_vac,positionInGrismXY=xy.tolist(),sampleParameter=float(t),
                    sensitivity=float(np.interp(lambda_vac,w,s)),hasNinePixelMargin=corners(xy,shape,9),
                    localDetectorIndicator=trace_background(grism,xy))
        intersections=[]
        for order in ("+1","-1"):
            item=records[order]["Hbeta"]
            if item["status"]!="ON_SUBARRAY":
                continue
            center=np.array(item["positionInGrismXY"])+offsets[1]
            for strength,source in other_origins:
                if np.linalg.norm(source-absolute)<=4:
                    continue
                for other in ("+1","-1"):
                    x,y,w=polynomial(config,other,source)
                    t=np.linspace(0,1,701)
                    wavelengths=np.polynomial.polynomial.polyval(t,w)
                    valid=(wavelengths>=response[other][0])&(wavelengths<=response[other][1])
                    if not np.any(valid):
                        continue
                    steps=np.column_stack((np.polynomial.polynomial.polyval(t[valid],x),
                                           np.polynomial.polynomial.polyval(t[valid],y)))+source
                    distance=np.linalg.norm(steps-center,axis=1)
                    nearest=distance.argmin()
                    if distance[nearest]<=3:
                        intersections.append(dict(targetOrder=order,otherOrder=other,
                            sourcePositionInDirectXY=(source-offsets[0]).tolist(),
                            approximateDistancePixel=float(distance[nearest]),
                            approximateInterloperWavelengthVacuumAngstrom=float(wavelengths[valid][nearest])))
        data=dict(schema="BKL046_NGC1850_HST_G280_617_GEOMETRY_V1", pins=PIN,
                  directAndGrismStartDifferenceSeconds=(obs["EXPSTART"]-ref["EXPSTART"])*86400,
                  targetGaiaPositionInDirectXY=gaia.tolist(),targetPeakInDirectXY=peak.tolist(),
                  pixelOriginFullChip=offsets[0].tolist(),firstOrders=records,
                  nearbyGeometricTraceIntersections=intersections, directImageLocalPeaksConsidered=len(other_origins),
                  higherOrderContaminationExcluded=False,wavelengthVerifiedWithCalibrationLines=False,
                  independentSpectrumQualified=False)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
