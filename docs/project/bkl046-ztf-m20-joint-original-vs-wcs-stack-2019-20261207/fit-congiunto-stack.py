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


PHASES={"native":(0.,0.),"quarterHalf":(.25,.5),"halfHalf":(.5,.5),"threeQuarterQuarter":(.75,.25)}
fit_reference=json.loads(pinned(Path(sys.argv[7]),
    "1c78a0119237060d834ae8c04e0fb291f2488229106f7d7788608126ac32b993"))
pins["exactPositionReport"]=sha256(Path(sys.argv[7]).read_bytes()).hexdigest()

def extra_support(prepared):
    truth,_,base,_,score,allowed,_,_,_,_=prepared
    c=np.rint(truth).astype(int)
    use=np.flatnonzero(base)
    x,y=c[use].T
    if not ((x+1<score.shape[1])&(y+1<score.shape[0])).all():
        raise ValueError("Unexpected edge")
    inner=allowed[y,x]&allowed[y+1,x]&allowed[y,x+1]&allowed[y+1,x+1]
    result=np.zeros_like(base)
    result[use]=inner
    return result

def resample_center(stamp,dx,dy):
    return ((1-dx)*(1-dy)*stamp[:-1,:-1]+dx*(1-dy)*stamp[:-1,1:]
            +(1-dx)*dy*stamp[1:,:-1]+dx*dy*stamp[1:,1:])

def adjoint(weights,dx,dy):
    padded=np.zeros((weights.shape[0]+1,weights.shape[1]+1))
    padded[:-1,:-1]+=(1-dx)*(1-dy)*weights
    padded[:-1,1:]+=dx*(1-dy)*weights
    padded[1:,:-1]+=(1-dx)*dy*weights
    padded[1:,1:]+=dx*dy*weights
    return padded

def weight_for(profile):
    y,x=np.indices(profile.shape)-extent
    columns=np.column_stack([profile.ravel(),np.ones(profile.size),x.ravel(),y.ravel()])
    w=np.linalg.pinv(columns)[0].reshape(profile.shape)
    if abs(np.sum(w*profile)-1)>1e-10 or abs(w.sum())>1e-10 or abs(np.sum(w*x))>1e-10 or abs(np.sum(w*y))>1e-10:
        raise ValueError("Estimator flux or background constraint differs")
    return w

def data_row(stamp,profile,sigma,dx,dy):
    transformed=resample_center(stamp,dx,dy)
    transformed_profile=resample_center(profile,dx,dy)
    w=weight_for(transformed_profile)
    exact_w=adjoint(w,dx,dy)
    fitted=np.sum(w*transformed)
    reverse=np.sum(exact_w*stamp)
    if abs(fitted-reverse)>1e-8:
        raise ValueError("Direct and adjoint photometry differ")
    second_moment=(dx*dx+(1-dx)**2)*(dy*dy+(1-dy)**2)
    diagonal=sigma*np.sqrt(second_moment*np.sum(w*w))
    full=sigma*np.linalg.norm(exact_w)
    return dict(fluxDn=float(fitted),sigmaIgnoringCovarianceDn=float(diagonal),
                sigmaFromFullOperatorDn=float(full),varianceRatio=float((full/diagonal)**2))

def robust_sigma(scores):
    center=np.median(scores)
    return float(1.4826*np.median(abs(scores-center)))


ROUTES={"native":(), "directHalf":((.5,.5),), "twoQuarter":((.25,.25),(.25,.25))}
prior_single=json.loads(pinned(Path(sys.argv[8]),
    "5a7d9a9fedf2dff70547ade6fd0ad90569b39a980a1f79b9fc1b9411c514506e"))
pins["singleInterpolationReport"]=sha256(Path(sys.argv[8]).read_bytes()).hexdigest()

def extra_support_twice(prepared):
    truth,_,base,_,score,allowed,_,_,_,_=prepared
    center=np.rint(truth).astype(int)
    use=np.flatnonzero(base)
    x,y=center[use].T
    if not ((x+2<score.shape[1])&(y+2<score.shape[0])).all():
        raise ValueError("Unexpected edge")
    inner=np.logical_and.reduce([allowed[y+j,x+i] for j in range(3) for i in range(3)])
    result=np.zeros_like(base)
    result[use]=inner
    return result

