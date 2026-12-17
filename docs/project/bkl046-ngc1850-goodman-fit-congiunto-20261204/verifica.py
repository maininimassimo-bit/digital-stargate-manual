"""Deblend the NGC 1850 pair with independently constructed field PSFs and inject comparison pairs."""
from hashlib import sha256
import json
from pathlib import Path
import sys

root,work,runtime,scipy,output=map(Path,sys.argv[1:])
source=root/"BKL046-NGC1850-Goodman-PSF-20261204"/"verifica.py"
source_pin="5d0984ab6899f1d23c8477e4e30e71d138742d5416d15126c8044ae0705eefec"
raw=source.read_bytes()
if sha256(raw).hexdigest()!=source_pin:
    raise ValueError("Pinned PSF reader changed")
prefix=raw.decode().split("\nall_record={}",1)[0].replace(
    "root,work,runtime,scipy,output=map(Path,sys.argv[1:])", "root,work,runtime,scipy,output=paths",1)
ns={"paths":(root,work,runtime,scipy,output)}
exec(compile(prefix,str(source),"exec"),ns)
np=ns["np"]
from scipy.ndimage import map_coordinates
estimate,predict,quant=(ns[k] for k in ("estimate","predict","quant"))
frames,exposures,bias,flats=(ns[k] for k in ("frames","exposures","bias","flats"))
ids,mag,indices=ns["ids"],ns["mag"],ns["indices"]
lookup=ns["cKDTree"]

side=12
ky,kx=np.mgrid[-side:side+1,-side:side+1]
radius=np.hypot(kx,ky)
taper=np.clip((11-radius)/2,0,1)
sky_mask=(radius>=9)&(radius<=11)
fit_radius=5.
aperture_signal_radius=6.
ratio_true=.145
modes=("affine","quadratic")

def normalized_stamp(image,center):
    x,y=center
    z=map_coordinates(image,[ky+y,kx+x],order=1,mode="constant",cval=np.nan)
    if not np.isfinite(z).all():
        return None
    xy=np.column_stack((np.ones(int(sky_mask.sum())),kx[sky_mask],ky[sky_mask]))
    a,b,c=np.linalg.lstsq(xy,z[sky_mask],rcond=None)[0]
    z=z-(a+b*kx+c*ky)
    flux=float(np.sum(z[radius<=aperture_signal_radius]))
    if flux<=0:
        return None
    return z/flux

def template(stars):
    raw=np.median([star["stamp"] for star in stars],axis=0)
    # Force nonnegative intensity only after combining the signed background-subtracted samples.
    psf=np.maximum(raw,0)*taper
    norm=float(np.sum(psf))
    if norm<=0: raise ValueError("Empty PSF")
    return psf/norm

def columns(positions,x,y,psf):
    return [map_coordinates(psf,[y-p[1]+side,x-p[0]+side],order=1,mode="constant",cval=0) for p in positions]

def window(points,image,catalog):
    center=np.mean(points,axis=0)
    x0,y0=np.rint(center).astype(int)
    y,x=np.mgrid[y0-12:y0+13,x0-15:x0+16]
    if min(x.min(),y.min())<20 or max(x.max(),y.max())>=image.shape[0]-20:
        raise ValueError("Window not local")
    grid=np.stack((x,y),axis=-1)
    target_dist=np.min(np.linalg.norm(grid[:,:,None,:]-points[None,None,:,:],axis=3),axis=2)
    candidate=np.min(np.linalg.norm(catalog[:,None,:]-points[None,:,:],axis=2),axis=1)
    nearby=np.linalg.norm(catalog-center,axis=1)<17
    # Close unresolved Gaia detections would make the model underdetermined.
    unresolved=(candidate>.85)&(candidate<2.2)
    if np.any(unresolved):
        raise ValueError("Unresolved Gaia neighbor")
    neighbors=catalog[(candidate>=2.2)&nearby]
    valid=np.isfinite(image[y,x])
    if not np.all(valid[target_dist<fit_radius]):
        raise ValueError("Pair flux crosses invalid pixels")
    keep=valid&(target_dist<10)
    return y,x,keep,neighbors

def fit(data,psf,points,window,mode):
    y,x,keep,neighbors=window
    yy,xx=y[keep],x[keep]
    px=(xx-np.mean(xx))/12.
    py=(yy-np.mean(yy))/12.
    sky=[np.ones(px.shape),px,py]
    if mode=="quadratic":
        sky.extend((px**2,py**2,px*py))
    stars=columns(np.vstack((points,neighbors)),xx,yy,psf)
    A=np.column_stack(stars+sky)
    active=np.linalg.norm(A,axis=0)>1e-8
    if not active[:2].all():
        raise ValueError("Pair column missing")
    scale=np.linalg.norm(A[:,active],axis=0)
    design=A[:,active]/scale
    values=data[keep]
    beta=np.linalg.lstsq(design,values,rcond=None)[0]
    for _ in range(3):
        error=values-design@beta
        spread=max(1.,1.4826*np.median(abs(error-np.median(error))))
        weight=1/np.sqrt(1+(error/(3*spread))**2)
        beta=np.linalg.lstsq(design*weight[:,None],values*weight,rcond=None)[0]
    values=beta/scale
    if np.linalg.cond(design)>2e4:
        raise ValueError("Ill-conditioned pair fit")
    return values[:2]

