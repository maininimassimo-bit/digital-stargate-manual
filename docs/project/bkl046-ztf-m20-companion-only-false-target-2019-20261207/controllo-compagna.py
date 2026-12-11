"""Inject Gaussian point sources at the same sky positions in a frozen M20 sample."""
import csv
import gzip
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys
import warnings

sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
warnings.filterwarnings("ignore", category=FITSFixedWarning)

root, depth, metadata, ps1 = map(Path,sys.argv[1:5])
pins = {
  "depth":"21407fcfa50cfdcb884e33fdde53fc14d6f6261600c6490c51461be83dea1781",
  "metadata":"146d2f31c18730edfb97d3a70c139b6edaaa9704339ba9229c16e88ce9fc6fc1",
  "ps1":"607fd6fda178c9ff7ded33fac9d0d8a23079d6ea43f064964971dd9e19952c53",
}
def pinned(path, expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"{path.name}: wrong bytes")
    return raw

def csv_rows(path,key):
    return list(csv.DictReader(StringIO(pinned(path,pins[key]).decode("utf-8-sig"))))

meta={row["filefracday"]:row for row in csv_rows(metadata,"metadata")}
bright_reference=np.array([(float(r["raMean"]),float(r["decMean"])) for r in csv_rows(ps1,"ps1")
                           if r["rMeanPSFMag"] and 10<float(r["rMeanPSFMag"])<19.5])
pairs=json.loads(pinned(depth,pins["depth"]))["pairs"]
acquisitions={}
for name in ("acquisizione.json","recupero.json","recupero-finale.json","recupero-maschere.json"):
    path=root/name
    if not path.exists():
        continue
    raw=path.read_bytes()
    pins[name]=sha256(raw).hexdigest()
    for entry in json.loads(raw.decode("utf-8-sig")):
        key=entry["ref"],entry["kind"]
        if key in acquisitions and not acquisitions[key].get("unavailable"):
            raise ValueError("Duplicate valid acquisition")
        acquisitions[key]=entry

# Pixel estimator and injection share a unit-integral Gaussian model. FWHM is
# measured separately on each image by the public ZTF pipeline.
extent=4
axis=np.arange(-extent,extent+1)
offsets=(np.arange(4)+.5)/4-.5
magnitude_grid=np.arange(18.5,21.01,.25)
center_ra, center_dec=269.86,-24.78
cosdec=np.cos(np.deg2rad(center_dec))
sky_offsets=np.array([(x,y) for y in range(-252,253,12) for x in range(-252,253,12)])
sky=np.column_stack((center_ra+sky_offsets[:,0]/(3600*cosdec),
                     center_dec+sky_offsets[:,1]/3600))
quiet=np.array([not np.any(((bright_reference[:,0]-ra)*cosdec*3600)**2+
                         ((bright_reference[:,1]-dec)*3600)**2 < 8**2) for ra,dec in sky])

def image_for(ref,kind):
    entry=acquisitions[ref,kind]
    raw=pinned(root/entry["file"],entry["sha256"])
    if raw[:2] == bytes((31,139)):
        raw=gzip.decompress(raw)
    with fits.open(BytesIO(raw)) as hdus:
        hdus.verify("exception")
        data=hdus[0].data.copy()
        hdr=hdus[0].header
        if abs(hdr["OBSJD"]-float(meta[ref]["obsjd"]))>2e-7 or hdr["FIELDID"]!=282:
            raise ValueError(f"{ref} {kind}: timestamp or field mismatch")
        if data.ndim!=2 or not (580<=min(data.shape)<=max(data.shape)<=610):
            raise ValueError(f"{ref} {kind}: incorrect footprint")
    return data,hdr,WCS(hdr).celestial