def compare_route(stamp,profile,sigma,steps):
    n=2*extent+1+len(steps)
    original=stamp[:n,:n]
    resized=original
    effective_psf=profile[:n,:n]
    tap=np.ones((1,1))
    independent_step_variance=1.
    for dx,dy in steps:
        resized=resample_center(resized,dx,dy)
        effective_psf=resample_center(effective_psf,dx,dy)
        tap=adjoint(tap,dx,dy)
        independent_step_variance*=((1-dx)**2+dx*dx)*((1-dy)**2+dy*dy)
    w=weight_for(effective_psf)
    input_plane=w
    for dx,dy in reversed(steps):
        input_plane=adjoint(input_plane,dx,dy)
    fitted=np.sum(w*resized)
    reverse=np.sum(input_plane*original)
    if abs(fitted-reverse)>1e-8:
        raise ValueError("Forward and adjoint photometry differ")
    propagation={
        "stepDiagonal":sigma*np.sqrt(independent_step_variance)*np.linalg.norm(w),
        "finalDiagonal":sigma*np.linalg.norm(tap)*np.linalg.norm(w),
        "full":sigma*np.linalg.norm(input_plane),
    }
    return dict(flux=float(fitted),sigma={k:float(v) for k,v in propagation.items()})


prior_composed=json.loads(pinned(Path(sys.argv[9]),
    "7915513e62f2432b15b8714247619875c9bc2f90122b6fd993a50c6bbd7d0a1f"))
pins["composedInterpolationReport"]=sha256(Path(sys.argv[9]).read_bytes()).hexdigest()

def load_visit(visit,prepared):
    ref=visit["ref"]
    image,hdr,wcs=image_for(ref,"sciimg")
    mask,_,mask_wcs=image_for(ref,"mskimg")
    x,y=wcs.world_to_pixel_values(sky[:,0],sky[:,1])
    mx,my=mask_wcs.world_to_pixel_values(sky[:,0],sky[:,1])
    dx,dy=np.rint([np.median(mx-x),np.median(my-y)]).astype(int)
    if max(np.max(abs(mx-x-dx)),np.max(abs(my-y-dy)))>.02:
        raise ValueError(f"{ref}: inconsistent mask alignment")
    valid=np.zeros(image.shape,dtype=bool)
    col=np.flatnonzero((np.arange(image.shape[1])+dx>=0)&(np.arange(image.shape[1])+dx<mask.shape[1]))
    row=np.flatnonzero((np.arange(image.shape[0])+dy>=0)&(np.arange(image.shape[0])+dy<mask.shape[0]))
    valid[np.ix_(row,col)]=mask[np.ix_(row+dy,col+dx)]==0
    valid &= np.isfinite(image)
    return dict(image=image,valid=valid,wcs=wcs,psf=psf_stamp(visit),
                truth=prepared[0],sigma=visit["sigmaPixDn"],zp=visit["zpMag"])

def sample_visit(visit,index,projected):
    x,y=projected
    x0,y0=np.floor(x).astype(int),np.floor(y).astype(int)
    u,v=x-x0,y-y0
    cols=np.stack([x0,x0+1,x0,x0+1],axis=1)
    rows=np.stack([y0,y0,y0+1,y0+1],axis=1)
    a=np.stack([(1-u)*(1-v),u*(1-v),(1-u)*v,u*v],axis=1)
    use=a>1e-14
    a[~use]=0
    image=visit["image"]
    if min(rows.min(),cols.min())<0 or rows.max()>=image.shape[0] or cols.max()>=image.shape[1]:
        return None
    if not np.all(visit["valid"][rows[use],cols[use]]):
        return None
    tx,ty=visit["truth"][index]
    px,py=np.rint([tx,ty]).astype(int)
    kernel=shifted_weights(visit["psf"],tx-px,ty-py)
    values=np.zeros(a.shape)
    cx,cy=cols-px+extent,rows-py+extent
    inside=(cx>=0)&(cx<kernel.shape[1])&(cy>=0)&(cy<kernel.shape[0])
    values[inside]=kernel[cy[inside],cx[inside]]
    pixel=image[rows,cols].astype(float)
    pixel[~use]=0
    return dict(y=np.sum(a*pixel,axis=1),psf=np.sum(a*values,axis=1),tap=a,
                rawIndices=rows*image.shape[1]+cols,footprintCoverage=np.sum(a*values))

