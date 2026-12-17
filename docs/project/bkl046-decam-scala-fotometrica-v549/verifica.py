import hashlib
import itertools
import json
import sys
import warnings
from collections import Counter
from pathlib import Path

here=Path(__file__).parent
root=here.parent
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS

plan_raw=(here/"protocollo.json").read_bytes()
settings=json.loads(plan_raw)
settings.update({"longVisit":"c4d_210309_091435","anchorShortArchiveMd5":"53008351b0d57ffe56e34f77b0b6ec37"})
sha=lambda data:hashlib.sha256(data).hexdigest()


def read(path,pin):
    data=path.read_bytes()
    if sha(data)!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def open_pair(paths,chip):
    with fits.open(paths[0],memmap=False) as image,fits.open(paths[1],memmap=False) as mask:
        keys=("DATE-OBS","EXPNUM","EXPTIME","OBSID","FILTER")
        if any(image[0].header[k]!=mask[0].header[k] for k in keys):
            raise ValueError("SCI / DQ identity differs")
        sci=np.array(image[chip].data,dtype=np.float32)
        dq=np.array(mask[chip].data)
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=FITSFixedWarning)
            wcs=WCS(image[chip].header,naxis=2)
    if sci.shape!=dq.shape:
        raise ValueError("SCI / DQ shape differs")
    return sci,dq,wcs


def components(dq):
    y,x=np.nonzero(dq==3)
    remaining=set(zip(y.tolist(),x.tolist(),strict=True))
    offsets=[(dy,dx) for dy,dx in itertools.product((-1,0,1),repeat=2) if dy or dx]
    while remaining:
        first=min(remaining)
        remaining.remove(first)
        component=[first]
        for j,i in component:
            for dy,dx in offsets:
                if (q:=(j+dy,i+dx)) in remaining:
                    remaining.remove(q)
                    component.append(q)
        yield np.array(component,dtype=int)


def centroid(row):
    x,y=row
    return float(x),float(y)


def aperture(product,position):
    sci,dq,_=product
    x,y=map(float,position)
    if not np.isfinite(x+y) or not (32<=x<sci.shape[1]-32 and 32<=y<sci.shape[0]-32):
        return None
    i,j=int(round(x)),int(round(y))
    off=np.arange(-3,4)
    dy,dx=np.meshgrid(off,off,indexing="ij")
    inner=dx*dx+dy*dy<=9
    local=sci[j+dy,i+dx]
    valid=inner&(dq[j+dy,i+dx]==0)&np.isfinite(local)
    if not valid.any():
        return None
    q=np.unravel_index(np.argmax(np.where(valid,local,-np.inf)),local.shape)
    i,j=i+int(dx[q]),j+int(dy[q])
    yy,xx=np.indices((49,49))-24
    distance=xx*xx+yy*yy
    stamp=sci[j+yy,i+xx].astype(np.float64)
    good=(dq[j+yy,i+xx]==0)&np.isfinite(stamp)
    annulus=(distance>=16*16)&(distance<=24*24)
    if int((annulus&good).sum()) < .9*int(annulus.sum()):
        return None
    sky=float(np.median(stamp[annulus&good]))
    fluxes={}
    for radius in (8,12):
        disk=distance<=radius*radius
        if not good[disk].all():
            return None
        total=float(np.sum(stamp[disk]-sky))
        if total<=0:
            return None
        fluxes[str(radius)]=total
    return fluxes


up=root/"BKL046-DECam-S12-riferimenti-52s-v547"
receipt=json.loads(read(up/"riscontro-fits.json","2ccd3f1489bb0be5213947de52105800834792f5eb591f9d10f556613ae48489"))
short={}
for item in receipt["results"]:
    md5=item["archiveMd5"]
    chip=item["chip"]
    paths=[]
    for role in ("sci","dq"):
        p=up/md5/f"short-{chip}-{role}.fits"
        read(p,item["shortProducts"][role]["sha256"])
        paths.append(p)
    short[md5]=open_pair(paths,chip)
anchor=settings["anchorShortArchiveMd5"]
obs=root/"BKL046-DECam-bordi-holdout-FITS-v519"
rec=json.loads(read(obs/"acquisizione.json","95be935b891b20aaa8f2c5ed5d400be6490ab5590ea91d4e60620ef389efeafe"))
long_paths=[]
for role in ("sci","dq"):
    row=rec["visits"][settings["longVisit"]][role]
    p=obs/row["file"]
    read(p,row["sha256"])
    long_paths.append(p)
