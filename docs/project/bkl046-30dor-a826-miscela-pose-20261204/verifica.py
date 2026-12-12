"""Audit where the final A826 contrast lies relative to mixtures of archived single-exposure cubes."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import warnings

root, work, runtime, output = map(Path,sys.argv[1:])
source = root/"BKL046-30Dor-A826-OH-campo-appaiato-20261204"/"verifica.py"
source_pin = "86f0929f57105dd9e5131e246ca6e66cd18141bdf6b808bbe5a71969097cf307"
src = source.read_bytes()
if sha256(src).hexdigest()!=source_pin:
    raise ValueError("Reference extractor hash")
prefix=src.decode().split("\ndef inner(",1)[0].replace(
    "root,runtime,output=map(Path,sys.argv[1:])","root,runtime,output=paths")
ns={"paths":(root,runtime,output)}
exec(compile(prefix,str(source),"exec"),ns)
np,fits=(ns[k] for k in ("np","fits"))
reference,grid,target,distance,cubes,manifest=(ns[k] for k in
    ("reference","grid","target","distance","cubes","manifest"))
log_pin="c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39"
log=ns["verify"](root/"BKL046-30Dor-A826-origine-e-archivio-20261204"/"pipeline-A826.log",log_pin).decode()
drizzle='Starting resampling, using method "drizzle" (pixfrac f=0.600,0.600,0.600, loop distance ld=1)'
selector="Using median statistics (10.000 sigma level) for cosmic-ray rejection"
if not all(any(flag in line and "muse_exp_combine" in line for line in log.splitlines()) for flag in (drizzle,selector)):
    raise ValueError("Historic coadd settings missing")
reference_pin="c8c26b9698ad05b9aa9cf030da85e43c91c877dea4d75bf692b071263d3686a1"
with reference.open("rb") as stream:
    h=sha256()
    for chunk in iter(lambda:stream.read(8*1024*1024),b""):
        h.update(chunk)
if h.hexdigest()!=reference_pin:
    raise ValueError("Changed combined reference")
with fits.open(reference,memmap=True) as ff:
    hdr=ff["DATA"].header
    values=hdr["CRVAL3"]+(np.arange(hdr["NAXIS3"])+1-hdr["CRPIX3"])*hdr["CD3_3"]
    middle=int(np.argmin(abs(values-grid[2])))
    index=np.arange(middle-2,middle+3)
    if np.max(abs(values[index]-grid))>.01:
        raise ValueError("Combined center or side-channel mismatch")
    final=ff["DATA"].data[index].astype(float)
    stat=ff["STAT"].data[index].astype(float)
ok_final=(np.isfinite(final)&np.isfinite(stat)&(stat>0)).all(axis=0)

def contrast(stack,half):
    return stack[...,2,:,:]-.5*(stack[...,2-half,:,:]+stack[...,2+half,:,:])

def envelope(stack,valid,half):
    flux=np.where(valid[:,None],stack,np.nan)
    effects=contrast(flux,half)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",RuntimeWarning)
        lo=np.nanmin(flux,axis=0)
        hi=np.nanmax(flux,axis=0)
        return (np.nanmin(effects,axis=0),np.nanmax(effects,axis=0),
                lo[2]-.5*(hi[2-half]+hi[2+half]),hi[2]-.5*(lo[2-half]+lo[2+half]))

def summarize(arr):
    return dict(n=int(arr.size),median=float(np.median(arr)),q10=float(np.quantile(arr,.1)),
                q90=float(np.quantile(arr,.9))) if arr.size else dict(n=0)

# Check the algebraic envelope with a shared convex mix and a shifted central channel.
example=np.asarray([[0,1,7,3,4],[1,8,2,4,0]],dtype=float)[:,:,None,None]
a,b,c,d=(v.item() for v in envelope(example,np.ones((2,1,1),bool),2))
mixed=contrast((.25*example[0]+.75*example[1]),2).item()
if not (c<=a<=mixed<=b<=d and mixed-100<c):
    raise ValueError("Envelope algebra failed")

regions={"target":target,"annulus1.5-6":(distance>=1.5)&(distance<6),
         "annulus6-10":(distance>=6)&(distance<10)}
rows={}
for mode,items in cubes.items():
    stack=np.array([v for v,_ in items])
    valid=np.array([v for _,v in items])
    count=valid.sum(axis=0)
    pattern=np.sum(valid*np.array([1,2,4,8])[:,None,None],axis=0)
    group={}
    for region,footprint in regions.items():
        area=footprint&ok_final
        support=area&(count>0)
        pixels={str(i):int((area&(count==i)).sum()) for i in range(5)}
        records={}
        for half in (1,2):
            c_final=contrast(final,half)
            c_pose=contrast(stack,half)
            lo,hi,best_lo,best_hi=envelope(stack,valid,half)
            min_eps=.05
            sums=np.where(valid,c_pose,0).sum(axis=0)
            mean=np.divide(sums,count,out=np.full_like(sums,np.nan),where=count>0)
            entries=[]
            for k,record in enumerate(manifest):
                active=support&valid[k]&(count>1)
                reduced=np.divide(sums-c_pose[k],count-1,out=np.full_like(sums,np.nan),where=active)
                delta=(reduced-mean)[active]
                entries.append(dict(raw=record["raw"],changeAfterOmission=summarize(delta),
                                    matchedFinalMinusFullMean=summarize((c_final-mean)[active]),
                                    matchedFinalMinusReducedMean=summarize((c_final-reduced)[active])))
            records[str(half)]=dict(
                finalContrast=summarize(c_final[area]),
                fullMeanContrast=summarize(mean[support]),
                finalMinusBalancedMean=summarize((c_final-mean)[support]),
                belowEqualChannelWeights=int((support&(c_final<lo-min_eps)).sum()),
                aboveEqualChannelWeights=int((support&(c_final>hi+min_eps)).sum()),
                belowIndependentChannelWeights=int((support&(c_final<best_lo-min_eps)).sum()),
                aboveIndependentChannelWeights=int((support&(c_final>best_hi+min_eps)).sum()),
                byOmittedPose=entries,
                finalBySupportPattern={str(i):summarize(c_final[area&(pattern==i)])
                                       for i in np.unique(pattern[area]).tolist()})
        group[region]=dict(validCombinedPixels=int(area.sum()),supportHistogram=pixels,contrast=records)
    rows[mode]=group

report=dict(schema="BKL046_A826_ARCHIVED_CUBE_MIXTURE_ENVELOPE_V1",
            sourceSha256=source_pin,referenceSha256=reference_pin,logSha256=log_pin,
            historicalDrizzle=dict(pixfrac=[.6,.6,.6],distance=1,rejectionSigma=10),
            contrastUnit="1e-20 erg/s/cm2/Angstrom per spatial pixel",
            interpretation="Only registered archived single-exposure voxels. Not a reconstruction from pixel tables.",
            tolerance=.05,results=rows,nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as file:
    file.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
