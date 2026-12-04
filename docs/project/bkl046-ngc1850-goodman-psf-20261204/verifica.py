"""Test the Goodman pair contrast after PSF matching with held-out stars."""
from hashlib import sha256
import json
from pathlib import Path
import sys

root,work,runtime,scipy,output=map(Path,sys.argv[1:])
source_dir=root/"BKL046-NGC1850-Goodman-calibrazioni-20261204"
source=source_dir/"verifica.py"
source_pin="bc5f3b0e432337005fa0e63b8ceaf00e7ed76281c73360b22a741776253f6377"
source_bytes=source.read_bytes()
if sha256(source_bytes).hexdigest()!=source_pin:
    raise ValueError("Pinned Goodman reader changed")
prefix=source_bytes.decode().split("\nscience=[]",1)[0].replace(
    'root,work,runtime,scipy,output=map(Path,sys.argv[1:])','root,work,runtime,scipy,output=paths')
ns={"paths":(root,source_dir,runtime,scipy,output)}
exec(compile(prefix,str(source),"exec"),ns)
np,SkyCoord,FK5,u=(ns[k] for k in ("np","SkyCoord","FK5","u"))
rows,exposures,bias,flats=(ns[k] for k in ("rows","exposures","bias","flats"))
gaussian_filter,cKDTree,tangent,aperture=(ns[k] for k in ("gaussian_filter","cKDTree","tangent","aperture"))
from scipy.optimize import least_squares

report_pin="51a6a217069405b8be62896669abc4fa179526e33c5ad5efab43464eb7cadc8c"
report=json.loads(ns["pinned"](source_dir/"riscontro.json",report_pin))
frames={row["exposure"]:row for row in report["frames"]}

def all_catalog():
    epoch=2017.94-2016.
    return SkyCoord([float(r["ra"])+epoch*float(r["pmra"] or 0)/(3600000*np.cos(np.deg2rad(float(r["dec"])))) for r in rows],
                    [float(r["dec"])+epoch*float(r["pmdec"] or 0)/3600000 for r in rows],unit="deg")

ref=all_catalog()
ids=np.asarray([int(r["source_id"]) for r in rows],dtype=np.int64)
mag=np.asarray([float(r["phot_g_mean_mag"]) for r in rows])
proxy=SkyCoord(77.18505,-68.76140,unit="deg")
xy=tangent(proxy,ref)
neighbor=cKDTree(xy).query(xy,k=2)[0][:,1]
target_distance=np.min(np.linalg.norm(xy[:,None,:]-tangent(proxy,ns["targets"])[None,:,:],axis=2),axis=1)
keep=(neighbor>2.65)&(target_distance>7)&(target_distance<90)&(mag>14.1)&(mag<17.5)
indices=np.flatnonzero(keep)
if len(indices)<30:
    raise ValueError(f"Too few field PSF candidates ({len(indices)})")

def predict(frame,indices):
    ast=frame["astrometry"]
    origin=SkyCoord(*ast["boresightIcrs"],unit="deg")
    points=tangent(origin,ref[indices])
    return np.column_stack((points,np.ones(len(points))))@np.asarray(ast["transform"])

def estimate(image,raw,loc,expected_peak=None):
    x,y=loc
    ix,iy=np.rint(loc).astype(int)
    if min(ix,iy)<12 or max(ix,iy)>=image.shape[0]-12:
        return None
    ys,xs=np.mgrid[iy-8:iy+9,ix-8:ix+9]
    d=image[ys,xs]
    r=raw[ys,xs]
    dx,dy=xs-x,ys-y
    radius=np.hypot(dx,dy)
    data=d[radius<8]
    if not np.isfinite(data).all() or np.max(r[radius<8])>57000:
        return None
    bg=np.median(d[(radius>=6)&(radius<8)])
    noise=max(1.,1.4826*np.median(abs(d[(radius>=6)&(radius<8)]-bg)))
    amp=np.max(d[radius<2.1])-bg
    if amp<8*noise:
        return None
    if expected_peak is not None and not .15<amp/expected_peak<1.20:
        return None
    X,Y=dx[radius<8],dy[radius<8]
    def residual(args):
        a,b,gx,gy,cx,cy,sx,sy,rho=args
        xp,yp=(X-cx)/sx,(Y-cy)/sy
        exponent=(xp*xp+yp*yp-2*rho*xp*yp)/(1-rho*rho)
        return (b+gx*X+gy*Y+a*np.exp(-.5*exponent)-data)/noise
    fit=least_squares(residual,(amp,bg,0,0,0,0,1.5,1.5,0),
         bounds=([amp*.20,bg-6*noise,-amp,-amp,-1.7,-1.7,.6,.6,-.55],
                 [amp*3,bg+6*noise, amp,amp,1.7,1.7,4.2,4.2,.55]), loss="soft_l1",
         max_nfev=90)
    if not fit.success:
        return None
    a,b,gx,gy,cx,cy,sx,sy,rho=fit.x
    if max(abs(cx),abs(cy))>1.3 or min(sx,sy)<.7 or max(sx,sy)>4:
        return None
    return dict(fwhmPixels=float(2.354820045*np.sqrt(sx*sy)*(1-rho*rho)**.25),
                peak=float(a),center=[float(x+cx),float(y+cy)])

def quant(values):
    return [float(v) for v in np.quantile(values,[.05,.5,.95])]

all_record={}
shared=set(map(int,indices))
for number,(band,original,header) in exposures.items():
    flat=flats[band]
    image=np.divide(original-bias,flat,out=np.full_like(original,np.nan),where=flat>.35)
    result={int(key):estimate(image,original,loc) for key,loc in zip(indices,predict(frames[number],indices),strict=True)}
    usable={key for key,fit in result.items() if fit}
    shared &= usable
    all_record[number]=(image,result)
