from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys

base,out,packages=map(Path,sys.argv[1:])
sys.path.insert(0,str(packages))
import numpy as np
from astropy.io import fits

products=json.loads((base/"fits-manifest.json").read_bytes())
ids=("j6ko02hlq","j6ko02hmq","j6ko02huq","j6ko02hvq")
if {p["root"] for p in products}!=set(ids) or len(products)!=4:
    raise ValueError("Unexpected product selection")
frames={}
for item in products:
    path=base/item["file"]
    with path.open("rb") as file:
        if file_digest(file,"sha256").hexdigest()!=item["sha256"]:
            raise ValueError(f"{path.name} hash")
    with fits.open(path,memmap=False) as image:
        p=image[0].header
        sci=image["SCI",1]
        if p["PROPOSID"]!=9560 or p["CCDGAIN"]!=2 or p["CCDAMP"]!="A" or int(sci.header["CCDCHIP"])!=1:
            raise ValueError("Unexpected subarray calibration")
        frames[item["root"]]=(sci.data.astype(np.float64),image["DQ",1].data.astype(np.uint16),
                              {k:p.get(k) for k in ("EXPTIME","SATUFILE","CAL_VER","DQICORR","CCDTAB","ATODGNA")})
frames=[frames[key] for key in ids]
if [f[2]["EXPTIME"] for f in frames]!=[12,12,120,120]:
    raise ValueError("Unexpected exposure times")

reference=frames[0][0]
ref_core=reference[25:-25,25:-25]
mask=np.isfinite(ref_core)&(ref_core>=800)&(ref_core<=50000)
for dy in (-1,0,1):
    for dx in (-1,0,1):
        if dx or dy:
            mask &= ref_core>reference[25+dy:reference.shape[0]-25+dy,25+dx:reference.shape[1]-25+dx]
ybase,xbase=np.nonzero(mask)
coords=np.column_stack([xbase+25,ybase+25])
gy,gx=np.mgrid[-2:3,-2:3]

def recenter(frame,predicted, radius):
    image,dq,_=frame
    x,y=np.rint(predicted).astype(int)
    patch=image[y-radius:y+radius+1,x-radius:x+radius+1]
    iy,ix=np.unravel_index(np.argmax(patch),patch.shape)
    px,py=x+ix-radius,y+iy-radius
    return px,py

def centroid(frame,x,y):
    image,flags,_=frame
    stamp=image[y-2:y+3,x-2:x+3]
    if np.any(flags[y-2:y+3,x-2:x+3]) or stamp[2,2]<500 or stamp[2,2]>50000:
        return None
    bg=np.median(image[y-6:y+7,x-6:x+7])
    w=np.maximum(stamp-bg,0)
    if w.sum()<=0:
        return None
    return np.array([x+(w*gx).sum()/w.sum(),y+(w*gy).sum()/w.sum()])

def estimate(frame,frame_index):
    offsets=[]
    hold=[]
    for i,(x,y) in enumerate(coords):
        if frame_index>=2 and reference[y,x]>4500:
            continue
        a=centroid(frames[0],x,y)
        px,py=recenter(frame,(x,y),3)
        b=centroid(frame,px,py)
        if a is not None and b is not None:
            offsets.append(b-a)
            hold.append(i%3==0)
    o=np.asarray(offsets); h=np.asarray(hold,dtype=bool)
    if min(h.sum(),(~h).sum())<12:
        raise ValueError("Insufficient independent anchors")
    train=o[~h]
    med=np.median(train,axis=0)
    train=train[np.linalg.norm(train-med,axis=1)<.75]
    med=np.median(train,axis=0)
    residual=np.linalg.norm(o[h]-med,axis=1)
    p90=float(np.quantile(residual,.9))
    if len(train)<20 or p90>.6:
        raise ValueError(f"Unqualified registration {p90}, {len(train)}")
    return med, {"translationPx":list(med),"heldOut":len(residual),"heldOutP90Px":p90,"train":len(train)}

motions=[(np.zeros(2),None)]+[estimate(frame,k) for k,frame in enumerate(frames[1:],1)]
radii=[75000,80000,85000]

def sample(frame, xy):
    image,dq,_=frame
    x,y=np.rint(xy).astype(int)
    long=image[y-16:y+17,x-4:x+5]
    flag=dq[y-16:y+17,x-4:x+5]
    local=long[13:20,1:8]
    peak=float(local.max())
    p=[]
    for threshold in radii:
        best=0
        for c in range(2,7):
            high=(long[:,c]>=threshold)&(flag[:,c]==0)
            for row in np.flatnonzero(high[14:19])+14:
                low=high_end=row
                while low and high[low-1]:
                    low-=1
                while high_end+1<len(high) and high[high_end+1]:
                    high_end+=1
                best=max(best,high_end-low+1)
        p.append(best)
    return {"peak":peak,"strictCoreDq":int(np.bitwise_or.reduce(flag[14:19,2:7].ravel())),
            "highColumnRuns":[int(i) for i in p]}

rows=[]
status=Counter()
for x,y in coords:
    measured=[sample(frame,np.array([x,y])+motion[0]) for frame,motion in zip(frames,motions)]
    short=measured[:2]; long=measured[2:]
    if any(s["strictCoreDq"] or not 800<=s["peak"]<=50000 for s in short):
        key="SHORT_CORE_REJECTED"
    elif abs(short[0]["peak"]/short[1]["peak"]-1)>.15:
        key="SHORT_PEAKS_DISAGREE"
    elif all(s["peak"]>=10000 for s in short) and all(80000<=l["peak"]<98000 and l["highColumnRuns"][1]>=2 for l in long):
        key="REPEATED_COLUMN_PLATEAU_CANDIDATE"
    elif all(s["peak"]<=6000 for s in short) and all(l["peak"]<65000 and not l["strictCoreDq"] for l in long):
        key="UNSATURATED_CONTROL"
    else:
        key="INDETERMINATE"
    status[key]+=1
    rows.append({"referencePixel":[int(x),int(y)],"status":key,"exposures":dict(zip(ids,measured))})
result={"inputSha256ByRoot":{r["root"]:r["sha256"] for r in products},"frames":{k:f[2] for k,f in zip(ids,frames)},
        "registration":{k:m[1] for k,m in zip(ids,motions)},"counts":dict(status),
        "sources":rows,"scientificClosures":0,
        "scope":"Repeatable high-signal column plateaux in DQ-clean SCI pixels. Morphology-only candidates; no instrument saturation map, RAW ADC provenance or aperture flux comparison."}
(out/"plateau-ledger.json").write_text(json.dumps(result,indent=2,sort_keys=True),encoding="utf-8")
print(json.dumps({"counts":dict(status),"registration":result["registration"]}))