import csv
from collections import defaultdict
from hashlib import file_digest, sha256
from itertools import groupby
import json
from pathlib import Path
import sys

sys.path.insert(0,sys.argv.pop(1))
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS

INPUTS = {
    "catalog": "d2976d0ce4e7801258ba4d5b878f964e08a09e08ca307883dc10391a46b9f8ad",
    "frames": "9f2f44db691c31316754735e2036c85250802210b9dd819a4c51afd68fa63b54",
    "maps": "94999d60422202ab0be2c9399744254c82171afbe84a65726a6177a0da66bf48",
}
FIELDS = ("0834o_nov2003","0834o_nov2013")
TARGETS = ("0834_nov2003","0834_nov2013","0842o_nov2003","0842o_nov2013")
BANDS = ("halpha","r_i","i")
YY,XX = np.meshgrid(np.arange(-20,21),np.arange(-20,21),indexing="ij")
R2 = YY**2 + XX**2


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def save(path,value):
    data=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as out:
            out.write(data)


def interpolate(data,x,y):
    x0,y0=np.floor(x).astype(int),np.floor(y).astype(int)
    dx,dy=x-x0,y-y0
    top=data[y0,x0]*(1-dx)+data[y0,x0+1]*dx
    bottom=data[y0+1,x0]*(1-dx)+data[y0+1,x0+1]*dx
    return top*(1-dy)+bottom*dy


def extract(data, confidence, x, y, saturation):
    if not (31<=x<data.shape[1]-31 and 31<=y<data.shape[0]-31):
        return "EDGE",None
    cx,cy=round(x),round(y)
    patch=data[cy-30:cy+31,cx-30:cx+31].astype(float)
    quality=confidence[cy-30:cy+31,cx-30:cx+31]
    t=np.arange(-30,31)
    py,px=np.meshgrid(t,t,indexing="ij")
    dx,dy=px+cx-x,py+cy-y
    radius=dx**2+dy**2
    usable=np.isfinite(patch)&(quality>=80)&(patch<.8*saturation)
    footprint=(np.abs(px)<=23)&(np.abs(py)<=23)
    if not usable[footprint].all():
        return "QUALITY_OR_SATURATION",None
    annulus=(radius>=18**2)&(radius<=25**2)
    back=patch[annulus&usable]
    if len(back)<.9*annulus.sum():
        return "BACKGROUND_SUPPORT",None
    background=np.median(back)
    noise=1.4826*np.median(np.abs(back-background))
    image=patch-background
    active=radius<=5**2
    weight=np.maximum(image[active],0)
    if not np.isfinite(noise) or noise<=0 or weight.sum()<=0:
        return "BACKGROUND_OR_CENTROID",None
    xshift=float(weight@dx[active]/weight.sum())
    yshift=float(weight@dy[active]/weight.sum())
    shift=float(np.hypot(xshift,yshift))
    if shift>1.5:
        return "CENTROID_SHIFT",None
    xcen,ycen=x-cx+30,y-cy+30
    gaia=interpolate(image,xcen+XX,ycen+YY)
    aligned=interpolate(image,xcen+xshift+XX,ycen+yshift+YY)
    net=aligned[R2<=12**2].sum()
    if net < 20*noise*(R2<=12**2).sum()**.5:
        return "LOW_APERTURE_SIGNAL",None
    weights=np.maximum(aligned[R2<=7**2],0)
    if weights.sum()<=0:
        return "INVALID_MOMENT",None
    sigma2=float(weights@R2[R2<=7**2]/(2*weights.sum()))
    if not (.5**2<=sigma2<=4**2):
        return "INVALID_MOMENT",None
    moment_coordinates=np.column_stack((XX[R2<=7**2],YY[R2<=7**2]))
    covariance=(moment_coordinates.T * weights) @ moment_coordinates / weights.sum()
    if np.min(np.linalg.eigvalsh(covariance)) <= .2:
        return "INVALID_COVARIANCE",None
    return "ACCEPTED",dict(gaia=gaia,aligned=aligned,net=float(net),sigma2=sigma2,
                          centroidOffset=shift,covariance=covariance)


def kernel(covariance):
    radius=int(np.ceil(5*np.sqrt(np.linalg.eigvalsh(covariance)[-1])))
    x=np.arange(-radius,radius+1)
    yy,xx=np.meshgrid(x,x,indexing="ij")
    p=np.stack((xx,yy),axis=-1)
    z=np.einsum("...i,ij,...j->...",p,np.linalg.inv(covariance),p)
    result=np.exp(-.5*z)
    result/=result.sum()
    return result,float(np.sum(result*(xx**2+yy**2)))


def blur(image,k):
    shape=tuple(n+m-1 for n,m in zip(image.shape,k.shape,strict=True))
    result=np.fft.irfft2(np.fft.rfft2(image,s=shape)*np.fft.rfft2(k,s=shape),s=shape)
    y,x=np.array(k.shape)//2
    return result[y:y+image.shape[0],x:x+image.shape[1]]