_, long_dq, long_wcs=open_pair(long_paths,"S12")
rows,cols=long_dq.shape
selection=Counter()
candidates=[]
for comp in components(long_dq):
    selection["allDq3Components"]+=1
    y,x=comp.T
    dx=np.minimum(x,cols-1-x)
    dy=np.minimum(y,rows-1-y)
    dist=np.minimum(dx,dy)
    region=(dist>=256)|((dist>=16)&(dist<64)&~((dx<96)&(dy<96)))
    if len(comp)<3 or np.ptp(x)+1>32 or np.ptp(y)+1>32 or not region.all():
        selection["sizeOrRegionExcluded"]+=1
        continue
    world=long_wcs.pixel_to_world_values(float(np.mean(x)),float(np.mean(y)))
    positions={key:centroid(prod[2].world_to_pixel_values(*world)) for key,prod in short.items()}
    measures={key:aperture(short[key],pos) for key,pos in positions.items()}
    candidates.append({"id":len(candidates)+1,"saturatedPixels":len(comp),
                       "longCentroid":[float(np.mean(x)),float(np.mean(y))],
                       "positions":{k:[float(i) if np.isfinite(i) else None for i in v] for k,v in positions.items()},"fluxes":measures})

sci,dq,wcs=short[anchor]
valid=(dq==0)&np.isfinite(sci)
distribution=sci[valid]
center=float(np.median(distribution))
sigma=float(1.4826*np.median(np.abs(distribution-center)))
floors={"v548Percentile":float(np.quantile(distribution,.999)),
        "backgroundSensitivity":center+8*sigma}
candidate_xy=[r["positions"][anchor] for r in candidates if None not in r["positions"][anchor]]
out={}

def collect(key, floor):
    core=sci[1:-1,1:-1]
    peaks=(core>floor)&valid[1:-1,1:-1]
    for dy,dx in itertools.product((-1,0,1),repeat=2):
        if dy or dx:
            peaks &= core>sci[1+dy:sci.shape[0]-1+dy,1+dx:sci.shape[1]-1+dx]
    py,px=np.nonzero(peaks)
    ordered=sorted(zip(py+1,px+1,strict=True),key=lambda p:(-float(sci[p]),p[0],p[1]))
    points=[]
    counts=Counter()
    for j,i in ordered:
        counts["scanned"]+=1
        if any((i-x0)**2+(j-y0)**2<48**2 for x0,y0 in candidate_xy):
            counts["candidateExclusion"]+=1
            continue
        if any((i-c["x"])**2+(j-c["y"])**2<48**2 for c in points):
            counts["spacingExclusion"]+=1
            continue
        origin=aperture(short[anchor],(i,j))
        if origin is None:
            counts["anchorUnsupported"]+=1
            continue
        world=wcs.pixel_to_world_values(i,j)
        position=centroid(short[key][2].world_to_pixel_values(*world))
        target=aperture(short[key],position)
        if target is None:
            counts["otherUnsupported"]+=1
            continue
        points.append({"x":int(i),"y":int(j),"half":int((i//256+j//256)%2),
                       "ratios":{radius:target[radius]/origin[radius] for radius in ("8","12")}})
        if len(points)==160:
            break
    return points,counts


for method,floor in floors.items():
    pairs=[]
    for key in short:
        if key==anchor:
            continue
        points,counts=collect(key,floor)
        fits=[]
        for split in (0,1):
            train=[r for r in points if r["half"]==split]
            held=[r for r in points if r["half"]!=split]
            radii={}
            for radius in ("8","12"):
                if len(train)<15 or len(held)<15:
                    radii[radius]={"scale":None,"heldP95":None,"passed":False}
                    continue
                scale=float(np.exp(np.median(np.log([r["ratios"][radius] for r in train]))))
                held_p95=float(np.quantile([abs(r["ratios"][radius]/scale-1) for r in held],.95))
                radii[radius]={"scale":scale,"heldP95":held_p95,"passed":held_p95<=.05}
            fits.append({"split":split,"training":len(train),"held":len(held),"radii":radii})
        qualified=all(cell["passed"] for fit in fits for cell in fit["radii"].values())
        comparisons=[]
        for row in candidates:
            a,b=row["fluxes"][anchor],row["fluxes"][key]
            if not (a and b):
                continue
            errors={str(fit["split"]):{rad:(abs(b[rad]/a[rad]/cell["scale"]-1)
                        if cell["scale"] is not None else None) for rad,cell in fit["radii"].items()}
                    for fit in fits}
            comparisons.append({"component":row["id"],"errors":errors,"qualifiedScale":qualified})
        pairs.append({"archiveMd5":key,"controls":len(points),"controlPoints":points,
                      "selection":dict(counts),"relativeCalibration":fits,
                      "calibrationQualified":qualified,"comparisonCandidates":comparisons})
    out[method]={"peakFloor":floor,"pairs":pairs}
print(json.dumps({"schema":"BKL046_DECAM_PAIRWISE_PHOTOMETRIC_SCALE_V1","protocolSha256":sha(plan_raw),
                  "results":out,"longFluxRecoveryMeasured":False,"scientificClosure":False},
                  indent=2,sort_keys=True,allow_nan=False))
