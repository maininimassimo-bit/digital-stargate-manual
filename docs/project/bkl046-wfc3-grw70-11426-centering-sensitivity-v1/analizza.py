from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from math import log10
from pathlib import Path
import sys

PINS = {
    "acquisizione.json": "9ef2ef24e5724285a51a176e36c572b3eaa11171f0d94d900e4cf4829e907c3c",
    "protocollo.json": "a5a55823e81051807d6a72ca341c1044ab0b5b7590a8b69205b75880548a0387",
}
NOISE="306037c4620d42564a971b24b5a199144231a68c246a574c2568c1658f1982ca"
AXES=(-0.50,-0.25,0.0,0.25,0.50)
COLORS=("F438W-F606W","F438W-F814W","F606W-F814W")


def pinned(path,expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"Unexpected input: {path}")
    return data


def freeze(path,value):
    data=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as target:
            target.write(data)
    return sha256(data).hexdigest()


def series(np,pam,fits,data,saved,plan):
    with fits.open(BytesIO(data),memmap=False) as f:
        sci,=[h for h in f if h.name=="SCI" and h.header["CCDCHIP"]==1]
        h=sci.header
        err,dq=(f[k,h["EXTVER"]] for k in ("ERR","DQ"))
        sx,sy=(abs(float(h[k])) for k in ("LTV1","LTV2"))
        if not sx.is_integer() or not sy.is_integer():
            raise ValueError("Nonintegral PAM footprint")
        height,width=sci.shape
        sx,sy=int(sx),int(sy)
        area=pam[sy:sy+height,sx:sx+width]
        image=sci.data.astype(float)*area
        error=err.data.astype(float)*area
        clean=(dq.data==0)&np.isfinite(image)&np.isfinite(error)&(error>0)
    yy,xx=np.ogrid[:height,:width]
    lo,hi=plan["skyAnnulus"]
    x0,y0=saved["centerXY"]
    rows=[]
    for dx,dy in product(AXES,repeat=2):
        x,y=x0+dx,y0+dy
        item=dict(offsetPx=[dx,dy],state="SKY_BOUNDARY")
        rows.append(item)
        if not (hi<=x<width-hi and hi<=y<height-hi):
            continue
        radial=(xx-x)**2+(yy-y)**2
        ann=(lo*lo<=radial)&(radial<=hi*hi)
        use=ann&clean
        if use.sum()<plan["minSkyFraction"]*ann.sum():
            item["state"]="SKY_SUPPORT"
            continue
        background=float(np.median(image[use]))
        masks={r:radial<=r*r for r in (5,10)}
        if not all(clean[mask].all() for mask in masks.values()):
            item["state"]="APERTURE_SUPPORT"
            continue
        sums={r:float(np.sum(image[mask]-background)) for r,mask in masks.items()}
        if not 0<sums[5]<sums[10]:
            item["state"]="NO_POSITIVE_NESTED_FLUX"
            continue
        if dx==dy==0 and any(abs(sums[r]/saved["fluxElectrons"][str(r)]-1)>1e-9 for r in sums):
            raise ValueError("Frozen zero-shift flux did not replay")
        item.update(state="VALID",fluxElectrons=sums,aperturePixelCount={r:int(m.sum()) for r,m in masks.items()},
                    skyPixels=int(use.sum()),growthMmag=2500*log10(sums[10]/sums[5]))
    return rows


def main():
    root,parent,deps,output=map(Path,sys.argv[1:])
    sys.path.insert(0,str(deps))
    import numpy as np
    import astropy
    from astropy.io import fits
    if (np.__version__,astropy.__version__)!=("2.3.5","7.2.0"):
        raise ValueError("Numerical runtime differs")
    old=json.loads(pinned(root/"riscontro-incertezza.json",NOISE))
    plan=json.loads(pinned(parent/"protocollo.json",PINS["protocollo.json"]))
    capture=json.loads(pinned(parent/"acquisizione.json",PINS["acquisizione.json"]))
    files={r["file"]:r["sha256"] for a in capture["records"] for r in a["entries"]}
    pam=fits.getdata(BytesIO(pinned(parent/"UVIS1wfc3_map.fits",plan["pam"]["1"])))
    spec=freeze(root/"protocollo.json",dict(schema="BKL046_IAAU61_CENTER_GRID_V1",parent=PINS,noiseReport=NOISE,axesPx=AXES,
        selection="Frozen WFC3 iaau61 UVIS1 triplets, with the same DQ, PAM, sky median and apertures.",
        metric="Compare common grid offsets and worst-case independent offsets, using only clean configurations.",
        scope="Deterministic center sensitivity, with no inferred distribution of the true center. Noise ratios use frozen formal uncertainties."))
    triplets=[]
    for dither in old["dithers"]:
        states={b:series(np,pam,fits,pinned(parent/"source"/r["file"],files[r["file"]]),r,plan)
                for b,r in dither["states"].items()}
        triplets.append(dict(dither=dither["dither"],states=states))
    if len(triplets)!=2 or len({r["file"] for g in old["dithers"] for r in g["states"].values()})!=6:
        raise ValueError("Unexpected dither cohort")
    out={}
    for c in COLORS:
        a,b=c.split("-")
        frames=[triplets[g]["states"][band] for g,band in ((0,a),(0,b),(1,a),(1,b))]
        signs=(1,-1,-1,1)
        frozen=old["summary"][c]["ditherDifferenceMmag"]
        scales={}
        for limit in (0.25,0.50):
            choices=[{tuple(r["offsetPx"]):r["growthMmag"] for r in f if r["state"]=="VALID"
                      and max(map(abs,r["offsetPx"]))<=limit} for f in frames]
            common=set.intersection(*(set(f) for f in choices))
            aligned={offset:sum(s*f[offset] for f,s in zip(choices,signs,strict=True)) for offset in sorted(common)}
            if abs(aligned[(0.0,0.0)]-frozen)>1e-8:
                raise ValueError("Nominal signed contrast did not replay")
            u,v,w,z=(np.array([s*value for value in f.values()]) for s,f in zip(signs,choices,strict=True))
            grid=(u[:,None,None,None]+v[None,:,None,None]+w[None,None,:,None]+z[None,None,None,:])
            low,high,below=float(grid.min()),float(grid.max()),float(np.abs(grid).min())
            sig=old["summary"][c]["sigmaMmag"]["medianSector"]
            scales[str(limit)]=dict(commonCases=len(common),validOffsetsPerFrame=[len(f) for f in choices],
                                   commonSignedRangeMmag=[min(aligned.values()),max(aligned.values())],
                                   independentSignedRangeMmag=[low,high],independentMinAbsOverOriginalSigma=below/sig,
                                   independentCases=int(grid.size),independentAboveThreeOriginalSigma=int(np.count_nonzero(np.abs(grid)>3*sig)))
        out[c]=dict(nominalMmag=frozen,sensitivity=scales)
    pin=freeze(output,dict(protocolSha256=spec,summary=out,dithers=triplets,scientificClosures=0,nativeExecutions=0))
    print(pin,json.dumps(out,sort_keys=True))


if __name__=="__main__":
    main()