def kernels(a,b):
    goal=max(np.linalg.eigvalsh(a)[-1],np.linalg.eigvalsh(b)[-1])+.5
    circular,elliptical=[],[]
    traces=[]
    for moment in (a,b):
        adjustment=goal*np.eye(2)-moment
        circ,ct=kernel(np.eye(2)*np.trace(adjustment)/2)
        ell,et=kernel(adjustment)
        if abs(ct-et)>.025:
            raise ValueError("Discrete Gaussian trace mismatch")
        circular.append(circ)
        elliptical.append(ell)
        traces.append(dict(circular=ct,elliptical=et))
    return dict(circular=circular,elliptical=elliptical),traces


def endpoints(left,right):
    aperture=R2<=12**2
    a,b=left[aperture],right[aperture]
    if a.sum()<=0 or b.sum()<=0:
        raise ValueError("Matched aperture has nonpositive flux")
    diff=a/a.sum()-b/b.sum()
    return dict(halfL1=float(np.abs(diff).sum()/2),
                coreSigned=float(diff[R2[aperture]<=3**2].sum()),
                wingAbsolute=float(np.abs(diff[R2[aperture]>=7**2]).sum()/2))


def main():
    base,source,targets,upstream,catalog=map(Path,sys.argv[1:])
    paths=dict(catalog=catalog,frames=source/"acquisizione.json",maps=upstream/"acquisizione-confmap.json")
    for k,path in paths.items():
        if digest(path)!=INPUTS[k]:
            raise ValueError(f"Input differs: {k}")
    target_pin="d2d13578812ca6d6d629b2380dfd24a770e934d5169d08cf8fea841fe796f865"
    target_list=targets/"acquisizione.json"
    if digest(target_list)!=target_pin:
        raise ValueError("Target frame receipt differs")
    protocol=dict(schema="BKL046_IC1805_IGAPS_ELLIPTICAL_PSF_TRANSFER_V1",
        axes=["FILTER_COLOR/3","PSF_PIXEL/2","PSF_PIXEL/3"],trainingFields=FIELDS,targetFields=TARGETS,
        bands=BANDS,trainingInputs=INPUTS,targetFrameReceipt=target_pin,
        isolationArcsec=10,magnitudeRange=[13,18], momentRadius=7,endpointAperture=12,
        kernelTarget="Circular covariance with variance equal to max eigenvalue from either band plus 0.5 pixel squared. Circular and elliptical kernels share trace per band.",
        fixedTransfer="Fit each same-year 0834o source only on even Gaia hash IDs; evaluate all four reserved visits on odd IDs.",
        localControl="Fit on even Gaia hash IDs in each target as a separate control; score identical odd IDs.",
        apertureControl="Record the smoothing-induced flux change before per-star shape normalization inside the same 12-pixel aperture.",
        purpose="Compare profile shape under exactly normalized aperture sums, after measured centroid alignment. Keep training and validation inventories separate.")
    save(base/"protocollo-finale.json",protocol)
    rows=[dict(r,root=source) for r in json.loads(paths["frames"].read_bytes())]
    rows.extend(dict(r,root=targets) for r in json.loads(target_list.read_bytes()) if r["field"] in TARGETS)
    if len(rows)!=60:
        raise ValueError("Unexpected PSF frame roster")
    maps=json.loads(paths["maps"].read_bytes())
    with catalog.open(newline="",encoding="utf-8-sig") as stream:
        stars=list(csv.DictReader(stream))
    def nums(key):
        return np.array([float(s[key]) if s[key] else np.nan for s in stars])
    ids=[s["source_id"] for s in stars]
    ra,dec,mag,pmra,pmdec,ref=map(nums,("ra","dec","phot_g_mean_mag","pmra","pmdec","ref_epoch"))
    mask=(mag>=13)&(mag<=18)&np.isfinite(pmra+pmdec+ref)
    xyz=SkyCoord(ra,dec,unit="deg",frame="icrs").cartesian.xyz.value.T
    eligible=np.flatnonzero(mask)
    isolated=[]
    for chunk in np.array_split(eligible,24):
        good=(xyz[chunk]@xyz.T>np.cos(np.deg2rad(10/3600))).sum(axis=1)==1
        isolated.extend(chunk[good])
    index=np.asarray(isolated,dtype=int)
    is_training=np.array([sha256(value.encode()).digest()[0]%2==0 for value in ids])
    accepted=defaultdict(dict)
    counts={}
    for map_id,group in groupby(sorted(rows,key=lambda r:r["confmap"]),key=lambda r:r["confmap"]):
        m=maps[map_id]
        cp=upstream/"confmap"/m["file"]
        if digest(cp)!=m["sha256"]:
            raise ValueError(f"Confidence map differs: {cp}")
        with fits.open(cp,memmap=False) as conf:
            for row in group:
                path=row["root"]/row["file"]
                if digest(path)!=row["sha256"]:
                    raise ValueError(f"Frame differs: {path}")
                with fits.open(path,memmap=False) as hdus:
                    frame=hdus[1]
                    h,data=frame.header,frame.data
                    quality=conf[row["ccd"]]
                    if (h["RUN"]!=row["run"] or h["IMAGEID"]!=row["ccd"] or
                            h["CCDNAME"]!=quality.header["CCDNAME"] or data.shape!=quality.data.shape):
                        raise ValueError(f"Frame identity differs: {path}")
                    dt=Time(h["MJD-OBS"],format="mjd").jyear-ref[index]
                    moved=SkyCoord(ra[index]+pmra[index]*dt/(3.6e6*np.cos(np.deg2rad(dec[index]))),
                                   dec[index]+pmdec[index]*dt/3.6e6,unit="deg",frame="icrs")
                    pixel=np.column_stack(WCS(h,naxis=2).world_to_pixel(moved))
                    reasons=defaultdict(int)
                    out=accepted[(row["field"],row["band"])]
                    for star,(x,y) in zip(index,pixel,strict=True):
                        state,record=extract(data,quality.data,x,y,h["SATURATE"])
                        reasons[state]+=1
                        if record is None:
                            continue
                        if star in out:
                            raise ValueError("Duplicate source across CCDs")
                        out[star]=dict(record,ccd=row["ccd"])
                    counts[path.name]=dict(reasons)
    by_field={}
    for field in (*FIELDS,*TARGETS):
        images={b:accepted[field,b] for b in BANDS}
        common=sorted(set.intersection(*(set(v) for v in images.values())))
        common=[s for s in common if len({images[b][s]["ccd"] for b in BANDS})==1]
        train=[s for s in common if is_training[s]]
        held=[s for s in common if not is_training[s]]
        if min(len(train),len(held))<20:
            raise ValueError(f"Insufficient heldout support: {field}")
        moments={b:np.median([images[b][s]["covariance"] for s in train],axis=0) for b in BANDS}
        by_field[field]=dict(images=images,train=train,held=held,moments=moments)

    comparisons=[]
    for field in TARGETS:
        target=by_field[field]
        fitted="0834o_"+field.split("_",1)[1]
        reference=by_field[fitted]
        held=target["held"]
        if set(reference["train"]) & set(held) or set(target["train"]) & set(held):
            raise ValueError("Source-identity leakage")
        for b in ("r_i","i"):
            controls={}
            traces={}
            for label,row in (("transferred",reference),("local",target)):
                c=row["moments"]
                controls[label],traces[label]=kernels(c["halpha"],c[b])
            outcomes=defaultdict(list)
            aperture_changes=defaultdict(list)
            aperture=R2<=12**2
            for star in held:
                imgs=[target["images"][k][star]["aligned"] for k in ("halpha",b)]
                outcomes["recenterOnly"].append(endpoints(*imgs))
                for label,variants in controls.items():
                    for kind,k in variants.items():
                        category=f"{label}-{kind}"
                        smoothed=[blur(image,weight) for image,weight in zip(imgs,k,strict=True)]
                        outcomes[category].append(endpoints(*smoothed))
                        aperture_changes[category].append([
                            after[aperture].sum()/before[aperture].sum()-1
                            for before,after in zip(imgs,smoothed,strict=True)])
            values={k:{m:np.quantile([abs(r[m]) for r in v],[.5,.9]).tolist()
                       for m in ("halfL1","coreSigned","wingAbsolute")} for k,v in outcomes.items()}
            paired={}
            for label in controls:
                c,e=(outcomes[f"{label}-{mode}"] for mode in ("circular","elliptical"))
                paired[label]=sum(r["halfL1"]<p["halfL1"] for p,r in zip(c,e,strict=True))
            comparisons.append(dict(target=field,fitSource=fitted,band=b,heldout=len(held),
                                    localTraining=len(target["train"]),sourceTraining=len(reference["train"]),
                                    metricsP50P90=values,ellipticalWinsAgainstCircular=paired,
                                    discreteKernelTraces=traces, absoluteApertureChangesP50P90={key:
                                        np.quantile(np.abs(values),[.5,.9],axis=0).tolist()
                                        for key,values in aperture_changes.items()}))
    report=dict(schema=protocol["schema"],protocolSha256=digest(base/"protocollo-finale.json"),
                moments={field:{b:m.tolist() for b,m in row["moments"].items()} for field,row in by_field.items()},
                perFrameSelection=counts,comparisons=comparisons,nativeExecutions=0,scienceClosures=0)
    save(base/"riscontro-verificato.json",report)
    print(json.dumps([dict(target=r["target"],band=r["band"],heldout=r["heldout"],
                           halfL1={k:v["halfL1"][0] for k,v in r["metricsP50P90"].items()})
                      for r in comparisons]))


if __name__=="__main__":
    main()

