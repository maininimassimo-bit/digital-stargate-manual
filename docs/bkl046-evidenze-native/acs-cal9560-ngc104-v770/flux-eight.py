from collections import Counter
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys

base, selection_file, raw_check, pam_file, packages, out, extra, growth_file=map(Path,sys.argv[1:])
sys.path.insert(0,str(packages))
import numpy as np
from astropy.io import fits

def data(path, expected):
    value=path.read_bytes()
    if sha256(value).hexdigest()!=expected:
        raise ValueError(f"{path.name} pin mismatch")
    return json.loads(value)

baseline=data(selection_file,"3d52eaa8c6de6eee8c53fea4088b249ca2e5eb3b089441fe0df16e50573ecd0a")
raw=data(raw_check,"c69c0b9da163e305816efef780434544b1f062630c70bb128cda07edc9d9960b")
pins={r["root"]:r for r in data(base/"fits-manifest.json","6ae76c59202eb6993b78bbd94444a63172d8b8f9ce00996e45f7e3cf1b626ae5")}
ids=("j6ko02hlq","j6ko02hmq","j6ko02huq","j6ko02hvq")
raw_candidates={tuple(s["referencePixel"]) for s in raw["candidates"] if s["adjacentRawHighSignalInBothLongs"]}
if len(raw_candidates)!=7 or set(pins)!=set(ids):
    raise ValueError("Frozen cohort/input mismatch")
with pam_file.open("rb") as source:
    if file_digest(source,"sha256").hexdigest()!="025d0f14433531e68eb855f478d3728b6ed4a345dbfd2afb71277140baa31f9c":
        raise ValueError("PAM pin mismatch")
with fits.open(pam_file,memmap=False) as ff:
    full_pam=ff[0].data.astype(np.float64)

def load(root,exposure):
    row=pins[root]
    path=base/row["file"]
    with path.open("rb") as reader:
        if file_digest(reader,"sha256").hexdigest()!=row["sha256"]:
            raise ValueError("Input exposure digest differs")
    with fits.open(path,memmap=False) as ff:
        if ff[0].header["ROOTNAME"].lower()!=root or ff[0].header["EXPTIME"]!=exposure:
            raise ValueError("Input exposure identity differs")
        sci=ff["SCI",1]; h=sci.header
        if h["LTM1_1"]!=1 or h["LTM2_2"]!=1 or int(h["CCDCHIP"])!=1:
            raise ValueError("Pixel origin mapping ambiguous")
        dx,dy=-h["LTV1"],-h["LTV2"]
        if (dx,dy)!=(1534,512) or sci.data.shape!=(1024,1024):
            raise ValueError("Unexpected subarray geometry")
        pam=full_pam[int(dy):int(dy)+1024,int(dx):int(dx)+1024]
        return sci.data.astype(np.float64),ff["DQ",1].data.astype(np.uint16),ff["ERR",1].data.astype(np.float64),pam


repeat=data(extra/"fits-manifest.json","913a124fcdc927b7b10e11dce75b81ce0d76a6820f1df27a6ef9deb967321765")
shortest=("j6ko02jfq","j6ko02jgq")
long_add=("j6ko02hwq","j6ko02hxq")
ordered_ids=shortest+ids+long_add
times=np.array([1.2,1.2,12,12,120,120,120,120])
if {p["root"] for p in repeat}!=set(shortest+long_add) or len(repeat)!=4:
    raise ValueError("Added exposure quartet mismatch")
for p in repeat:
    pins[p["root"]]=p|{"file":str((extra/p["file"]).resolve())}
growth=data(growth_file,"a75d30a7465f501e549c5a4e762a31f60faf5839dcbc251c09e104539fbf92b4")
if tuple(growth["orderedExposureIds"])!=ordered_ids:
    raise ValueError("Growth ledger order mismatch")
frames=[load(k,t) for k,t in zip(ordered_ids,times)]
motions=[np.asarray(growth["registration"][root]["translationPx"] if growth["registration"][root] else [0,0]) for root in ordered_ids]

side=22
yy,xx=np.mgrid[-side:side+1,-side:side+1]
rsq=xx**2+yy**2
ring=(rsq>=13**2)&(rsq<=20**2)
sector=np.floor((np.arctan2(yy,xx)+np.pi)*(8/(2*np.pi))).astype(int)%8

def stamps(point):
    result=[]
    for frame,motion in zip(frames,motions):
        x,y=np.rint(point+motion).astype(int)
        result.append(tuple(a[y-side:y+side+1,x-side:x+side+1] for a in frame))
    if any(a.shape!=(2*side+1,2*side+1) for frame in result for a in frame):
        raise ValueError("Frozen source lacks edge clearance")
    return result