def stamps(visit):
    ref=visit["ref"]
    image,hdr,wcs=image_for(ref,"sciimg")
    mask,_,mask_wcs=image_for(ref,"mskimg")
    if (hdr["CCDID"],hdr["QID"])!=(8,1) or abs(hdr["MAGZP"]-visit["zpMag"]) > 1e-5:
        raise ValueError(f"{ref}: calibration mismatch")
    xf,yf=wcs.world_to_pixel_values(sky[:,0],sky[:,1])
    mx,my=mask_wcs.world_to_pixel_values(sky[:,0],sky[:,1])
    if max(np.max(abs((xf-mx)-np.rint(xf-mx))),np.max(abs((yf-my)-np.rint(yf-my)))) > .02:
        raise ValueError(f"{ref}: mask pixel grid differs")
    sigma=visit["fwhmPix"]/2.354820045
    valid=np.zeros(len(sky),dtype=bool)
    blank=np.zeros(len(sky))
    templates={}
    for i in np.flatnonzero(quiet):
        x,y=np.rint([xf[i],yf[i]]).astype(int)
        u,v=np.rint([mx[i],my[i]]).astype(int)
        xx,yy=axis+x,axis+y
        mm,nn=axis+u,axis+v
        if min(xx[0],yy[0],mm[0],nn[0])<0 or max(xx[-1]-image.shape[1],yy[-1]-image.shape[0],
                                                    mm[-1]-mask.shape[1],nn[-1]-mask.shape[0])>=0:
            continue
        if np.any(mask[np.ix_(nn,mm)] != 0):
            continue
        stamp=image[np.ix_(yy,xx)].astype(float)
        if not np.all(np.isfinite(stamp)):
            continue
        def integral(delta):
            return np.exp(-.5*((axis[:,None]-delta+offsets)/sigma)**2).mean(axis=1)
        psf=np.outer(integral(yf[i]-y),integral(xf[i]-x))
        psf/=psf.sum()
        centered=psf-psf.mean()
        weights=centered/np.sum(centered**2)
        blank[i]=np.sum(weights*stamp)
        valid[i]=True
        templates[i]=(stamp,psf,weights)
    return blank,valid,templates


MAGNITUDES=(18.5,19.75,20.25,20.5)
RADIUS=1.5
SIGMA_THRESHOLD=5.

def near(points,truth,radius):
    if not len(points):
        return np.zeros(len(truth),dtype=bool)
    return np.any(np.sum((truth[:,None,:]-points[None,:,:])**2,axis=2)<=radius**2,axis=1)

def scan(score,allowed,threshold):
    # This function receives only an image-derived score and an allowed pixel map.
    center=score[1:-1,1:-1]
    peaks=allowed[1:-1,1:-1].copy()&(center>=threshold)
    for dy in (-1,0,1):
        for dx in (-1,0,1):
            if (dx,dy)!=(0,0):
                peaks &= center > score[1+dy:score.shape[0]-1+dy,1+dx:score.shape[1]-1+dx]
    y,x=np.nonzero(peaks)
    return np.column_stack((x+1,y+1))

def prepare(visit, detector):
    ref=visit["ref"]
    image,hdr,wcs=image_for(ref,"sciimg")
    mask,_,mask_wcs=image_for(ref,"mskimg")
    if hdr.comments["GAIN"]!="Gain e-/adu" or hdr["GAIN"]<=0:
        raise ValueError(f"{ref}: gain convention unavailable")
    blank,stamp_ok,templates=stamps(visit)
    xf,yf=wcs.world_to_pixel_values(sky[:,0],sky[:,1])
    mx,my=mask_wcs.world_to_pixel_values(sky[:,0],sky[:,1])
    off=np.rint([np.median(mx-xf),np.median(my-yf)]).astype(int)
    if max(np.max(abs(mx-xf-off[0])),np.max(abs(my-yf-off[1])))>.02:
        raise ValueError(f"{ref}: inconsistent mask alignment")
    x=np.arange(image.shape[1])+off[0]
    y=np.arange(image.shape[0])+off[1]
    dx=np.flatnonzero((x>=0)&(x<mask.shape[1]))
    dy=np.flatnonzero((y>=0)&(y<mask.shape[0]))
    pixel_ok=np.zeros(image.shape,dtype=bool)
    pixel_ok[np.ix_(dy,dx)]=mask[np.ix_(y[dy],x[dx])]==0
    pixel_ok &= np.isfinite(image)
    allowed=np.zeros_like(pixel_ok)
    inner=np.ones((image.shape[0]-2*extent,image.shape[1]-2*extent),dtype=bool)
    for oy in range(2*extent+1):
        for ox in range(2*extent+1):
            inner &= pixel_ok[oy:oy+inner.shape[0],ox:ox+inner.shape[1]]
    allowed[extent:-extent,extent:-extent]=inner
    # Search at integer pixel centers using a zero-sum Gaussian filter.
    sigma=visit["fwhmPix"]/2.354820045
    gaussian=np.exp(-.5*((axis[:,None]+offsets)/sigma)**2).mean(axis=1)
    kernel=np.outer(gaussian,gaussian) if detector=="gaussian" else psf_stamp(visit)[7:16,7:16].copy()
    kernel/=kernel.sum()
    kernel-=kernel.mean()
    kernel/=np.sum(kernel**2)
    fft_shape=tuple(a+2*extent for a in image.shape)
    kernel_fft=np.fft.rfft2(kernel[::-1,::-1],s=fft_shape,axes=(0,1))
    def filtered(values):
        full=np.fft.irfft2(np.fft.rfft2(values,s=fft_shape,axes=(0,1))*kernel_fft,s=fft_shape,axes=(0,1))
        return full[extent:extent+image.shape[0],extent:extent+image.shape[1]]
    search_data=np.where(pixel_ok,image,0.0).astype(np.float64)
    base=filtered(search_data)
    validate_kernel(search_data,kernel,base,allowed)
    med=np.median(base[allowed])
    scale=1.4826*np.median(abs(base[allowed]-med))
    assert scale>0
    threshold=med+SIGMA_THRESHOLD*scale
    blank_peaks=scan(base,allowed,threshold)
    truth=np.column_stack((xf,yf))
    keep=stamp_ok & ~near(blank_peaks,truth,2.0)
    return truth,templates,keep,filtered,base,allowed,threshold,blank_peaks,float(scale),hdr["GAIN"]


