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
floor=float(np.quantile(sci[valid],.999))
central=sci[1:-1,1:-1]
peaks=(central>floor)&valid[1:-1,1:-1]
for dy,dx in itertools.product((-1,0,1),repeat=2):
    if dy or dx:
        peaks &= central > sci[1+dy:sci.shape[0]-1+dy,1+dx:sci.shape[1]-1+dx]
y,x=np.nonzero(peaks)
bright=sorted(zip(y+1,x+1,strict=True),key=lambda p:(-float(sci[p]),p[0],p[1]))
candidate_xy=[r["positions"][anchor] for r in candidates if None not in r["positions"][anchor]]
control_points=[]
for j,i in bright:
    if any((i-x0)**2+(j-y0)**2<48**2 for x0,y0 in candidate_xy):
        continue
    if any((i-row["x"])**2+(j-row["y"])**2<48**2 for row in control_points):
        continue
    world=wcs.pixel_to_world_values(i,j)
    all_fluxes={key:aperture(prod,centroid(prod[2].world_to_pixel_values(*world))) for key,prod in short.items()}
    if not all(all_fluxes.values()):
        continue
    control_points.append({"x":int(i),"y":int(j),"half":int((i//256+j//256)%2),"fluxes":all_fluxes})
    if len(control_points)==160:
        break
calibration=[]
comparisons=[]
for split in (0,1):
    train=[r for r in control_points if r["half"]==split]
    held=[r for r in control_points if r["half"]!=split]
    factors={}
    summary={}
    for key in short:
        factors[key]={}
        if key==anchor:
            factors[key]={"8":1.0,"12":1.0}
            continue
        summary[key]={}
        for radius in ("8","12"):
            ratios=lambda rows:np.array([np.log(r["fluxes"][key][radius]/r["fluxes"][anchor][radius]) for r in rows])
            measured=len(train)>=15 and len(held)>=15
            scale=float(np.exp(np.median(ratios(train)))) if measured else None
            p95=float(np.quantile(np.abs(np.exp(ratios(held))/scale-1),.95)) if measured else None
            factors[key][radius]=scale
            summary[key][radius]={"scale":scale,"heldP95":p95,"passed":measured and p95<=.05}
    calibration.append({"split":split,"trainingControls":len(train),"heldControls":len(held),"scales":summary})
    for row in candidates:
        if not all(row["fluxes"].values()) or not all(v is not None for f in factors.values() for v in f.values()):
            continue
        errors={radius:float(max(abs(row["fluxes"][key][radius]/factors[key][radius]/row["fluxes"][anchor][radius]-1)
                    for key in short)) for radius in ("8","12")}
        comparisons.append({"candidate":row["id"],"split":split,"maxRelativeShortDifference":errors})
qualified=all(v["passed"] for split in calibration for per in split["scales"].values() for v in per.values())
print(json.dumps({"schema":settings["schema"],"protocolSha256":sha(plan_raw),
                  "selection":dict(selection),"components":candidates,"controlPoints":control_points,
                  "relativeCalibration":calibration,"matchedReferences":comparisons,
                  "calibrationQualified":qualified,"longFluxRecoveryMeasured":False,
                  "scientificClosure":False},indent=2,sort_keys=True,allow_nan=False))