def region_positions(points):
    center=np.mean(points,axis=0)
    for distance in (18,25,33,45,57):
        for angle in np.linspace(0,2*np.pi,20,endpoint=False):
            offset=distance*np.array([np.cos(angle),np.sin(angle)])
            yield distance,points+offset

records=[]
for number,(band,original,header) in exposures.items():
    flat=flats[band]
    image=np.divide(original-bias,flat,out=np.full_like(original,np.nan),where=flat>.35)
    frame=frames[number]
    points=np.asarray(frame["astrometry"]["targetPixels"])
    reference=predict(frame,np.flatnonzero(mag<18.9))
    reference_tree=lookup(reference)
    stars=[]
    for i,loc in zip(indices,predict(frame,indices),strict=True):
        fit_psf=estimate(image,original,loc)
        if fit_psf is None:
            continue
        stamp=normalized_stamp(image,fit_psf["center"])
        if stamp is not None:
            stars.append(dict(holdout=ids[i]%3==0,loc=fit_psf["center"],stamp=stamp))
    train=[r for r in stars if not r["holdout"]]
    hold=[r for r in stars if r["holdout"]]
    if len(train)<30 or len(hold)<15: raise ValueError("Insufficient independent PSF samples")
    local=sorted(train,key=lambda r:np.linalg.norm(r["loc"]-np.mean(points,axis=0)))[:30]
    test_psf=template(hold)
    versions={"field":template(train),"closest30":template(local)}
    actual=[]
    region=window(points,image,reference)
    y,x,keep,_=region
    patch=image[y,x]
    for method,psf in versions.items():
        for mode in modes:
            actual_flux=fit(patch,psf,points,region,mode)
            if np.min(actual_flux)<=0: raise ValueError("Nonpositive physical fit")
            observed=float(actual_flux[0]/actual_flux[1])
            recovered=[]
            rejected=0
            radii=set()
            for distance,positions in region_positions(points):
                if np.min(reference_tree.query(positions)[0])<3.1:
                    continue
                try:
                    region_i=window(positions,image,np.vstack((reference,points)))
                except ValueError:
                    continue
                yi,xi,keep_i,_=region_i
                sample=image[yi,xi]
                a,b=columns(positions,xi,yi,test_psf)
                injected=sample+actual_flux[1]*(ratio_true*a+b)
                try:
                    result=fit(injected,psf,positions,region_i,mode)
                except ValueError:
                    rejected+=1
                    continue
                if result[1]<=0 or result[0]<=0:
                    rejected+=1
                else:
                    recovered.append(float(result[0]/result[1]/ratio_true))
                    radii.add(distance)
            if len(recovered)<15 or len(radii)<3: raise ValueError("Inadequate injection coverage")
            measured=quant(recovered)
            corrected=[float(observed/measured[2]),float(observed/measured[0])]
            actual.append(dict(psf=method,background=mode,ratio=observed,actualAdu=actual_flux.tolist(),
                               injectionsRecovered=len(recovered),injectionsRejected=rejected,
                               testedRadiiPixels=sorted(radii),injectionRecoveryQ05MedianQ95=measured,
                               biasSensitivity=corrected))
    records.append(dict(exposure=number,filter=band,psfTrain=len(train),independentInjectionPsf=len(hold),results=actual))

comparison=[]
for band in ("SII.6734/48","red continuum"):
    for method in ("field","closest30"):
        for mode in modes:
            values=[]
            sensitivity=[]
            for a in records:
                if a["filter"]!="Ha.6572/25":continue
                for b in records:
                    if b["filter"]!=band:continue
                    p=next(x for x in a["results"] if (x["psf"],x["background"])==(method,mode))
                    q=next(x for x in b["results"] if (x["psf"],x["background"])==(method,mode))
                    values.append(p["ratio"]/q["ratio"])
                    sensitivity.extend((p["biasSensitivity"][0]/q["biasSensitivity"][1],
                                        p["biasSensitivity"][1]/q["biasSensitivity"][0]))
            comparison.append(dict(comparison=band,psf=method,background=mode,
                measured=[min(values),max(values)],biasSensitivity=[min(sensitivity),max(sensitivity)]))
out=dict(schema="BKL046_NGC1850_GOODMAN_JOINT_PSF_V1",sourceSha256=source_pin,injectedRatio=ratio_true,
         scope="No artificial noise added. The observed empty-field residual after injecting independent PSFs is kept.",
         frameRecords=records,doubleRatios=comparison,independentSpectrumVerified=False,
         nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as f:
    f.write(json.dumps(out,indent=2,sort_keys=True,allow_nan=False)+"\n")