PSF_INDEX = "682b63da336622757257545de6a2218e1a7c19d1cfa9fd2eed4f640c3c7256db"
PRIOR = "3fd08e411b659d403a1e85a8a0289911ce6a65577f35f5497101e08b12edfd83"
base_dir=Path(sys.argv[6])
psf_index=base_dir/"acquisizione-psf.json"
psfs={a["ref"]:a for a in json.loads(pinned(psf_index,PSF_INDEX).decode("utf-8-sig"))}
if len(psfs)!=10 or any(a.get("unavailable") for a in psfs.values()):
    raise ValueError("Incomplete PSF roster")
prior=json.loads(pinned(Path(sys.argv[5]),PRIOR))
pins.update(empiricalPsfIndex=PSF_INDEX, priorGaussian=PRIOR)
MODELS=("integratedGaussian","interpolatedGaussian","centerDaoPhot")
psf_shape={}

def psf_stamp(visit):
    ref=visit["ref"]
    entry=psfs[ref]
    if entry["file"]!=f"ztf_{ref}_000282_zr_c08_o_q1_sciimgdaopsfcent.fits":
        raise ValueError("Wrong PSF provenance")
    with fits.open(BytesIO(pinned(base_dir/entry["file"],entry["sha256"]))) as h:
        h.verify("exception")
        data=h[0].data.astype(float)
        hdr=h[0].header
        if data.shape!=(23,23) or not np.isfinite(data).all() or abs(data.sum()-1)>1e-5:
            raise ValueError(f"{ref}: invalid PSF normalization")
        if abs(hdr["FWHM"]-visit["fwhmPix"])>1e-7 or hdr["PIXELSUM"]!=1:
            raise ValueError(f"{ref}: archive PSF mismatches the science log")
    clipped=float(-np.minimum(data,0).sum())
    if not 0<=clipped<=.02 or np.unravel_index(data.argmax(),data.shape)!=(11,11):
        raise ValueError(f"{ref}: unsupported empirical PSF")
    data=np.maximum(data,0)
    data/=data.sum()
    yy,xx=np.indices(data.shape)-11
    mx=np.sum(xx*data)
    my=np.sum(yy*data)
    vals=np.linalg.eigvalsh([[np.sum((xx-mx)**2*data),np.sum((xx-mx)*(yy-my)*data)],
                            [np.sum((xx-mx)*(yy-my)*data),np.sum((yy-my)**2*data)]])
    psf_shape[ref]=dict(clippedNegativeMass=clipped, centroid=[mx,my],
                       momentAxisRatio=np.sqrt(vals[0]/vals[1]),
                       unshiftedRetainedIn9x9=float(data[7:16,7:16].sum()))
    return data