def record_route(aligned,visits,zero_point,mode):
    scales=np.array([10**((zero_point-v["zp"])/2.5) for v in visits])
    sigmas=np.array([v["sigma"] for v in visits])*scales
    per_pixel=np.stack([s*s*np.sum(exposure["tap"]**2,axis=1)
                        for s,exposure in zip(sigmas,aligned,strict=True)])
    if mode=="equal":
        alpha=np.full_like(per_pixel,.5)
    elif mode=="inverseInputVariance":
        inv=1/sigmas**2
        alpha=np.broadcast_to((inv/inv.sum())[:,None],per_pixel.shape)
    else:
        inv=1/per_pixel
        alpha=inv/np.sum(inv,axis=0)
    y=sum(alpha[i]*scales[i]*e["y"] for i,e in enumerate(aligned))
    m=sum(alpha[i]*e["psf"] for i,e in enumerate(aligned))
    # Each PSF describes one unit of flux on the common calibrated scale.
    w=weight_for(m.reshape((2*extent+1,)*2)).ravel()
    diag_variance=np.sum(w*w*np.sum(alpha*alpha*per_pixel,axis=0))
    full=0.
    replay=0.
    for i,e in enumerate(aligned):
        indexes,reverse=np.unique(e["rawIndices"].ravel(),return_inverse=True)
        adjoint_w=np.bincount(reverse,weights=(w[:,None]*alpha[i,:,None]*e["tap"]).ravel())
        full+=sigmas[i]**2*np.sum(adjoint_w**2)
        raw=visits[i]["image"].ravel()[indexes].astype(float)
        active=adjoint_w!=0
        replay+=scales[i]*np.dot(adjoint_w[active],raw[active])
    measured=np.dot(w,y)
    if abs(replay-measured)>1e-8:
        raise ValueError("Mosaic adjoint does not reproduce the fitted flux")
    return dict(flux=float(measured),fullSigma=float(np.sqrt(full)),diagonalSigma=float(np.sqrt(diag_variance)))


prior_stack=json.loads(pinned(Path(sys.argv[10]),
    "17bbe712f846c916b87bab7ac6a9fe738f24ffdd5646549e5e5b809d2c416724"))
pins["wcsStackReport"]=sha256(Path(sys.argv[10]).read_bytes()).hexdigest()

def native_rows(visit,entry,index,common_zp):
    raw_ids,reverse=np.unique(entry["rawIndices"].ravel(),return_inverse=True)
    mask=np.bincount(reverse,weights=entry["tap"].ravel())>0
    active_ids=raw_ids[mask]
    raw_to_active=np.cumsum(mask)-1
    rewired=raw_to_active[reverse].reshape(entry["tap"].shape)
    matrix=np.zeros((entry["tap"].shape[0],len(active_ids)))
    for k in range(rewired.shape[1]):
        active=entry["tap"][:,k]!=0
        np.add.at(matrix,(np.flatnonzero(active),rewired[active,k]),entry["tap"][active,k])
    yy,xx=np.divmod(active_ids,visit["image"].shape[1])
    tx,ty=visit["truth"][index]
    px,py=np.rint([tx,ty]).astype(int)
    kernel=shifted_weights(visit["psf"],tx-px,ty-py)
    cx,cy=xx-px+extent,yy-py+extent
    in_psf=(cx>=0)&(cx<kernel.shape[1])&(cy>=0)&(cy<kernel.shape[0])
    source=np.zeros(len(active_ids))
    source[in_psf]=kernel[cy[in_psf],cx[in_psf]]
    scale=10**((common_zp-visit["zp"])/2.5)
    background=np.column_stack([np.ones(len(xx)),xx-xx.mean(),yy-yy.mean()])
    pixels=visit["image"].ravel()[active_ids].astype(np.float64)*scale
    if np.max(abs(matrix@source-entry["psf"]))>1e-12 or np.max(abs(matrix@pixels-scale*entry["y"]))>1e-8:
        raise ValueError("Raw support does not reproduce interpolation")
    return matrix,pixels,source,background,visit["sigma"]*scale

def fit_projected(y,source,background):
    u,s,_=np.linalg.svd(background,full_matrices=False)
    span=u[:,s>s[0]*1e-10]
    fit=source-span@(span.T@source)
    normalized=np.linalg.norm(fit)
    if not normalized>0:
        raise ValueError("No distinguishable flux signal")
    return float((fit@y)/normalized**2),float(1/normalized)

