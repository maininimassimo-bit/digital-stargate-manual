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


def main():
    base,upstream,catalog=map(Path,sys.argv[1:])
    if digest(catalog)!=INPUTS["catalog"] or digest(upstream/"acquisizione-confmap.json")!=INPUTS["maps"]:
        raise ValueError("Unexpected calibration source")
    associa=json.loads((base/"riscontro-associazioni.json").read_bytes())
    raw=(base/"candidati-gaia.json").read_bytes()
    if sha256(raw).hexdigest()!=associa["candidateHash"]:
        raise ValueError("Association input differs")
    candidates=json.loads(raw)["pairs"]
    references={r["candidate"]:r for r in associa["accepted"]}
    rows=json.loads((base/"acquisizione-r.json").read_bytes())
    maps=json.loads((upstream/"acquisizione-confmap.json").read_bytes())
    policy=dict(schema="BKL046_IC1805_REAL_PAIR_R_TRANSFER_V1",
        axes=["SATURATION_BLEND/2","PSF_PIXEL/4"],minIsolatedTrainingStars=12,confidenceMinimum=80,
        offsetsPixels=np.linspace(-1.5,1.5,13).tolist(),fitModels=["offset","plane"],
        reference="PS1 observations independent of these INT frames, with shared PS1 calibration lineage for IGAPS. Compare within-frame r-component flux ratios only.",
        holdout="No Gaia candidate pair component may contribute to the stellar PSF estimate.",
        acceptance="Compare numerical 5 percent test without treating formal reference errors as combined uncertainty.",
        associationSha256=digest(base/"riscontro-associazioni.json"),
        rFramesSha256=digest(base/"acquisizione-r.json"))
    save(base/"protocollo.json",policy)
    with catalog.open(newline="",encoding="utf-8-sig") as stream:
        stars=list(csv.DictReader(stream))
    def nums(key):
        return np.array([float(r[key]) if r[key] else np.nan for r in stars])
    ids=[r["source_id"] for r in stars]
    ra,dec,mag,pmra,pmdec,ref=map(nums,("ra","dec","phot_g_mean_mag","pmra","pmdec","ref_epoch"))
    xyz=SkyCoord(ra,dec,unit="deg").cartesian.xyz.value.T
    blocked={star["sourceId"] for pair in candidates for star in pair["stars"]}
    use=(mag>=13)&(mag<=18)&np.isfinite(pmra+pmdec+ref)&np.array([key not in blocked for key in ids])
    eligible=[]
    for chunk in np.array_split(np.flatnonzero(use),20):
        eligible.extend(chunk[(xyz[chunk]@xyz.T>np.cos(np.deg2rad(10/3600))).sum(axis=1)==1])
    train=np.asarray(eligible,dtype=int)
    records=[]
    for row in rows:
        image=base/row["file"]
        conf_path=upstream/"confmap"/maps[row["confmap"]]["file"]
        if digest(image)!=row["sha256"] or digest(conf_path)!=maps[row["confmap"]]["sha256"]:
            raise ValueError("Raw frame or confidence map changed")
        with fits.open(image,memmap=False) as data_hdus,fits.open(conf_path,memmap=False) as conf:
            frame=data_hdus[1]
            h,data=frame.header,frame.data
            quality_hdu=conf[row["ccd"]]
            quality=quality_hdu.data
            if (h["RUN"]!=row["run"] or h["IMAGEID"]!=row["ccd"] or h["CCDNAME"]!=quality_hdu.header["CCDNAME"]
                    or data.shape!=quality.shape or h["WFFBAND"].strip().lower()!="r"):
                raise ValueError("Frame identity differs")
            yr=Time(h["MJD-OBS"],format="mjd").jyear
            wcs=WCS(h,naxis=2)
            dt=yr-ref[train]
            c=SkyCoord(ra[train]+pmra[train]*dt/(3.6e6*np.cos(np.deg2rad(dec[train]))),
                       dec[train]+pmdec[train]*dt/3.6e6,unit="deg")
            psfs=[]
            for x,y in zip(*wcs.world_to_pixel(c),strict=True):
                status,profile=extract(data,quality,x,y,h["SATURATE"])
                if profile is not None:
                    psfs.append(profile["aligned"]/profile["net"])
            template=np.median(psfs,axis=0) if len(psfs)>=policy["minIsolatedTrainingStars"] else None
            if template is not None:
                template/=template[R2<=12**2].sum()
                template=np.pad(template,4)
            for key,ref_value in references.items():
                entry=dict(candidate=key,frame=image.name,field=row["field"],localPsfStars=len(psfs),state="OUTSIDE_FRAME")
                records.append(entry)
                pair=candidates[key]["stars"]
                ra0=[s["ra"]+s["pmra"]*(yr-s["epoch"])/(3.6e6*np.cos(np.deg2rad(s["dec"]))) for s in pair]
                dec0=[s["dec"]+s["pmdec"]*(yr-s["epoch"])/3.6e6 for s in pair]
                x,y=wcs.world_to_pixel(SkyCoord(ra0,dec0,unit="deg"))
                entry["bothWcsCentersOnFrame"] = bool(np.isfinite(x+y).all() and
                    (x>=0).all() and (y>=0).all() and (x<data.shape[1]).all() and (y<data.shape[0]).all())
                if not entry["bothWcsCentersOnFrame"]:
                    continue
                if (x<16).any() or (y<16).any() or (x>=data.shape[1]-16).any() or (y>=data.shape[0]-16).any():
                    entry["state"]="FRAME_EDGE"
                    continue
                if template is None:
                    entry["state"]="INSUFFICIENT_LOCAL_PSF"
                    continue
                cx,cy=int(round(x.mean())),int(round(y.mean()))
                dy,dx=np.meshgrid(np.arange(-15,16),np.arange(-15,16),indexing="ij")
                px,py=cx+dx,cy+dy
                footprint=np.minimum((px-x[0])**2+(py-y[0])**2,(px-x[1])**2+(py-y[1])**2)<=11**2
                samples=data[py[footprint],px[footprint]].astype(float)
                good=(quality[py[footprint],px[footprint]]>=80)&np.isfinite(samples)&(samples<.8*h["SATURATE"])
                if good.mean()<.95:
                    entry["state"]="DETECTOR_QUALITY_OR_SATURATION"
                    continue
                xx,yy=px[footprint][good],py[footprint][good]
                measured=samples[good]
                entry.update(state="SCORED",fits={},separationPixels=float(np.hypot(np.diff(x)[0],np.diff(y)[0])),
                             referenceRatio=ref_value["rFluxRatio"],referenceFormalError=ref_value["formalFractionalRatioError"])
                for model in policy["fitModels"]:
                    nuisance=[np.ones(len(xx))]
                    if model=="plane":
                        nuisance.extend([(xx-cx)/15,(yy-cy)/15])
                    best=None
                    for a in policy["offsetsPixels"]:
                        for b in policy["offsetsPixels"]:
                            profiles=[interpolate(template,24+xx-xi-a,24+yy-yi-b) for xi,yi in zip(x,y,strict=True)]
                            design=np.column_stack(profiles+nuisance)
                            coef,_,rank,_=np.linalg.lstsq(design,measured,rcond=None)
                            if rank!=design.shape[1] or min(coef[:2])<=0:
                                continue
                            residual=float(np.linalg.norm(measured-design@coef))
                            if best is None or residual<best[0]:
                                best=(residual,coef,a,b)
                    if best is None:
                        entry["fits"][model]=dict(state="NONPOSITIVE_OR_SINGULAR")
                        continue
                    _,coef,a,b=best
                    ratio=float(coef[1]/coef[0])
                    err=abs(ratio/ref_value["rFluxRatio"]-1)
                    entry["fits"][model]=dict(state="SCORED",ratio=ratio,
                        absoluteFractionalDifference=float(err),withinFivePercent=bool(err<=.05),
                        commonOffsetPixels=[a,b],offsetAtGridBoundary=bool(max(abs(a),abs(b))==1.5))
    report=dict(schema=policy["schema"],protocolSha256=digest(base/"protocollo.json"),records=records,
                referencePairs=len(references),scienceClosures=0,nativeExecutions=0)
    save(base/"riscontro.json",report)
    print(json.dumps([r for r in records if r["state"]!="OUTSIDE_FRAME"]))


if __name__=="__main__":
    main()

