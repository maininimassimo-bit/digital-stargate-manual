"""Look for HST-resolved stars near the NGC 1850 MUSE target."""
import hashlib
import io
import json
from pathlib import Path
import sys
import warnings

FITS={
    "F502N":("ibch01tvq","402b425a4c99eb132908642f5a822bd49afc8b56e33d70f033ff83274a5aedff"),
    "F656N":("ibch01ttq","b11dcfba1b3908f5a2a34fc205cc4538e88661d175bd36c1c906b62eae95392f"),
    "F673N":("ibch01u9q","287f5e284a8fb697b4501b2fbdae6ee5524c20599e0ba77a7cfab9702d1d6ee2"),
}
# Gaia DR3 4661271076597871488, epoch 2016.
GAIA=(77.16855186683,-68.76546284541,1.604,-.735)


def coordinate(epoch):
    ra,dec,pma,pmd=GAIA
    return (ra+pma*(epoch-2016)/(3_600_000*np.cos(np.deg2rad(dec))),
            dec+pmd*(epoch-2016)/3_600_000)


def sky_offset(wcs,x,y,base):
    a=wcs.all_pix2world(np.column_stack((x,y)),0)
    return 3600*(a-base)*[np.cos(np.deg2rad(base[1])),1]


def measurements(image,error,ok,x,y,central=None,shift=None):
    j,i=np.mgrid[:image.shape[0],:image.shape[1]]
    dist=np.hypot(i-x,j-y)
    core=dist<=1.55
    sky=(dist>=3)&(dist<=5)
    if central:
        sky &= np.hypot(i-central[0],j-central[1])>=3.5
    support=ok&sky
    if not ok[core].all() or core.sum()<5 or support.sum()<20 or support.sum()<.7*sky.sum():
        return None
    samples=image if shift is None else image+shift
    local=np.median(samples[support])
    signal=float(np.sum(samples[core]-local))
    errors=error[core].astype(float)**2
    if shift is not None:
        errors += np.maximum(shift[core],0)
    sigma=float(np.sqrt(errors.sum()+(core.sum()*1.253*np.median(error[support])/np.sqrt(support.sum()))**2))
    return signal,sigma,signal/sigma


def peaks(image,error,ok,origin,scale,shift=None,near=None):
    yy,xx=np.mgrid[:image.shape[0],:image.shape[1]]
    rad=scale*np.hypot(xx-origin[0],yy-origin[1])
    flux=image if shift is None else image+shift
    lead=np.where(ok,flux,-np.inf)
    picks=np.argwhere(ok&(lead==maximum_filter(lead,size=3))&(rad>=.17)&(rad<=1.55))
    result=[]
    if near is not None:
        picks=picks[np.hypot(picks[:,1]-near[0],picks[:,0]-near[1])<=1.25]
    for y,x in picks:
        m=measurements(image,error,ok,float(x),float(y),origin,shift)
        if m is not None and m[2]>=5:
            result.append((int(x),int(y),*m))
    return result


def trials(image,error,ok,center,scale,central_counts):
    j,i=np.mgrid[:image.shape[0],:image.shape[1]]
    data=[]
    existing=peaks(image,error,ok,center,scale)
    for separation in (.20,.35,.55,.80,1.10,1.40):
        for fraction in (.03,.05,.10):
            found=0
            valid=0
            baseline_confounded=0
            for ang in np.linspace(0,2*np.pi,12,endpoint=False):
                x=center[0]+separation*np.cos(ang)/scale
                y=center[1]+separation*np.sin(ang)/scale
                # Normalize the injected compact PSF to the measured central aperture.
                dist=(i-x)**2+(j-y)**2
                template=np.exp(-dist/(2*.85**2))
                inject=template*(fraction*central_counts/template[dist<=1.55**2].sum())
                if any(np.hypot(q[0]-x,q[1]-y)<=1.25 for q in existing):
                    baseline_confounded+=1
                    continue
                if measurements(image,error,ok,x,y,center,inject) is None:
                    continue
                valid+=1
                near=peaks(image,error,ok,center,scale,inject,near=(x,y))
                found+=bool(near)
            data.append(dict(separationArcsec=separation,apertureFluxFraction=fraction,
                             testedAngles=12,usableAngles=valid,baselineConfounded=baseline_confounded,recovered=found))
    return data


def exposure(folder,name,pin):
    raw=(folder/f"{name}_flt.fits").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Hash mismatch: {name}")
    with fits.open(io.BytesIO(raw),memmap=False) as data:
        sci,=[h for h in data if h.name=="SCI" and h.header["CCDCHIP"]==2]
        hdr=data[0].header
        epoch=Time((hdr["EXPSTART"]+hdr["EXPEND"])/2,format="mjd",scale="utc").jyear
        world=coordinate(epoch)
        transform=WCS(sci.header,fobj=data)
        xx,yy=transform.all_world2pix([world],0)[0]
        scale=float(3600*np.sqrt(abs(np.linalg.det(transform.pixel_scale_matrix))))
        x0,y0=int(round(xx))-45,int(round(yy))-45
        limits=np.s_[y0:y0+91,x0:x0+91]
        array=sci.data[limits]
        error=data["ERR",sci.ver].data[limits]
        ok=(data["DQ",sci.ver].data[limits]==0)&np.isfinite(array)&np.isfinite(error)&(error>0)
        if array.shape!=(91,91):
            raise ValueError("Stamp outside detector")
        j,i=np.mgrid[:array.shape[0],:array.shape[1]]
        origin=(xx-x0,yy-y0)
        valid=ok&(np.hypot(i-origin[0],j-origin[1])<=2)
        cy,cx=np.unravel_index(np.argmax(np.where(valid,array,-np.inf)),array.shape)
        center=(float(cx),float(cy))
        central=measurements(array,error,ok,*center)
        if central is None or central[0]<=0:
            raise ValueError("Target photometry invalid")
        candidates=[]
        for x,y,counts,sigma,snr in peaks(array,error,ok,origin,scale):
            sky=sky_offset(transform,[x+x0],[y+y0],world)[0]
            candidates.append(dict(offsetArcsec=sky.tolist(),signal=counts,diagonalSnr=snr,
                                   relativeToTargetAperture=counts/central[0]))
        return dict(dataset=name,scaleArcsec=scale,centralCounts=central[0],
                    candidates=candidates,gaiaXY=[float(xx),float(yy)],
                    peakXY=[int(cx+x0),int(cy+y0)],epoch=epoch,
                    injectionTrials=trials(array,error,ok,center,scale,central[0]))


def main(root):
    folder=root/"BKL046-SPCC-WFC3-conteggi-v667"
    images={f:exposure(folder,*record) for f,record in FITS.items()}
    detections=[]
    for j,(band,img) in enumerate(images.items()):
        for other,second in list(images.items())[j+1:]:
            b=second["candidates"]
            if not b:
                continue
            for a in img["candidates"]:
                distance=np.linalg.norm(np.array([k["offsetArcsec"] for k in b])-a["offsetArcsec"],axis=1)
                k=int(distance.argmin())
                if distance[k]<=.09:
                    detections.append(dict(filters=[band,other],first=a,second=b[k],
                                           separationArcsec=float(distance[k])))
    print(json.dumps(dict(schema="BKL046-HST-resolved-companions-v691",fits=FITS,images=images,
                          crossBandMatches=detections,scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[2])
    import numpy as np
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning,WCS
    from scipy.ndimage import maximum_filter
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]))
