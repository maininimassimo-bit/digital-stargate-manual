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


def shift(image,dx,dy):
    height,width=image.shape
    shifted=np.zeros_like(image)
    shifted[max(dy,0):height+min(dy,0),max(dx,0):width+min(dx,0)]=image[
        max(-dy,0):height+min(-dy,0),max(-dx,0):width+min(-dx,0)]
    return shifted


def normalize(image):
    total=image[R2<=12**2].sum()
    if total<=0:
        raise ValueError("Nonpositive profile total")
    return image/total


def main():
    base,source,targets,upstream,catalog, prior=map(Path,sys.argv[1:])
    paths=dict(catalog=catalog,frames=source/"acquisizione.json",maps=upstream/"acquisizione-confmap.json")
    for k,path in paths.items():
        if digest(path)!=INPUTS[k]:
            raise ValueError(f"Input differs: {k}")
    target_pin="d2d13578812ca6d6d629b2380dfd24a770e934d5169d08cf8fea841fe796f865"
    target_list=targets/"acquisizione.json"
    if digest(target_list)!=target_pin:
        raise ValueError("Target frame receipt differs")
    previous_pin="8cd1396c5269361b232332b7d30f1278784e9ac5310eb6a23132a7faf953e333"
    if digest(prior)!=previous_pin:
        raise ValueError("Empirical profile evidence differs")
    previous=json.loads(prior.read_bytes())
    geometry=[(2,0),(0,2),(2,2),(3,0),(0,3),(3,3),(5,0),(0,5),(5,5),(8,0),(0,8)]
    ratios=(.25,.5,1.)
    colors=(.8,1.35,2.)
    methods=("bandSpecificNative","sharedBeforeMatching","sharedCircularLocal",
             "sharedEllipticalLocal","sharedEllipticalTransferred","localTemplateTransferredKernel")
    protocol=dict(schema="BKL046_IC1805_IGAPS_EMPIRICAL_BLEND_V1",
        axes=["FILTER_COLOR/3","PSF_PIXEL/4","SATURATION_BLEND/2"],
        trainingFields=FIELDS,targetFields=TARGETS,bands=["halpha","r_i"],
        trainingInputs=INPUTS,targetFrameReceipt=target_pin,priorReportSha256=previous_pin,
        truth="Superpose distinct odd Gaia-ID empirical stamps after independent unit aperture normalization, then scale known source amplitudes. Stamp noise and background subtraction are inherited; source positions provided to fit. No clipping or new photon noise.",
        pairRule="Disjoint pairs within each visit sorted by hash of Gaia source ID; identities used for templates are all even-hash IDs.",
        aperturePx=12,shiftsPx=geometry,nearbyRFluxRatios=ratios,neighborHaToR=colors,
        primaryHaToR=1.35,methods=methods,
        fit="Linear amplitudes for both known positions and sky intercept. Templates are medians of even-hash normalized profiles. Shared template is the mean of the two band templates after the method's smoothing.",
        scope="Synthetic overlap built from measured profiles. Deterministic bias sensitivity only. No true blended flux or unresolved astrometry inferred.")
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

    trials=[]
    evidence=[]
    for field in TARGETS:
        target=by_field[field]
        ref=by_field["0834o_"+field.split("_",1)[1]]
        reference=next(r for r in previous["comparisons"] if r["target"]==field and r["band"]=="r_i")
        if len(target["held"])!=reference["heldout"] or len(target["train"])!=reference["localTraining"]:
            raise ValueError("Empirical star inventory differs")
        if set(ref["train"]) & set(target["held"]):
            raise ValueError("Gaia target leakage")
        held=sorted(target["held"],key=lambda s:sha256(ids[s].encode()).digest())
        pairs=list(zip(held[::2],held[1::2]))
        evidence.append(dict(field=field,heldout=len(held),disjointPairs=len(pairs),
            training=len(target["train"]),sourceTraining=len(ref["train"])))
        selected=("halpha","r_i")
        def make_templates(training):
            return [normalize(np.median([normalize(training["images"][band][s]["aligned"])
                                         for s in training["train"]],axis=0)) for band in selected]
        local_templates=make_templates(target)
        ref_templates=make_templates(ref)
        c=target["moments"]
        local_k,_=kernels(c["halpha"],c["r_i"])
        c=ref["moments"]
        ref_k,_=kernels(c["halpha"],c["r_i"])
        variants={
           "bandSpecificNative":(None,local_templates,False),
           "sharedBeforeMatching":(None,local_templates,True),
           "sharedCircularLocal":(local_k["circular"],local_templates,True),
           "sharedEllipticalLocal":(local_k["elliptical"],local_templates,True),
           "sharedEllipticalTransferred":(ref_k["elliptical"],ref_templates,True),
           "localTemplateTransferredKernel":(ref_k["elliptical"],local_templates,True)}
        for method,(weights,templates,shared) in variants.items():
            if weights is not None:
                templates=[blur(im,k) for im,k in zip(templates,weights,strict=True)]
            if shared:
                mean=np.mean(templates,axis=0)
                templates=[mean,mean]
            profiles={}
            for star in {s for pair in pairs for s in pair}:
                stamps=[normalize(target["images"][band][star]["aligned"]) for band in selected]
                profiles[star]=stamps if weights is None else [blur(im,k) for im,k in zip(stamps,weights,strict=True)]
            for dx,dy in geometry:
                common=(R2<=12**2)|((XX-dx)**2+(YY-dy)**2<=12**2)
                design=[np.column_stack((template[common],shift(template,dx,dy)[common],np.ones(common.sum())))
                        for template in templates]
                cond=max(float(np.linalg.cond(m)) for m in design)
                fit=np.array([np.linalg.pinv(m)[:2] for m in design])
                for n,(a,b) in enumerate(pairs):
                    first=np.array([im[common] for im in profiles[a]])
                    second=np.array([shift(im,dx,dy)[common] for im in profiles[b]])
                    for ratio in ratios:
                        for color in colors:
                            flux=np.array([[1.35,color*ratio],[1.,ratio]])
                            expected=flux[:,0,None]*first+flux[:,1,None]*second
                            inferred=np.einsum("bij,bj->bi",fit,expected)
                            error=np.abs(inferred/flux-1)
                            feasible=bool(np.all(inferred>0))
                            color_error=np.abs((inferred[0]/inferred[1])/(flux[0]/flux[1])-1) if feasible else None
                            trials.append(dict(field=field,method=method,pair=n,dx=dx,dy=dy,
                                rRatio=ratio,neighborColor=color,designCondition=cond,feasible=feasible,
                                maxFluxError=float(error.max()),
                                maxColorError=float(color_error.max()) if feasible else None,
                                passes=bool(feasible and error.max()<=.05 and color_error.max()<=.05)))
    summary={}
    for method in methods:
        summary[method]={}
        for field in TARGETS:
            group=[r for r in trials if r["field"]==field and r["method"]==method]
            close=[r for r in group if r["dx"]**2+r["dy"]**2<=9]
            def summarize(records):
                colors_valid=[r["maxColorError"] for r in records if r["feasible"]]
                return dict(count=len(records),passJoint=sum(r["passes"] for r in records),
                    nonpositive=sum(not r["feasible"] for r in records),
                    fluxP50P90=np.quantile([r["maxFluxError"] for r in records],[.5,.9]).tolist(),
                    colorP50P90=np.quantile(colors_valid,[.5,.9]).tolist() if colors_valid else None)
            summary[method][field]=dict(all=summarize(group),upTo3px=summarize(close))
    report=dict(schema=protocol["schema"],protocolSha256=digest(base/"protocollo-finale.json"),
                cohorts=evidence,selectionByFrame=counts,summary=summary,
                trials=trials,nativeExecutions=0,scienceClosures=0)
    save(base/"riscontro-completo.json",report)
    overall={}
    for method in methods:
        group=[r for r in trials if r["method"]==method]
        bands=[("all",group),("upTo3px",[r for r in group if r["dx"]**2+r["dy"]**2<=9]),
               ("8px",[r for r in group if r["dx"]**2+r["dy"]**2==64])]
        overall[method]={name:dict(cases=len(records),passes=sum(r["passes"] for r in records),
            nonpositive=sum(not r["feasible"] for r in records),
            medianWorstFluxError=float(np.median([r["maxFluxError"] for r in records])))
            for name,records in bands}
    compact={key: value for key,value in report.items() if key!="trials"}
    compact.update(overall=overall,fullReportSha256=digest(base/"riscontro-completo.json"),
                   scoredMethodCases=len(trials))
    save(base/"riepilogo.json",compact)
    print(json.dumps(overall))


if __name__=="__main__":
    main()