def shifted_weights(data,dx,dy):
    half=data.shape[0]//2
    x=half+axis-dx
    y=half+axis-dy
    ix,iy=np.floor(x).astype(int),np.floor(y).astype(int)
    a,b=x-ix,y-iy
    output=(np.outer(1-b,1-a)*data[np.ix_(iy,ix)]+np.outer(1-b,a)*data[np.ix_(iy,ix+1)]
            +np.outer(b,1-a)*data[np.ix_(iy+1,ix)]+np.outer(b,a)*data[np.ix_(iy+1,ix+1)])
    total=output.sum()
    if not .90<=total<=1.00001:
        raise ValueError("Shifted PSF loses too much modeled flux")
    return output/total

def alternate_templates(visit,truth,selected):
    empirical=psf_stamp(visit)
    sigma=visit["fwhmPix"]/2.354820045
    gaussian=np.exp(-.5*((np.arange(-11,12)[:,None]+offsets)/sigma)**2).mean(axis=1)
    gaussian=np.outer(gaussian,gaussian)
    gaussian/=gaussian.sum()
    dx,dy=(truth[selected]-np.rint(truth[selected])).T
    return {name:{i:shifted_weights(profile,x,y) for i,x,y in zip(selected,dx,dy)}
            for name,profile in (("centerDaoPhot",empirical),("interpolatedGaussian",gaussian))}

 

def validate_kernel(data,kernel,filtered,allowed):
    # Compare correlation, including the orientation of a non-symmetric PSF.
    for y,x in np.argwhere(allowed)[::25000]:
        stamp=data[y+axis[:,None],x+axis[None,:]]
        if abs(np.sum(stamp*kernel)-filtered[y,x])>1e-8:
            raise ValueError("FFT correlation does not match the direct dot product")


