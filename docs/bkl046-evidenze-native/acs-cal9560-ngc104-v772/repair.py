from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

base, selection, raw, pam, packages, extras, growth, prior, flux_ledger, out = map(Path,sys.argv[1:])
def load_pinned(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"{path.name} pin mismatch")
    return raw

src=load_pinned(prior,"9eee546c2a6a116d3bf957b632a69e9222f629a2d7571a44ea7138e1c2c0ca1e").decode()
cut="\nrows=[]"
if src.count(cut)!=1:
    raise ValueError("Pinned photometry declarations missing")
sys.argv=[str(prior),str(base),str(selection),str(raw),str(pam),str(packages),str(out),str(extras),str(growth)]
ns={"__name__":"fixed_engine"}
exec(compile(src.split(cut)[0],str(prior),"exec"),ns)
np=ns["np"]
flt=json.loads(load_pinned(flux_ledger,"baac8d04375405e501372ccfef16bb3cefc3a4d30ecc37f19e92bd91b700d46f"))
cohort=[r["referencePixel"] for r in flt["rows"] if r["group"]=="REPEATED_COLUMN_CANDIDATE"
        and r["measurements"][0]["status"]=="OK"]
if len(cohort)!=4:
    raise ValueError("Frozen cohort differs")

def normalize(stamp, exptime, sky_region):
    sci,dq,_,pam=stamp
    good=sky_region&(dq==0)&np.isfinite(sci)
    if np.count_nonzero(good)<.9*np.count_nonzero(sky_region):
        raise ValueError("Background reference absent")
    return ((sci-np.median(sci[good]))*pam)/exptime,dq

def weight_for(region,width):
    weight=region.astype(float)
    if width:
        we=np.argwhere(region)
        points=np.argwhere(~region)
        i,j=points.T
        dist=np.sqrt(np.min(np.sum((points[:,None,:]-we[None,:,:])**2,axis=2),axis=1))
        taper=(dist<width)
        weight[i[taper],j[taper]]=.5*(1+np.cos(np.pi*dist[taper]/width))
    return weight

def jumps(img,region,valid):
    left=region[:,:-1]!=region[:,1:]
    top=region[:-1,:]!=region[1:,:]
    rows=left&valid[:,:-1]&valid[:,1:]
    cols=top&valid[:-1,:]&valid[1:,:]
    return np.r_[np.diff(img,axis=1)[rows],np.diff(img,axis=0)[cols]]

def peaks(image,valid,region):
    c=image[1:-1,1:-1]
    sel=(region&valid)[1:-1,1:-1]&(c>.05*np.max(image[region&valid]))
    # Require the centre and all eight surrounding pixels to be valid.
    for y in (-1,0,1):
        for x in (-1,0,1):
            if y or x:
                sel &= valid[1+y:image.shape[0]-1+y,1+x:image.shape[1]-1+x]
                sel &= c>image[1+y:image.shape[0]-1+y,1+x:image.shape[1]-1+x]
    return int(np.count_nonzero(sel))

def score(image,ref,valid,ap,stem):
    s=float(np.sum(ref[ap]))
    if s<=0 or not np.all(valid[ap]):
        raise ValueError("Aperture denominator or support invalid")
    residual=image-ref
    edges=jumps(residual,stem,valid)
    core=(ns["rsq"]<=9)&valid
    if len(edges)<15 or not core.any():
        return {"status":"INCOMPLETE_BOUNDARY"}
    peak=max(float(np.max(ref[core])),1)
    return {"status":"OK","apertureRelativeError":float(np.sum(residual[ap])/s),
            "coreRmsRelativeToReferencePeak":float(np.sqrt(np.mean(residual[core]**2))/peak),
            "boundaryGradientRmsRelativeToReferencePeak":float(np.sqrt(np.mean(edges**2))/peak),
            "peakCount":peaks(image,valid,ap),"referencePeakCount":peaks(ref,valid,ap)}

trial=[]
skip=Counter()
configs=("long_only","core_only","trail_hard","trail_taper_two","trail_taper_three")
for pixel in cohort:
    st=ns["stamps"](np.asarray(pixel))
    ap,_=ns["region_for"](st,True,5,2,70000)
    stem,_=ns["region_for"](st,True,3,1,70000)
    if ap is None or stem is None:
        raise ValueError("Frozen aperture or trail absent")
    sky=ns["ring"]&~ap
    norm=[normalize(s,t,sky) for s,t in zip(st,ns["times"])]
    masks=dict(zip(configs,[np.zeros_like(stem,float),(ns["rsq"]<=9).astype(float),weight_for(stem,0),
                            weight_for(stem,2),weight_for(stem,3)]))
    for guide_idx, ref_idx in ((2,3),(3,2)):
        guide,gdq=norm[guide_idx]
        ref,rdq=norm[ref_idx]
        for long_idx in range(4,8):
            long,ldq=norm[long_idx]
            valid=(gdq==0)&(rdq==0)&(ldq==0)&np.isfinite(ref)&np.isfinite(guide)&np.isfinite(long)
            if not np.all(valid[ap]):
                skip["APERTURE_DQ"]+=1
                continue
            methods={}
            for key,weight in masks.items():
                if np.any((weight>0)&~valid):
                    methods[key]={"status":"REPLACEMENT_SUPPORT_DQ"}
                else:
                    methods[key]=score(long+(guide-long)*weight,ref,valid,ap,stem)
            trial.append({"pixel":pixel,"roots":[ns["ordered_ids"][i] for i in (guide_idx,ref_idx,long_idx)],
                          "methods":methods})
if len(trial)+sum(skip.values())!=32:
    raise ValueError("Missing comparisons")
common=[r for r in trial if all(m["status"]=="OK" for m in r["methods"].values())]
summary={}
for key in configs:
    rows=[r["methods"][key] for r in common]
    summary[key]={"allTrialStatusCounts":dict(Counter(r["methods"][key]["status"] for r in trial)),
                  "medianAbsoluteApertureRelativeError":float(np.median([abs(r["apertureRelativeError"]) for r in rows])) if rows else None,
                  "medianRelativeCoreRms":float(np.median([r["coreRmsRelativeToReferencePeak"] for r in rows])) if rows else None,
                  "medianRelativeBoundaryGradientRms":float(np.median([r["boundaryGradientRmsRelativeToReferencePeak"] for r in rows])) if rows else None,
                  "morePeaksThanReference":sum(r["peakCount"]>r["referencePeakCount"] for r in rows)}
report={"cohortSize":len(cohort),"numberOfComparisons":len(trial),"commonSupportComparisons":len(common),
        "skips":dict(skip),"summary":summary,"rows":trial,"scientificClosures":0,
        "scope":"Offline actual saturated-frame repair diagnostic. Short guide and scored short reference are different exposures with roles swapped. Repeats share four stars; nearest integer alignment with subpixel residuals. Peak-count differences are not a multiplicity truth label."}
(out/"repair-ledger.json").write_text(json.dumps(report,indent=2,sort_keys=True),encoding="utf-8")
print(json.dumps({"common":len(common),"summary":summary}))