"""Independent Orion test of a joint original-pixel fit versus a WCS stack."""
import csv
from functools import lru_cache
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
import sys
import warnings

sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.time import Time
from astropy.io import fits
from astropy.nddata import Cutout2D
from astropy.wcs import FITSFixedWarning, WCS
warnings.filterwarnings("ignore",category=FITSFixedWarning)

source=Path(sys.argv[1])
root=Path(__file__).parent
pins={
 "images":"89d7b856c9d2c24017503382e4aa2102ae81da54da2e4b3d4f5131100e70254a",
 "acquisition":"3a861f1adef9b68014c63d0399735b2297717e1cd3a8e1b03d69a1bb60cfdb44",
 "recovery":"0b686ec3f7ff4d7e5a498d535d4056039947b726fcf63a006a205f8ca2963a42",
 "ps1":"98b85bc4c4ccfad644f0db1cec28b6ba984c7e6acba714350ad05bd5a76008b3",
 "m20Joint":"cb46c7677d2dc9257e40c75e2f036c6b40deb9e623a62a0e51b108be1228a63b",
}
PAIRS=(("20180904517975","20181125305405"),("20181228317211","20190107228704"))
selected_refs={ref for row in PAIRS for ref in row}
extent=4
axis=np.arange(-extent,extent+1)
offsets=(np.arange(4)+.5)/4-.5
SIGMA_THRESHOLD=5.
position=SkyCoord(83.69,-3.23,unit="deg")
cosdec=np.cos(position.dec.rad)
sky_offsets=np.array([(x,y) for y in range(-252,253,12) for x in range(-252,253,12)])
sky=np.column_stack((position.ra.deg+sky_offsets[:,0]/(3600*cosdec),
                     position.dec.deg+sky_offsets[:,1]/3600))

def pinned(path, expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"{path.name}: wrong bytes")
    return raw 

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

def validate_kernel(data,kernel,filtered,allowed):
    # Compare correlation, including the orientation of a non-symmetric PSF.
    for y,x in np.argwhere(allowed)[::25000]:
        stamp=data[y+axis[:,None],x+axis[None,:]]
        if abs(np.sum(stamp*kernel)-filtered[y,x])>1e-8:
            raise ValueError("FFT correlation does not match the direct dot product") 

def no_overlap(indices):
    selected=[]
    for i in indices:
        if all(np.sum((sky_offsets[i]-sky_offsets[j])**2)>=25**2 for j in selected):
            selected.append(i)
    return np.array(selected,dtype=int) 

def robust_sigma(scores):
    center=np.median(scores)
    return float(1.4826*np.median(abs(scores-center))) 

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


images=json.loads(pinned(source/"acquisizione-v3.json",pins["images"]))["inputs"]
images={(x["referenceId"],x["role"]):x for x in images if x["field"]=="Orion" and x["referenceId"] in selected_refs}
assert len(images)==8
acquisitions={}
for name,key in (("acquisizione-orion.json","acquisition"),("recupero-orion.json","recovery")):
    for item in json.loads(pinned(root/name,pins[key]).decode("utf-8-sig")):
        if item.get("unavailable"):
            continue
        k=(item["ref"],item["kind"])
        if k in acquisitions:
            raise ValueError("Duplicate valid archive object")
        acquisitions[k]=item
assert len(acquisitions)==8
ps1=list(csv.DictReader(StringIO(pinned(root/"ps1.csv",pins["ps1"]).decode("utf-8-sig"))))
bright_reference=np.array([(float(r["raMean"]),float(r["decMean"])) for r in ps1
                           if r["rMeanPSFMag"] and 10<float(r["rMeanPSFMag"])<19.5])
quiet=np.array([not np.any(((bright_reference[:,0]-ra)*cosdec*3600)**2+
                         ((bright_reference[:,1]-dec)*3600)**2<8**2) for ra,dec in sky])
def unique(pattern,raw):
    matches=re.findall(pattern,raw)
    if len(matches)!=1:
        raise ValueError("Missing or repeated pipeline metric")
    return matches[0]