def compare_same_model(raw_a, raw_b, mode):
    matrix_a,y_a,p_a,n_a,s_a=raw_a
    matrix_b,y_b,p_b,n_b,s_b=raw_b
    p=np.concatenate([p_a,p_b])
    y=np.concatenate([y_a,y_b])
    nuisance=np.zeros((len(y),6))
    nuisance[:len(y_a),:3]=n_a
    nuisance[len(y_a):,3:]=n_b
    sigma=np.repeat([s_a,s_b],[len(y_a),len(y_b)])
    native_fit,native_sigma=fit_projected(y/sigma,p/sigma,nuisance/sigma[:,None])
    if mode=="equal":
        w_a,w_b=.5,.5
    else:
        va,vb=1/s_a**2,1/s_b**2
        w_a,w_b=va/(va+vb),vb/(va+vb)
    stack=np.concatenate([w_a*matrix_a,w_b*matrix_b],axis=1)
    operator=stack*sigma[None,:]
    covariance=operator@operator.T
    chol=np.linalg.cholesky(covariance)
    white=np.linalg.solve(chol,stack@np.column_stack([y,p,nuisance]))
    stack_fit,stack_sigma=fit_projected(white[:,0],white[:,1],white[:,2:])
    if stack_sigma < native_sigma*(1-1e-8):
        raise ValueError("Compression apparently gains information")
    return dict(nativeFlux=native_fit,nativeSigma=native_sigma,stackFlux=stack_fit,stackSigma=stack_sigma)

modes=("equal","inverseInputVariance")
output=[]
for pair,previous in zip(pairs,prior_stack["pairs"],strict=True):
    known=[pair[s] for s in ("bright","dark")]
    if [v["ref"] for v in known]!=[previous[s] for s in ("bright","dark")]:
        raise ValueError("Changed cohort")
    prepared=[prepare(visit,"daoPhot") for visit in known]
    visits=[load_visit(v,p) for v,p in zip(known,prepared,strict=True)]
    candidates=no_overlap(np.flatnonzero(prepared[0][2]&prepared[1][2]))
    rec=dict(bright=known[0]["ref"],dark=known[1]["ref"],routes={})
    output.append(rec)
    cases={}
    for index in candidates:
        by_route=[]
        for i,ref in enumerate(visits):
            x,y=np.rint(ref["truth"][index]).astype(int)
            yy,xx=np.meshgrid(y+axis,x+axis,indexing="ij")
            world=ref["wcs"].pixel_to_world_values(xx.ravel(),yy.ravel())
            projected=[(xx.ravel().astype(float),yy.ravel().astype(float)) if j==i
                       else v["wcs"].world_to_pixel_values(*world) for j,v in enumerate(visits)]
            aligned=[sample_visit(v,index,pixels) for v,pixels in zip(visits,projected,strict=True)]
            if any(val is None for val in aligned):
                break
            by_route.append(aligned)
        if len(by_route)==2:
            cases[int(index)]=by_route
    if len(cases)!=previous["commonPositions"]:
        raise ValueError("Prior common WCS support differs")
    rec["commonPositions"]=len(cases)
    for i,reference in enumerate(("brightGrid","darkGrid")):
        rec["routes"][reference]={}
        route=previous["routes"][reference]["equal"]["measurements"]
        for aligned,control in zip((case[i] for case in cases.values()),route,strict=True):
            checked=record_route(aligned,visits,visits[0]["zp"],"equal")
            if checked!=control:
                raise ValueError("Previous stack control does not replay")
        datasets=[[native_rows(v,e,index,visits[0]["zp"]) for v,e in zip(visits,case[i],strict=True)]
                  for index,case in cases.items()]
        for mode in modes:
            rec["routes"][reference][mode]=[compare_same_model(a,b,mode) for a,b in datasets]
summary={}
for reference in ("brightGrid","darkGrid"):
    summary[reference]={}
    for mode in modes:
        rows=[r for p in output for r in p["routes"][reference][mode]]
        native=np.array([r["nativeFlux"]/r["nativeSigma"] for r in rows])
        stack=np.array([r["stackFlux"]/r["stackSigma"] for r in rows])
        ratio=np.array([r["stackSigma"]/r["nativeSigma"] for r in rows])
        summary[reference][mode]=dict(positions=len(rows),medianSigmaRatio=float(np.median(ratio)),
            p90SigmaRatio=float(np.percentile(ratio,90)),nativeBlankRobustSigma=robust_sigma(native),
            stackBlankRobustSigma=robust_sigma(stack),nativeScoresAbove5=int(np.count_nonzero(native>=5)),
            stackScoresAbove5=int(np.count_nonzero(stack>=5)))
print(json.dumps(dict(schema="BKL046_ZTF_M20_NATIVE_JOINT_VS_WCS_STACK_GLS_2019_V1",
                      pins=pins,pairs=output,summary=summary,previousStackExactReplay=True,
                      identicalInputPixelsWithinReferenceGrid=True,
                      independentInputImagesAssumed=True,nativeExecutions=0,scientificClosures=0),
                 sort_keys=True,indent=2))

