from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys
import warnings

base, out, packages = map(Path, sys.argv[1:])
sys.path.insert(0,str(packages))
import astropy
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np
warnings.filterwarnings("ignore", category=FITSFixedWarning)

ids=("j6mf01b0q","j6mf95l3q")
pins={r["root"]:r for r in json.loads((base/"fits-manifest.json").read_bytes())}
yy,xx=np.mgrid[-8:9,-8:9]
radius=xx*xx+yy*yy
center=radius<=9
annulus=(radius>=36)&(radius<=64)
square=(np.abs(xx)<=2)&(np.abs(yy)<=2)

def catalog(data,dq):
    core=data[8:-8,8:-8]
    maxima=np.isfinite(core)&(core>=200)
    for dy in (-1,0,1):
        for dx in (-1,0,1):
            if dx or dy:
                maxima &= core > data[8+dy:data.shape[0]-8+dy,8+dx:data.shape[1]-8+dx]
    py,px=np.nonzero(maxima)
    result=[]
    for y,x in zip(py+8,px+8):
        stamp=data[y-8:y+9,x-8:x+9]
        flags=dq[y-8:y+9,x-8:x+9]
        usable=annulus&(flags==0)&np.isfinite(stamp)
        if np.count_nonzero(usable)<0.90*np.count_nonzero(annulus) or not np.isfinite(stamp[center]).all():
            continue
        sky=float(np.median(stamp[usable]))
        weight=np.maximum(stamp[square]-sky,0)
        if float(data[y,x])-sky<200 or weight.sum()<=0:
            continue
        cx=float(x+(weight*xx[square]).sum()/weight.sum())
        cy=float(y+(weight*yy[square]).sum()/weight.sum())
        if np.hypot(cx-x,cy-y)>1:
            continue
        bits=int(np.bitwise_or.reduce(flags[center]))
        result.append((cx,cy,float(data[y,x]-sky),bits,int(x),int(y)))
    return np.array(result,dtype=float).reshape(-1,6)

def neighbours(a,b):
    if not len(b):
        raise ValueError("Empty comparison catalog")
    index=np.empty(len(a),dtype=int)
    dist=np.empty(len(a))
    for start in range(0,len(a),128):
        chunk=a[start:start+128]
        separation=np.sum((chunk[:,None,:]-b[None,:,:])**2,axis=2)
        rank=separation.argmin(axis=1)
        dst=slice(start,start+len(chunk))
        index[dst]=rank
        dist[dst]=np.sqrt(separation[np.arange(len(chunk)),rank])
    return index,dist

def mutual(a,b,threshold):
    index,distance=neighbours(a,b)
    reverse,_=neighbours(b,a)
    take=np.flatnonzero((reverse[index]==np.arange(len(a))) & (distance<=threshold))
    return take,index[take],distance[take]

def read(root):
    pin=pins[root]
    file=base/pin["file"]
    with file.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=pin["sha256"]:
            raise ValueError(f"{root} hash")
    result={}
    with fits.open(file,memmap=False) as image:
        primary=image[0].header
        if primary["ROOTNAME"].lower()!=root or primary["EXPTIME"]!=10:
            raise ValueError(f"{root} FITS identity")
        for version in (1,2):
            sci=image["SCI",version]
            flags=image["DQ",version].data.astype(np.uint16,copy=False)
            result[version]=(WCS(sci.header, fobj=image, relax=True),catalog(sci.data,flags),sci.data.shape)
    return result