def visit(ref):
    e=acquisitions[ref,"sciimlog.txt"]
    raw=pinned(root/e["file"],e["sha256"])
    if f"/ztf_{ref}_000408_zr_c08_o_q1.fits".encode() not in raw or b"inpquadimg" not in raw:
        raise ValueError("Log provenance differs")
    width,noise=map(float,unique(rb"mag-limit from semi-empirical formula = [-\d.]+ mag "
        rb"\(inputs: zp=0 mag, fwhm=([\d.]+) pix, snrlim=5, sigmapix=([\d.]+) DN",raw))
    zp=float(unique(rb"absolute photometric calibration zero point = ([\d.]+) mag",raw))
    return dict(ref=ref,fwhmPix=width,sigmaPixDn=noise,zpMag=zp)

@lru_cache(maxsize=8)
def image_for(ref,kind):
    e=images[ref,{"sciimg":"science","mskimg":"mask"}[kind]]
    raw=pinned(source/"ritagli"/e["path"],e["sha256"])
    with fits.open(BytesIO(raw)) as f:
        f.verify("exception")
        hdr=f[0].header
        expected=Time.strptime(ref[:8],"%Y%m%d",scale="utc").jd+int(ref[8:])/1e6
        if hdr["FIELDID"]!=408 or abs(hdr["OBSJD"]-expected)*86400>2:
            raise ValueError("Orion image identity differs")
        if kind=="sciimg" and ((hdr["CCDID"],hdr["QID"])!=(8,1) or abs(hdr["MAGZP"]-visit(ref)["zpMag"])>1e-5):
            raise ValueError("Orion calibration differs")
        cut=Cutout2D(f[0].data,position,(600,600),wcs=WCS(hdr).celestial,mode="strict",copy=True)
    return cut.data,hdr,cut.wcs

def psf_stamp(visit):
    e=acquisitions[visit["ref"],"sciimgdaopsfcent.fits"]
    with fits.open(BytesIO(pinned(root/e["file"],e["sha256"]))) as f:
        f.verify("exception")
        data=f[0].data.astype(float)
        h=f[0].header
        if data.shape!=(23,23) or not np.isfinite(data).all() or abs(data.sum()-1)>1e-5:
            raise ValueError("Incorrect Orion PSF normalization")
        if abs(h["FWHM"]-visit["fwhmPix"])>1e-7 or h["PIXELSUM"]!=1:
            raise ValueError("Orion PSF does not match the noise log")
    clipped=np.maximum(data,0)
    if -np.minimum(data,0).sum()>.02 or np.unravel_index(data.argmax(),data.shape)!=(11,11):
        raise ValueError("Unsupported PSF support")
    return clipped/clipped.sum()

def stamps(visit):
    # prepare() and sample_visit() verify the exact finite, unflagged stamp support.
    return None,quiet,None

def run():
    output=[]
    modes=("equal","inverseInputVariance")
    for left,right in PAIRS:
        known=[visit(ref) for ref in (left,right)]
        prepared=[prepare(v,"daoPhot") for v in known]
        visits=[load_visit(v,p) for v,p in zip(known,prepared,strict=True)]
        candidates=no_overlap(np.flatnonzero(prepared[0][2]&prepared[1][2]))
        rec=dict(first=left,second=right,routes={})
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
        if len(cases)<30:
            raise ValueError("Insufficient independent candidate positions")
        rec["commonPositions"]=len(cases)
        for i,reference in enumerate(("firstGrid","secondGrid")):
            rec["routes"][reference]={}
            datasets=[[native_rows(v,e,index,visits[0]["zp"]) for v,e in zip(visits,case[i],strict=True)]
                      for index,case in cases.items()]
            for mode in modes:
                rec["routes"][reference][mode]=[compare_same_model(a,b,mode) for a,b in datasets]
    summary={}
    for reference in ("firstGrid","secondGrid"):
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
    print(json.dumps(dict(schema="BKL046_ZTF_ORION_JOINT_VS_WCS_STACK_GLS_V1",pins=pins,pairs=output,summary=summary,
                          selectionPolicy="four frozen Orion nights paired chronologically without overlap",
                          identicalInputPixelsWithinReferenceGrid=True,
                          nativeExecutions=0,scientificClosures=0),sort_keys=True,indent=2))

if __name__=="__main__":
    run()

