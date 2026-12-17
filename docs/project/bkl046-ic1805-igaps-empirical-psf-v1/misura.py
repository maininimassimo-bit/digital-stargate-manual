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
    return "ACCEPTED",dict(gaia=gaia,aligned=aligned,net=float(net),sigma2=sigma2,centroidOffset=shift)


def match(image, variance):
    if variance<=1e-9:
        return image
    radius=int(np.ceil(4*np.sqrt(variance)))
    x=np.arange(-radius,radius+1)
    kernel=np.exp(-x*x/(2*variance))
    kernel/=kernel.sum()
    smooth=np.apply_along_axis(lambda row:np.convolve(row,kernel,mode="same"),0,image)
    return np.apply_along_axis(lambda row:np.convolve(row,kernel,mode="same"),1,smooth)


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
    base,source,upstream,catalog=map(Path,sys.argv[1:])
    paths=dict(catalog=catalog,frames=source/"acquisizione.json",maps=upstream/"acquisizione-confmap.json")
    for k,path in paths.items():
        if digest(path)!=INPUTS[k]:
            raise ValueError(f"Input differs: {k}")
    protocol=dict(schema="BKL046_IC1805_IGAPS_EMPIRICAL_PSF_TRANSFER_V1",
        axes=["FILTER_COLOR/3","PSF_PIXEL/3"], fields=FIELDS, bands=BANDS, inputs=INPUTS,
        confidenceMinimum=80, saturationLimitFraction=.8, magnitudeRange=[13,18],
        isolationArcsec=10, apertureRadius=12, backgroundAnnulus=[18,25], maxCentroidShift=1.5,
        momentRadius=7, gaussianMatch="Median circular second-moment variance of even Gaia ID hash stars, in each visit or in each CCD with >=12 train triplets. Convolve both bands to the larger variance.",
        comparison="Matched 12-pixel aperture integral for each target star to isolate shape effects. Same odd-hash target IDs in Gaia-center, measured recentering, and Gaussian variants.",
        equalBlurControl="Apply the same Gaussian variance difference to both profiles to test the effect of smoothing without differential PSF matching.",
        scope="Empirical profiles in archived images. Centering and target stellar normalization are controls, not an operational flux correction. No PSF model validated for production.")
    save(base/"protocollo-finale.json",protocol)
    rows=json.loads(paths["frames"].read_bytes())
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
                path=source/row["file"]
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
    summaries=[]
    for field in FIELDS:
        images={b:accepted[field,b] for b in BANDS}
        common=sorted(set.intersection(*(set(v) for v in images.values())))
        common=[s for s in common if len({images[b][s]["ccd"] for b in BANDS})==1]
        training=[s for s in common if is_training[s]]
        held=[s for s in common if not is_training[s]]
        if min(len(training),len(held))<20:
            raise ValueError("Insufficient image-profile validation support")
        def variances(stars):
            return {b:float(np.median([images[b][s]["sigma2"] for s in stars])) for b in BANDS}
        global_v=variances(training)
        per_ccd={}
        for ccd in (1,2,3,4):
            local=[s for s in training if images["halpha"][s]["ccd"]==ccd]
            if len(local)>=12:
                per_ccd[ccd]=variances(local)
        for band in ("r_i","i"):
            performance=defaultdict(list)
            local_count=0
            for star in held:
                h,r=images["halpha"][star],images[band][star]
                performance["gaiaCentered"].append(endpoints(h["gaia"],r["gaia"]))
                performance["measuredRecenter"].append(endpoints(h["aligned"],r["aligned"]))
                equal_blur=abs(global_v["halpha"]-global_v[band])
                performance["equalGaussianControl"].append(endpoints(match(h["aligned"],equal_blur),
                                                                      match(r["aligned"],equal_blur)))
                for label,v in (("globalGaussian",global_v),("ccdGaussian",per_ccd.get(h["ccd"],global_v))):
                    t=max(v["halpha"],v[band])
                    performance[label].append(endpoints(match(h["aligned"],t-v["halpha"]),
                                                        match(r["aligned"],t-v[band])))
                local_count+=h["ccd"] in per_ccd
            summary={name:{key:np.quantile(
                [abs(row[key]) for row in values],[.5,.9]).tolist()
                for key in ("halfL1","coreSigned","wingAbsolute")} for name,values in performance.items()}
            paired={method:float(np.mean([a["halfL1"]<b["halfL1"] for a,b in zip(
                performance[method],performance["measuredRecenter"],strict=True)]))
                for method in ("globalGaussian","ccdGaussian","equalGaussianControl")}
            summaries.append(dict(field=field,comparedBand=band,train=len(training),heldout=len(held),
                heldoutWithLocalKernel=local_count,trainingMomentSigmaPx={b:np.sqrt(v) for b,v in global_v.items()},
                heldoutMomentSigmaPx={b:np.sqrt(v) for b,v in variances(held).items()},
                heldoutCentroidOffsetP90Px={b:float(np.quantile([images[b][s]["centroidOffset"] for s in held],.9))
                                           for b in BANDS},
                perCcdTrainingVariance=per_ccd,absoluteMetricsP50P90=summary,improvedHalfL1Fraction=paired))
    report=dict(schema=protocol["schema"],protocolSha256=digest(base/"protocollo-finale.json"),
                perFrameSelection=counts,results=summaries,scienceClosures=0,nativeExecutions=0)
    save(base/"riscontro-verificato.json",report)
    print(json.dumps(summaries))


if __name__=="__main__":
    main()