SEPARATIONS=(0,2,4,6)
TARGETS=(19.75,20.25)
MATCH=1.5
CONTRAST=1.0
DIRECTIONS=np.array(((1,0),(0,1),(-1,0),(0,-1)))
directions=DIRECTIONS[((np.arange(len(sky))//43)+np.arange(len(sky)))%4]
neighbors={s:sky+directions*np.array((s/(3600*cosdec),s/3600)) for s in SEPARATIONS if s}

def supports(visit,prepared):
    ref=visit["ref"]
    image,hdr,wcs=image_for(ref,"sciimg")
    _,_,base_support,_,_,allowed,_,blank_peaks,_,_=prepared
    projected={}
    for s,coord in neighbors.items():
        xy=np.column_stack(wcs.world_to_pixel_values(coord[:,0],coord[:,1]))
        ij=np.rint(xy).astype(int)
        legal=(ij[:,0]>=0)&(ij[:,0]<image.shape[1])&(ij[:,1]>=0)&(ij[:,1]<image.shape[0])
        ok=np.zeros(len(xy),dtype=bool)
        ok[legal]=allowed[ij[legal,1],ij[legal,0]]
        base_support=base_support&ok&~near(blank_peaks,xy,2.0)
        projected[s]=xy
    return base_support,projected

def no_overlap(indices):
    selected=[]
    for i in indices:
        if all(np.sum((sky_offsets[i]-sky_offsets[j])**2)>=25**2 for j in selected):
            selected.append(i)
    return np.array(selected,dtype=int)

def design(target,companion,empirical,image,sigma):
    p,q=np.rint([target,companion]).astype(int)
    offsets=[pos-center for pos,center in ((target,p),(companion,q))]
    kernels=[shifted_weights(empirical,x,y) for x,y in offsets]
    lo=np.minimum(p,q)-extent
    hi=np.maximum(p,q)+extent+1
    grid_shape=tuple((hi-lo)[::-1])
    y,x=np.indices(grid_shape)
    valid=np.zeros(grid_shape,dtype=bool)
    templates=[]
    index=[]
    for (px,py),kernel in zip((p-lo,q-lo),kernels,strict=True):
        support=np.ix_(py+axis,px+axis)
        layer=np.zeros(grid_shape)
        layer[support]=kernel
        valid[support]=True
        templates.append(layer)
        index.append(support)
    columns=[*templates,np.ones(grid_shape),x-x.mean(),y-y.mean()]
    matrix=np.stack([a[valid] for a in columns],axis=1)
    if np.linalg.matrix_rank(matrix)!=len(columns):
        raise ValueError("Degenerate design matrix")
    joint=np.linalg.pinv(matrix)
    single=np.linalg.pinv(matrix[:,[0,2,3,4]])
    noise=sigma*np.sqrt(np.sum(joint[:2]**2,axis=1))
    ratio=float(noise[0]/(sigma*np.linalg.norm(single[0])))
    buffer=image[lo[1]:hi[1],lo[0]:hi[0]]
    if not np.all(np.isfinite(buffer[valid])):
        raise ValueError("Nonfinite stamp")
    return buffer,valid,index,kernels,joint[:2],noise,ratio

def get_metrics(fluxes,noise,flux,comp_flux):
    values=np.asarray(fluxes)
    detected=values>=5*np.asarray(noise)
    return dict(target=int(detected[:,0].sum()),companion=int(detected[:,1].sum()),
                both=int(np.all(detected,axis=1).sum()),
                targetMedianBiasFraction=float(np.median(values[:,0]/flux-1)),
                companionMedianFluxOverPlanted=float(np.median(values[:,1]/comp_flux)))

previous=json.loads(pinned(Path(sys.argv[7]),
    "1f86f45ad9457540043d4b975f111add0420d3f1bdd97f0c90b7946a888cd2bc"))
pins["blindBlendReport"]=sha256(Path(sys.argv[7]).read_bytes()).hexdigest()

PERTURBATIONS={
    "exact":(0,0),
    "common025":(.25,.25),
    "common050":(.50,.50),
    "companion025":(0,.25),
    "companion050":(0,.50),
    "companion100":(0,1.00),
}

def offset_design(target,companion,empirical,image,sigma,direction):
    base=design(target,companion,empirical,image,sigma)
    buffer,valid,index,true_kernels,exact_weights,noise,ratio=base
    p,q=np.rint([target,companion]).astype(int)
    lo=np.minimum(p,q)-extent
    y,x=np.indices(valid.shape)
    result={"exact":(exact_weights,noise)}
    for label, displacement in PERTURBATIONS.items():
        if label=="exact":
            continue
        layers=[]
        for actual,dist in zip((target,companion),displacement,strict=True):
            changed=actual+dist*direction
            px,py=np.rint(changed).astype(int)
            kernel=shifted_weights(empirical,*(changed-[px,py]))
            cx,cy=np.array([px,py])-lo
            iy,ix=np.nonzero((abs(y-cy)<=extent)&(abs(x-cx)<=extent))
            layer=np.zeros(valid.shape,dtype=float)
            layer[iy,ix]=kernel[iy-cy+extent,ix-cx+extent]
            layers.append(layer)
        cols=[*layers,np.ones(valid.shape),x-x.mean(),y-y.mean()]
        matrix=np.stack([a[valid] for a in cols],axis=1)
        if np.linalg.matrix_rank(matrix)!=len(cols):
            raise ValueError(f"{label}: degenerate model")
        weights=np.linalg.pinv(matrix)[:2]
        result[label]=(weights,sigma*np.sqrt(np.sum(weights**2,axis=1)))
    return buffer,valid,index,true_kernels,result


exact_prior=json.loads(pinned(Path(sys.argv[8]),
    "1c78a0119237060d834ae8c04e0fb291f2488229106f7d7788608126ac32b993"))
pins["exactPositionReport"]=sha256(Path(sys.argv[8]).read_bytes()).hexdigest()

prior_error=json.loads(pinned(Path(sys.argv[9]),
    "6d2b21a40d6137c13f9f3d3ca44e71fdc0a63a27e5b65b14d2bc1295780cf1ba"))
pins["astrometricErrorReport"]=sha256(Path(sys.argv[9]).read_bytes()).hexdigest()

def measure(samples,noise,flux,comp_flux):
    rows=np.asarray(samples)
    return dict(apparentTarget5Sigma=int(np.count_nonzero(rows[:,0]>=5*noise[:,0])),
                companion5Sigma=int(np.count_nonzero(rows[:,1]>=5*noise[:,1])),
                both5Sigma=int(np.count_nonzero(np.all(rows>=5*noise,axis=1))),
                medianGhostOverAbsentTarget=float(np.median(rows[:,0])/flux),
                medianCompanionFractionalError=float(np.median(rows[:,1])/comp_flux-1))

output=[]
max_linear_error=0.
for pair,prior_pair in zip(pairs,prior_error["pairs"],strict=True):
    visits=[pair[s] for s in ("bright","dark")]
    if [v["ref"] for v in visits]!=[prior_pair[s] for s in ("bright","dark")]:
        raise ValueError("Changed cohort")
    prepared=[prepare(visit,"daoPhot") for visit in visits]
    masks,projection=zip(*(supports(v,p) for v,p in zip(visits,prepared,strict=True)),strict=True)
    selected=no_overlap(np.flatnonzero(masks[0]&masks[1]))
    if len(selected)!=prior_pair["commonPositions"]:
        raise ValueError("Prior position support changed")
    theta=np.random.default_rng(18061207).uniform(0,2*np.pi,len(sky))
    displacements=np.column_stack((np.cos(theta),np.sin(theta)))[selected]
    rec=dict(bright=visits[0]["ref"],dark=visits[1]["ref"],commonPositions=len(selected),cases={})
    output.append(rec)
    for side,visit,prep,projected in zip(("bright","dark"),visits,prepared,projection,strict=True):
        centers=prep[0][selected]
        image,hdr,_=image_for(visit["ref"],"sciimg")
        empirical=psf_stamp(visit)
        gain=hdr["GAIN"]
        rows=[]
        for sep in SEPARATIONS[1:]:
            fits_at_site=[offset_design(p,q,empirical,image,visit["sigmaPixDn"],unit)
                         for p,q,unit in zip(centers,projected[sep][selected],displacements,strict=True)]
            noise={label:np.stack([m[4][label][1] for m in fits_at_site]) for label in PERTURBATIONS}
            for j,mag in enumerate(TARGETS):
                flux=10**((visit["zpMag"]-mag)/2.5)
                comp_flux=flux*10**(CONTRAST/2.5)
                results={label:[] for label in PERTURBATIONS}
                for repeat in range(3):
                    a_rng=np.random.default_rng(20261207+10*j+repeat)
                    b_rng=np.random.default_rng(20261208+10*j+repeat)
                    only={label:[] for label in PERTURBATIONS}
                    lone={label:[] for label in PERTURBATIONS}
                    both={label:[] for label in PERTURBATIONS}
                    for buffer,valid,support,kernels,fit in fits_at_site:
                        target_draw=a_rng.poisson(gain*flux*kernels[0])/gain
                        comp_draw=b_rng.poisson(gain*comp_flux*kernels[1])/gain
                        comp_only=buffer.astype(float).copy()
                        target_only=comp_only.copy()
                        comp_only[support[1]]+=comp_draw
                        target_only[support[0]]+=target_draw
                        double=target_only.copy()
                        double[support[1]]+=comp_draw
                        for label,(weight,_) in fit.items():
                            ghost=weight@comp_only[valid]
                            target=weight@target_only[valid]
                            blended=weight@double[valid]
                            blank=weight@buffer[valid]
                            error=np.max(abs((blended-target)-(ghost-blank)))
                            max_linear_error=max(max_linear_error,float(error))
                            only[label].append(ghost)
                            lone[label].append(target)
                            both[label].append(blended)
                    old=next(x for x in prior_pair["cases"][side] if x["separationArcsec"]==sep and x["magnitude"]==mag)
                    for label in PERTURBATIONS:
                        if (get_metrics(lone[label],noise[label],flux,comp_flux)!=old["singleSource"][label][repeat]
                            or get_metrics(both[label],noise[label],flux,comp_flux)!=old["doubleSource"][label][repeat]):
                            raise ValueError("Single and double prior control differs")
                        results[label].append(measure(only[label],noise[label],flux,comp_flux))
                rows.append(dict(separationArcsec=sep,magnitudeIfTargetPresent=mag,companionOnly=results))
        rec["cases"][side]=rows
if max_linear_error>1e-8:
    raise ValueError("Expected additive flux response was violated")
print(json.dumps(dict(schema="BKL046_ZTF_M20_COMPANION_ONLY_FALSE_TARGET_2019_V1",
                      pins=pins,pairs=output,perturbationsPixels=PERTURBATIONS,
                      previousArmsReplay=True,maxLinearReplayDifferenceDn=max_linear_error,
                      targetPlanted=False,sourceCutoffFormalSigma=5,nativeExecutions=0,scientificClosures=0),
                 sort_keys=True,indent=2))

