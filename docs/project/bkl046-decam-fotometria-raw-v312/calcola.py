from hashlib import sha256
from itertools import combinations
import json
import math
from pathlib import Path
import re
import statistics
import sys

ROOT=Path(__file__).parent
PRIOR=Path("O:/BKL046-DECam-raw-instcal-v311")
CENTERS=Path("O:/BKL046-DECam-M83-centratura-v298")

def require(test,reason):
    if not test:
        raise ValueError(reason)

def pinned(path,pin):
    data=Path(path).read_bytes()
    require(sha256(data).hexdigest()==pin,f"Pin differs: {path}")
    return data

def doc(path,pin):
    return json.loads(pinned(path,pin))

plan=doc(ROOT/"protocollo.json","822a7bc7d4130779a12c955808d59845c9e6394d3bb2ab0e81540f0dc32d4599")
geometry=doc(PRIOR/"riscontro.json",plan["geometrySha256"])
coords=doc(CENTERS/"riscontro.json",plan["centerReceiptSha256"])["fields"]["M83"]["measurements"]
source=CENTERS/"calcola.py"
code=pinned(source,"f57f720ca5720ad4c1febec72a1ba4743719a2fe2ee545633f9b3ab0e0aa0e63").decode().split("\nfields={}",1)
require(len(code)==2,"Pinned aperture helper boundary differs")
ctx={"__file__":str(source),"__name__":"pinned_helpers"}
exec(compile(code[0],str(source),"exec"),ctx)
images,aperture,np=ctx["images"],ctx["aperture"],ctx["np"]
fits=images["ctx"]["fits"]

def section(value):
    m=re.fullmatch(r"\[(\d+):(\d+),(\d+):(\d+)\]",value)
    require(m is not None,f"Unsupported FITS section {value!r}")
    x0,x1,y0,y1=map(int,m.groups())
    require(x0>=1 and y0>=1 and x1>=x0 and y1>=y0,"Invalid section extent")
    return slice(y0-1,y1),slice(x0-1,x1)

def reduce_amplifiers(data,header):
    a=section(header["DATASEC"])
    raw=data[a]
    out=np.full(raw.shape,np.nan)
    saturated=np.ones(raw.shape,dtype=bool)
    coverage=np.zeros(raw.shape,dtype=np.uint8)
    for k in ("A","B"):
        data_section=section(header["DATASEC"+k])
        bias_section=section(header["BIASSEC"+k])
        signal=data[data_section].astype(float)
        overscan=data[bias_section].astype(float)
        offset0,offset1=[slice(q.start-p.start,q.stop-p.start) for p,q in zip(a,data_section,strict=True)]
        require(bias_section[0]==data_section[0] and signal.shape[0]==overscan.shape[0] and np.isfinite(overscan).all(),
                "Overscan rows or samples differ")
        idx=(offset0,offset1)
        out[idx]=signal-np.median(overscan,axis=1)[:,None]
        saturated[idx]=signal>=float(header["SATURAT"+k])
        coverage[idx]+=1
    require((coverage==1).all(),"Amplifier DATASEC coverage differs")
    return out,saturated

def summarize_drift(arm,visits,stars,measurements):
    values=[]
    by_visit={}
    for first,second in combinations(visits,2):
        pairs={}
        for a,b in combinations(stars,2):
            u,v,w,x=[measurements[j][s][arm] for j,s in ((first,a),(first,b),(second,a),(second,b))]
            value=-2.5*math.log10(w/x)+2.5*math.log10(u/v)
            pairs[f"{a}/{b}"]=value
            values.append(abs(value))
        by_visit[f"{first}/{second}"]=pairs
    return {"count":len(values),"maxAbsoluteMag":max(values),"medianAbsoluteMag":statistics.median(values),"valuesByVisit":by_visit}

master_path=Path("O:/BKL046-DECam-flat-provenienza-v308/m83-S12.fits")
pinned(master_path,plan["masterSubsetSha256"])
with fits.open(master_path,memmap=False) as handle:
    flat=handle["S12"].data.astype(float)
fx,fy=geometry["masterToInstCalOffsetDxDyZeroBased"]
require((fx,fy)==(3,3) and geometry["rawPairsSupported"]==3,"Placement does not cover all visits")
measurements={}
for visit,targets in coords.items():
    record=geometry["results"][visit]
    require(record["status"]=="PLACEMENT_SUPPORTED","Visit not supported")
    raw_path=PRIOR/(visit.rsplit("_",1)[1]+"-S12.fits")
    pinned(raw_path,record["rawSha256"])
    with fits.open(raw_path,memmap=False) as raw:
        require(raw[0].header["EXPNUM"]==record["identity"]["EXPNUM"],"Raw exposure different")
        h=raw["S12"]
        active,sat=reduce_amplifiers(h.data,h.header)
    dx,dy,flip_x,flip_y=record["rawPlacement"]
    require(not (flip_x or flip_y),"Unexpected raw orientation")
    with images["opened"](visit,"dq") as dq:
        require(dq[0].header["EXPNUM"]==record["identity"]["EXPNUM"],"Other DQ exposure")
        dq_arr=dq["S12"].data
    h,w=dq_arr.shape
    signal=active[dy:dy+h,dx:dx+w].copy()
    raw_saturation=sat[dy:dy+h,dx:dx+w]
    require(signal.shape==dq_arr.shape and raw_saturation.shape==dq_arr.shape,"Mapped raw crop differs")
    master_support=np.full(signal.shape,np.nan)
    fh,fw=flat.shape
    master_support[fy:fy+fh,fx:fx+fw]=flat
    common=np.isfinite(signal)&np.isfinite(master_support)&(master_support>0)&(dq_arr==0)&~raw_saturation
    corrected=np.divide(signal,master_support,out=np.full_like(signal,np.nan),where=common)
    flags=(~common).astype(np.uint8)
    items={}
    for sid,pos in targets.items():
        xy=np.array(pos["gaiaCenter"])
        a,reason_a=aperture["measure"](signal,flags,xy)
        b,reason_b=aperture["measure"](corrected,flags,xy)
        if a is None or b is None:
            items[sid]={"status":"UNAVAILABLE","rawReason":reason_a,"flatReason":reason_b}
            continue
        raw_flux=a["largeFluxDetectorUnits"]
        flat_flux=b["largeFluxDetectorUnits"]
        items[sid]={"status":"OK","overscanOnly":raw_flux,"overscanAndMaster":flat_flux,
                    "instcal":pos["fluxes"]["gaia_primary"],"flatMinusRawFraction":flat_flux/raw_flux-1}
    measurements[visit]=items
visits=sorted(measurements)
stars=sorted(set.intersection(*(set(v) for v in measurements.values())))
require(len(stars)==4 and len(visits)==3,"Original cohort differs")
complete=all(row["status"]=="OK" for v in measurements.values() for row in v.values())
arms=("overscanOnly","overscanAndMaster","instcal")
summary={name:summarize_drift(name,visits,stars,measurements) for name in arms} if complete else {}
report={"schema":plan["schema"], "measurements":measurements,"completeCohort":complete,"summary":summary,
        "instcalModified":False,"scientificClosures":0}
with (ROOT / sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