first,second=map(read,ids)
matches=[]
stats=[]
for source,(w1,d1,_) in first.items():
    sky=w1.all_pix2world(d1[:,:2],0)
    for target,(w2,d2,shape) in second.items():
        prediction=w2.all_world2pix(sky,0,quiet=True,maxiter=30,tolerance=1e-5)
        inside=np.isfinite(prediction).all(axis=1)&(prediction[:,0]>=8)&(prediction[:,0]<shape[1]-8)&(prediction[:,1]>=8)&(prediction[:,1]<shape[0]-8)
        ii=np.flatnonzero(inside)
        if len(ii)<40:
            stats.append({"sourceExtension":source,"targetExtension":target,"geometricCandidates":len(ii),"status":"LOW_OVERLAP"})
            continue
        pred=prediction[ii]
        a,b,d=mutual(pred,d2[:,:2],5)
        good=(d1[ii[a],3]==0)&(d2[b,3]==0)
        a,b=a[good],b[good]
        check=ii[a]%3==0
        if min(np.count_nonzero(check),np.count_nonzero(~check))<15:
            stats.append({"sourceExtension":source,"targetExtension":target,"geometricCandidates":len(ii),"status":"TOO_FEW_ANCHORS"})
            continue
        design=np.column_stack([np.ones(len(pred)),pred/2048])
        delta=d2[b,:2]-pred[a]
        keep=~check
        for radius_cut in (3,1.5,0.9):
            beta,*_=np.linalg.lstsq(design[a[keep]],delta[keep],rcond=None)
            residual=np.linalg.norm(design[a]@beta-delta,axis=1)
            keep &= residual<radius_cut
            if np.count_nonzero(keep)<20:
                break
        if np.count_nonzero(keep)<20:
            stats.append({"sourceExtension":source,"targetExtension":target,"geometricCandidates":len(ii),"status":"FIT_REJECTED"})
            continue
        beta,*_=np.linalg.lstsq(design[a[keep]],delta[keep],rcond=None)
        residual=np.linalg.norm(design[a[check]]@beta-delta[check],axis=1)
        model=pred+design@beta
        # The evaluation cohort uses the original held-out anchors, without clipping.
        q90=float(np.quantile(residual,.9))
        stat={"sourceExtension":source,"targetExtension":target,"geometricCandidates":len(ii),
              "trainingInliers":int(np.count_nonzero(keep)),"heldOutCount":len(residual),
              "heldOutP90Px":q90,"status":"QUALIFIED" if q90<=.75 else "FIT_REJECTED"}
        stats.append(stat)
        if stat["status"]!="QUALIFIED":
            continue
        m,n,dist=mutual(model,d2[:,:2],.75)
        for x,y,gap in zip(m,n,dist):
            p,q=d1[ii[x]],d2[y]
            matches.append({"sourceExtension":source,"targetExtension":target,
                            "first":[float(p[0]),float(p[1])],"second":[float(q[0]),float(q[1])],
                            "firstPeakPixel":[int(p[4]),int(p[5])],"secondPeakPixel":[int(q[4]),int(q[5])],
                            "firstPeakAboveSky":float(p[2]),"secondPeakAboveSky":float(q[2]),
                            "firstCoreFlags":int(p[3]),"secondCoreFlags":int(q[3]),"residualPx":float(gap)})
left=Counter((r["sourceExtension"],*r["firstPeakPixel"]) for r in matches)
right=Counter((r["targetExtension"],*r["secondPeakPixel"]) for r in matches)
retained=[r for r in matches if left[r["sourceExtension"],*r["firstPeakPixel"]]==1
          and right[r["targetExtension"],*r["secondPeakPixel"]]==1]
counts=Counter("clean_both" if (r["firstCoreFlags"]|r["secondCoreFlags"])==0 else "flagged_at_least_once" for r in retained)
report={"inputs":{i:pins[i]["sha256"] for i in ids},"astropy":astropy.__version__,"numpy":np.__version__,
        "firstCatalogCount":{i:len(v[1]) for i,v in first.items()},
        "secondCatalogCount":{i:len(v[1]) for i,v in second.items()},
        "registration":stats,"ambiguousAcrossChips":len(matches)-len(retained),"summary":dict(counts),
        "criteria":{"peakAboveLocalSkyElectrons":200,"coreRadiusPixels":3,"initialRadiusPixels":5,
                    "finalMatchRadiusPixels":.75,"heldOutP90CeilingPixels":.75},
        "sources":retained,"scientificClosures":0}
(out/"short-matches.json").write_text(json.dumps(report,indent=2,sort_keys=True),encoding="utf-8")
print(json.dumps({"summary":counts,"registration":stats}))