from hashlib import sha256
from io import BytesIO
import json
from math import hypot, log, log10, sqrt
from pathlib import Path
from statistics import mean
import sys

PINS = {
    "acquisizione.json": "9ef2ef24e5724285a51a176e36c572b3eaa11171f0d94d900e4cf4829e907c3c",
    "protocollo.json": "a5a55823e81051807d6a72ca341c1044ab0b5b7590a8b69205b75880548a0387",
}
GAIA_REPORT = "8ef37ac0c9cd136ae2b1fdb4a04efb46c183fdb5fe9cffddb85ea1271489ec49"
MODELS = ("errOnly","medianMad","medianSector")
COLORS = ("F438W-F606W","F438W-F814W","F606W-F814W")


def pin(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Input changed: {path}")
    return raw


def freeze(path,obj):
    raw=(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as out:
            out.write(raw)
    return sha256(raw).hexdigest()


def frame(np,pam,fits,input_bytes,saved,annulus):
    with fits.open(BytesIO(input_bytes),memmap=False) as image:
        primary=image[0].header
        sci,=[h for h in image if h.name=="SCI" and h.header["CCDCHIP"]==1]
        header=sci.header
        err,dq=(image[k,header["EXTVER"]] for k in ("ERR","DQ"))
        if primary["PROPOSID"]!=11426 or primary["EXPTIME"]!=saved["exptimeSeconds"] or sci.shape!=err.shape or sci.shape!=dq.shape:
            raise ValueError("Frozen frame identity differs")
        if header["BUNIT"]!="ELECTRONS" or err.header["BUNIT"]!="ELECTRONS":
            raise ValueError("Unexpected SCI/ERR units")
        height,width=sci.shape
        xoff,yoff=(abs(float(header[k])) for k in ("LTV1","LTV2"))
        if not xoff.is_integer() or not yoff.is_integer():
            raise ValueError("Nonintegral PAM footprint")
        area=pam[int(yoff):int(yoff)+height,int(xoff):int(xoff)+width]
        data=sci.data.astype(float)*area
        error=err.data.astype(float)*area
        good=(dq.data==0)&np.isfinite(data)&np.isfinite(error)&(error>0)
    x,y=saved["centerXY"]
    yy,xx=np.ogrid[:height,:width]
    radial=(xx-x)**2+(yy-y)**2
    lo,hi=annulus
    sky_mask=good&(radial>=lo**2)&(radial<=hi**2)
    sky=data[sky_mask]
    sky_median=float(np.median(sky))
    sy,sx=np.nonzero(sky_mask)
    bins=np.floor((np.arctan2(sy-y,sx-x)+np.pi)/(2*np.pi)*8).astype(int)%8
    if len(set(bins))!=8:
        raise ValueError("Incomplete sky sectors")
    deleted=[float(np.median(sky[bins!=k])) for k in range(8)]
    generators = dict(errOnly=0.0,
                      medianMad=sqrt(np.pi/(2*len(sky)))*1.482602218505602*float(np.median(np.abs(sky-sky_median))),
                      medianSector=sqrt(7/8*sum((level-mean(deleted))**2 for level in deleted)))
    flux,variance,pixel_count=({} for _ in range(3))
    for r in (5,10):
        mask=radial<=r*r
        if not good[mask].all():
            raise ValueError("Frozen aperture support differs")
        flux[r]=float(np.sum(data[mask]-sky_median))
        replay=flux[r]*header["PHOTFLAM"]/saved["exptimeSeconds"]
        if flux[r]<=0 or abs(replay/saved["fluxCalibratedRadii"][str(r)]-1)>1e-9:
            raise ValueError("Aperture flux mismatch")
        variance[r]=float(np.sum(np.square(error[mask])))
        pixel_count[r]=int(mask.sum())
    uncertainty={}
    for name,bg in generators.items():
        # Equivalent to propagation with covariance equal to the inner pixel
        # variance plus the covariance from the common sky estimate.
        relative=(1/flux[10]-1/flux[5])**2*variance[5]
        relative+=(variance[10]-variance[5])/flux[10]**2
        relative+=(pixel_count[10]/flux[10]-pixel_count[5]/flux[5])**2*bg**2
        uncertainty[name]=2500/log(10)*sqrt(relative)
    return dict(file=saved["file"],centerXY=[x,y],physicalCenterXY=[x+xoff,y+yoff],skyPixels=len(sky),
                backgroundSigmaElectrons=generators,fluxElectrons=flux,
                apertureGrowthMmag=2500*log10(flux[10]/flux[5]),growthSigmaMmag=uncertainty)


def main():
    root,parent,deps,target=map(Path,sys.argv[1:])
    sys.path.insert(0,str(deps))
    import numpy as np
    import astropy
    from astropy.io import fits
    if (np.__version__,astropy.__version__)!=("2.3.5","7.2.0"):
        raise ValueError("Runtime differs")
    source=json.loads(pin(root/"riscontro-Gaia.json",GAIA_REPORT))
    plan=json.loads(pin(parent/"protocollo.json",PINS["protocollo.json"]))
    captured=json.loads(pin(parent/"acquisizione.json",PINS["acquisizione.json"]))
    files={r["file"]:r["sha256"] for a in captured["records"] for r in a["entries"]}
    pam=fits.getdata(BytesIO(pin(parent/"UVIS1wfc3_map.fits",plan["pam"]["1"])))
    spec=freeze(root/"protocollo.json",dict(schema="BKL046_IAAU61_NESTED_APERTURE_ERR_SKY_V1",source=GAIA_REPORT,
        parents=PINS,axis="FILTER_COLOR/2",models=MODELS,radii=[5,10],skyAnnulus=plan["skyAnnulus"],sectors=8,
        limitation="Diagonal ERR plus shared annulus median; no PSF, centering, detector or calibration covariance. Dithers share one visit."))
    groups=[g for g in source["groups"] if "crossBandGrowthMmag" in g]
    if len(groups)!=2 or any((g["visit"],g["chip"])!=("iaau61",1) for g in groups):
        raise ValueError("Frozen sample differs")
    evidence=[]
    for group in groups:
        estimates={band:frame(np,pam,fits,pin(parent/"source"/saved["file"],files[saved["file"]]),saved,plan["skyAnnulus"])
                   for band,saved in group["crossBandStates"].items()}
        evidence.append(dict(dither=group["dither"],states=estimates))
    if len({r["file"] for g in evidence for r in g["states"].values()})!=6:
        raise ValueError("Repeated exposure")
    summary={}
    for color in COLORS:
        a,b=color.split("-")
        dither_values=[]
        for group,ref in zip(evidence,groups,strict=True):
            p,q=(group["states"][k] for k in (a,b))
            value=p["apertureGrowthMmag"]-q["apertureGrowthMmag"]
            if abs(value-ref["crossBandGrowthMmag"][color])>1e-8:
                raise ValueError("Dither color did not replay")
            dither_values.append(value)
        signed=dither_values[0]-dither_values[1]
        sigma={m:hypot(*(g["states"][band]["growthSigmaMmag"][m] for g in evidence for band in (a,b))) for m in MODELS}
        summary[color]=dict(ditherGrowthMmag=dither_values,ditherDifferenceMmag=signed,
                            sigmaMmag=sigma,absoluteOverSigma={m:abs(signed)/v for m,v in sigma.items()})
    bound=freeze(target,dict(protocolSha256=spec,summary=summary,dithers=evidence,
                              scientificClosures=0,nativeExecutions=0))
    print(bound,json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    main()