def region_for(stamps, saturation_proxy, radius, collar, threshold):
    region=rsq<=radius**2
    if not saturation_proxy:
        return region,0
    union=np.zeros_like(region)
    for sci,_,_,_ in stamps[4:]:
        above=sci>=threshold
        for col in range(side-2,side+3):
            for seed in np.flatnonzero(above[side-3:side+4,col])+side-3:
                start=end=seed
                while start>0 and above[start-1,col]:
                    start-=1
                while end<2*side and above[end+1,col]:
                    end+=1
                if end-start+1>=2:
                    union[start:end+1,col]=True
    if not union.any():
        return None,0
    if np.any(np.abs(yy[union])>=side-collar):
        return None,int(union.sum())
    for y,x in zip(*np.nonzero(union)):
        region[y-collar:y+collar+1,x-collar:x+collar+1]=True
    return region,int(union.sum())

def photometry(stamp, region):
    sci,dq,err,pam=stamp
    if np.any(dq[region]):
        return None,"DQ_IN_APERTURE"
    good=ring&~region&(dq==0)&np.isfinite(sci)
    if np.count_nonzero(good)<.9*np.count_nonzero(ring):
        return None,"BACKGROUND"
    background=sci[good]
    sky=float(np.median(background))
    blocks=sector[good]
    medians=np.array([np.median(background[blocks!=k]) for k in range(8)])
    sky_error=float(np.sqrt((7/8)*np.sum((medians-medians.mean())**2)))
    value=float(np.sum((sci[region]-sky)*pam[region]))
    variance=float(np.sum((err[region]*pam[region])**2)+(sky_error*pam[region].sum())**2)
    if value<=0 or variance<=0 or not np.isfinite(value+variance):
        return None,"NONFINITE_OR_NONPOSITIVE"
    return (value,float(np.sqrt(variance))),"OK"

def measure(stamps, saturation_proxy, radius, collar, threshold):
    region,count=region_for(stamps,saturation_proxy,radius,collar,threshold)
    if region is None:
        return {"status":"MISSING_OR_TRUNCATED_COLUMN_COMPONENT"}
    values=[photometry(s,region) for s in stamps]
    if any(v is None for v,_ in values):
        return {"status":"APERTURE_REJECTED","exposureStatuses":[t for _,t in values]}

    flux=np.asarray([v[0] for v,_ in values])/times
    error=np.asarray([v[1] for v,_ in values])/times
    m12,s12=flux[2:4].mean(),np.linalg.norm(error[2:4])/2
    m120,s120=flux[4:].mean(),np.linalg.norm(error[4:])/4
    m1,s1=flux[:2].mean(),np.linalg.norm(error[:2])/2
    ratio=float(m120/m12)
    return {"status":"OK","aperturePixels":int(region.sum()),"unionColumnPixels":count,
            "fluxPerSecond":flux.tolist(),"conditionalSigmaPerSecond":error.tolist(),
            "longOver12s":ratio,"s12Over1p2s":float(m12/m1),
            "conditionalSigmaLongOver12s":float(ratio*np.hypot(s12/m12,s120/m120)),
            "conditionalSigma12sOver1p2s":float((m12/m1)*np.hypot(s12/m12,s1/m1)),
            "relativeRangeFourLongs":float(np.ptp(flux[4:])/m120)}


rows=[]
for row in baseline["sources"]:
    pos=tuple(row["referencePixel"])
    if pos not in raw_candidates and row["status"]!="UNSATURATED_CONTROL":
        continue
    candidate=pos in raw_candidates
    cutouts=stamps(np.asarray(pos))
    variants=[measure(cutouts,candidate,5,2,70000)]
    if candidate:
        variants.extend([measure(cutouts,candidate,6,3,65000),measure(cutouts,candidate,5,2,75000)])
    rows.append({"referencePixel":pos,"group":"REPEATED_COLUMN_CANDIDATE" if candidate else "CONTROL",
                 "measurements":variants})

summary={}
for group in ("REPEATED_COLUMN_CANDIDATE","CONTROL"):
    subset=[r["measurements"][0] for r in rows if r["group"]==group]
    accepted=[r for r in subset if r["status"]=="OK"]
    ratios=[r["longOver12s"] for r in accepted]
    summary[group]={"count":len(subset),"statusCounts":dict(Counter(r["status"] for r in subset)),
                    "ratios":ratios if group=="REPEATED_COLUMN_CANDIDATE" else None,
                    "medianRatio":float(np.median(ratios)) if ratios else None,
                    "p90DeviationFromOne":float(np.quantile(np.abs(np.asarray(ratios)-1),.9)) if ratios else None}
result={"summary":summary,"rows":rows,"scientificClosures":0,
        "exposureOrder":ordered_ids,"apertures":[{"coreRadius":5,"collar":2,"columnThresholdElectrons":70000},
                     {"coreRadius":6,"collar":3,"columnThresholdElectrons":65000},
                     {"coreRadius":5,"collar":2,"columnThresholdElectrons":75000}],
        "scope":"Two 1.2 s, two 12 s and four 120 s observations from one visit, with one common aperture per source and configuration. No shutter-timing correction. Column morphology is a proxy for detector saturation, without an applicable saturation map or a deblending completeness guarantee."}
(out/"flux-ledger.json").write_text(json.dumps(result,indent=2,sort_keys=True),encoding="utf-8")
print(json.dumps(summary))