shared=sorted(shared)
training=[k for k in shared if ids[k]%3!=0]
holdout=[k for k in shared if ids[k]%3==0]
if len(training)<12 or len(holdout)<8:
    raise ValueError(f"Too few common PSF stars: {len(training)}/{len(holdout)}")

def convolve(image,sigma):
    valid=np.isfinite(image)
    numerator=gaussian_filter(np.where(valid,image,0),sigma)
    weight=gaussian_filter(valid.astype(float),sigma)
    return np.divide(numerator,weight,out=np.full_like(image,np.nan),where=weight>.999)

profiles=[]
bounds=(1.15,1.40)
for number,(band,original,header) in exposures.items():
    frame=frames[number]
    image,raw_fit=all_record[number]
    scale=frame["astrometry"]["plateScaleArcsec"]
    points=np.asarray(frame["astrometry"]["targetPixels"])
    typical=float(np.median([raw_fit[k]["fwhmPixels"] for k in training]))*scale
    before=quant([raw_fit[k]["fwhmPixels"]*scale for k in holdout])
    targets=[]
    for desired in bounds:
        if typical>=desired:
            raise ValueError("No matching kernel under requested width")
        sigma=np.sqrt(desired**2-typical**2)/(2.354820045*scale)
        smooth=convolve(image,sigma)
        matches={k:estimate(smooth,original,raw_fit[k]["center"],raw_fit[k]["peak"]) for k in holdout}
        valid=[k for k,value in matches.items() if value is not None]
        if len(valid)<8:
            raise ValueError("Too few held-out PSF fits after smoothing")
        after=quant([matches[k]["fwhmPixels"]*scale for k in valid])
        pairs=[]
        for rad in (2.,2.5,3.):
            for annulus in ((5,8),(7,10),(9,13)):
                a=aperture(smooth,original,points[0],points[1],rad,annulus,header["EXPTIME"])
                b=aperture(smooth,original,points[1],points[0],rad,annulus,header["EXPTIME"])
                if not a or not b or min(a["aduPerSecond"],b["aduPerSecond"])<=0:
                    raise ValueError("Nonpositive or saturated source")
                ratio=a["aduPerSecond"]/b["aduPerSecond"]
                leak=[[],[]]
                vector=points[0]-points[1]
                for k in valid:
                    center=np.asarray(matches[k]["center"])
                    direct=aperture(smooth,original,center,center+vector,rad,annulus,header["EXPTIME"])
                    if not direct or direct["aduPerSecond"]<=0:
                        continue
                    for side,sign in enumerate((1,-1)):
                        offset=center+sign*vector
                        spill=aperture(smooth,original,offset,center,rad,annulus,header["EXPTIME"])
                        if spill:
                            leak[side].append(spill["aduPerSecond"]/direct["aduPerSecond"])
                if min(map(len,leak))<8:
                    raise ValueError("Too few directional leakage controls")
                qa,qb=map(quant,leak)
                sensitivity=[(ratio-fa)/(1-ratio*fb) for fa in (qa[0],qa[2]) for fb in (qb[0],qb[2])]
                pairs.append(dict(radiusPixels=rad,annulusPixels=annulus,ratio=ratio,
                                  directionalLeakageQ05MedianQ95=[qa,qb],
                                  empiricalLeakageSensitivity=[min(sensitivity),max(sensitivity)]))
        targets.append(dict(targetFwhmArcsec=desired,addedSigmaPixels=float(sigma),heldOutMatches=len(valid),
                            measuredHeldFwhmArcsec=after,apertures=pairs))
    profiles.append(dict(exposure=number,filter=band,trainingFwhmArcsec=typical,
                         originalHeldFwhmArcsec=before,matching=targets))

def comparisons(profiles):
    groups={}
    for t in range(len(bounds)):
        for f in [r for r in profiles if r["filter"]=="Ha.6572/25"]:
            for g in [r for r in profiles if r["filter"]!="Ha.6572/25"]:
                out=groups.setdefault((bounds[t],g["filter"]),[[],[],[]])
                for a,b in zip(f["matching"][t]["apertures"],g["matching"][t]["apertures"],strict=True):
                    out[0].append(a["ratio"]/b["ratio"])
                    low,high=a["empiricalLeakageSensitivity"]
                    low_g,high_g=b["empiricalLeakageSensitivity"]
                    out[2].append(low<=0 or low_g<=0)
                    if low_g>0:
                        endpoints=[v/w for v in (low,high) for w in (low_g,high_g)]
                        out[1].extend((min(endpoints),max(endpoints)))
    return [dict(targetFwhmArcsec=k[0],comparisonFilter=k[1],n=len(v[0]),
                 measuredRange=[min(v[0]),max(v[0])],
                 empiricalLeakageSensitivity=[min(v[1]),max(v[1])] if len(v[1])==2*len(v[0]) else None,
                 nonpositiveWhenPerturbed=sum(v[2]), finiteLeakageRatios=len(v[1])//2)
            for k,v in sorted(groups.items())]

result=dict(schema="BKL046_NGC1850_GOODMAN_PSF_MATCH_V1",sourceSha256=source_pin,initialReportSha256=report_pin,
            trainingStars=len(training),holdoutStars=len(holdout),profiles=profiles,doubleRatios=comparisons(profiles),
            scope="Gaussian width matching. Leakage intervals are empirical sensitivity, not formal confidence bounds.",
            filterTransferVerified=False,independentSpectrumVerified=False,nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as f:
    f.write(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n")

