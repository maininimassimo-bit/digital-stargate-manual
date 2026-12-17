"""Check the June-study deficit positions in one additional 2019 ZTF exposure."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


def pinned(path, digest):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Different input: {path}")
    return raw


def main(root, folder):
    sys.path.insert(0,str(root/"BKL046-ACS-WFC-runtime-7.2.0"))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS
    from astropy.wcs.utils import proj_plane_pixel_scales

    geometry=json.loads(pinned(folder/"riscontro.json",
        "41219340a1c50015ef3c37f9e744e190e763567013a2af02700b3aea8fb527e8"))
    report=json.loads(pinned(folder/"qualifica-2019.json",
        "339cc961a2f56ad19161f827c8620c1f6f4e9114dc707e36304186b25aaf6da0"))
    sampler=root/"BKL046-M20-Copertura-Sei-Visite-20261207/verifica.py"
    pinned(sampler,"a3b52c9444632153316357128fdeee10e6cc88bd683939432ea90f5b2e192e9d")
    sample=runpy.run_path(str(sampler))["sampler"](root,[])
    products=report["products"]
    files=[folder/products[role]["name"] for role in ("sciimg","mskimg")]
    for role, file in zip(("sciimg","mskimg"),files,strict=True):
        pinned(file,products[role]["sha256"])
    baseline=geometry["result"]["possible"]["1"]["baseline"]["shassaPixels"]
    pixels=geometry["result"]["targetCoordinates"]["0+1"]
    dx,dy=report["nativeOffset"]
    counts=[len(c["candidateSamples"]) for p in pixels for c in p["candidateCells"]]
    coords=np.concatenate([c["candidateSamples"] for p in pixels for c in p["candidateCells"]],axis=0)
    with fits.open(files[0],memmap=False) as ff, fits.open(files[1],memmap=False) as mf:
        image=ff[0].data
        dq=mf[0].data[dy:dy+image.shape[0],dx:dx+image.shape[1]]
        wcs=WCS(ff[0].header).celestial
        scale=float(np.sqrt(np.prod(proj_plane_pixel_scales(wcs))))*3600
        x,y=wcs.world_to_pixel(SkyCoord(coords[:,0],coords[:,1],unit="deg"))
        finite=np.isfinite(x)&np.isfinite(y)
        u=np.rint(np.where(finite,x,0)).astype(int)
        v=np.rint(np.where(finite,y,0)).astype(int)
        inside=finite&(u>=0)&(u<image.shape[1])&(v>=0)&(v<image.shape[0])
        sigma=report["fwhmEquivalentArcsec"][1]/2.3548200450309493/scale
        values=sample(np,image,dq,u,v,inside,scale,sigma)
    observed=iter(np.split(np.isfinite(values),np.cumsum(counts)[:-1]))
    rows=[]
    for p in pixels:
        cells=[]
        for c in p["candidateCells"]:
            bits=next(observed)
            cells.append(dict(required=c["minAdditionalSamples"],usable=int(bits.sum()),
                              total=len(bits),cellCenter=c["center"]))
        rows.append(dict(pixel=p["shassaPixel"],cells=cells,gained=any(c["usable"]>=c["required"] for c in cells)))
    gained=sum(r["gained"] for r in rows)
    return dict(ref=report["ref"],baselineShassaPixels=baseline,targetPixels=len(pixels),pixels=rows,
                addedShassaPixels=gained,extendedShassaPixels=baseline+gained,
                meetsFrozenThreshold=baseline+gained>=250,photometricComparisonRun=False)


if __name__=="__main__":
    print(json.dumps(main(*(Path(arg) for arg in sys.argv[1:])),indent=2,sort_keys=True))