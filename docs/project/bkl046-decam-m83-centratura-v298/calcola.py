from hashlib import sha256
from itertools import combinations
import json
import math
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).parent
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np

def pinned(path, pin):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path}")
    return raw

def execute(code, path, ns):
    ns.update(__file__=str(path), __name__="pinned_helper")
    exec(compile(code, str(path), "exec"), ns)
    return ns

plan=json.loads(pinned(ROOT/"protocollo.json","4a812199f44645767f3fef420e914b076daa0786f3f5381e372d178172c81816"))
v296 = Path("O:/BKL046-DECam-XP-esterno-indipendente-v296")
baseline=json.loads(pinned(v296/"riscontro.json",plan["baselineReportSha256"]))
contrast=json.loads(pinned("O:/BKL046-DECam-XP-contrasti-ccd-v297/riscontro.json",plan["contrastReportSha256"]))
prior=Path("O:/BKL046-DECam-controlli-indipendenti-v1")
frozen=json.loads(pinned(prior/"coppie-congelate.json","6fbe70add204ae59227ff40582a84be48b3d583bed6be35339dcbeba5e7e2853"))
code=pinned(v296/"calcola.py","dd18283ea81b9b9c133d74004e83cf15dc8f87346a5192af2827f51668be4cf1").decode()
helpers=code.split("\np = prior/",1)[1].split("\ndef metrics",1)[0]
scope=execute("p = prior/"+helpers,v296/"calcola.py",{"prior":prior,"pinned":pinned,"execute":execute,"frozen":frozen,"Path":Path})
images, aperture=scope["images"],scope["aperture"]

def fluxes(image,quality,xy,sat):
    phot,reason=aperture["measure"](image,quality,xy)
    if phot is None:
        return None,reason
    x,y=np.rint(xy).astype(int)
    gx,gy=np.meshgrid(np.arange(x-6,x+7),np.arange(y-6,y+7))
    dx,dy=np.maximum(abs(gx-xy[0])-.5,0),np.maximum(abs(gy-xy[1])-.5,0)
    if np.any(image[gy,gx][dx**2+dy**2<25]>=sat):
        return None,"saturation"
    return phot,None

def centroid(image,quality,xy,level):
    x,y=np.rint(xy).astype(int)
    gx,gy=np.meshgrid(np.arange(x-4,x+5),np.arange(y-4,y+5))
    core=(gx-xy[0])**2+(gy-xy[1])**2 < 3.5**2
    gx,gy=gx[core],gy[core]
    values=image[gy,gx]
    if not(np.isfinite(values).all() and (quality[gy,gx]==0).all()):
        return None,"centroid_DQ_or_nonfinite"
    w=np.maximum(values.astype(float)-level,0.)
    if not w.sum()>0:
        return None,"centroid_nonpositive"
    center=np.array([np.dot(gx,w)/w.sum(),np.dot(gy,w)/w.sum()])
    if np.linalg.norm(center-xy)>2:
        return None,"centroid_shift_exceeds_limit"
    return center,None

def both(phot):
    if phot is None:
        return [None,None]
    primary=phot["largeFluxDetectorUnits"]
    return [primary,primary*(1+phot["largeFluxFractionalShift"])]

def delta(first,second,a,b):
    return -2.5*math.log10(second[a]/second[b])+2.5*math.log10(first[a]/first[b])

fields={}
methods=("gaia_primary","gaia_alternate","centroid_primary","centroid_alternate")
for field,group in frozen["fields"].items():
    cat=images["catalog"](field)
    lookup={str(int(k)):i for i,k in enumerate(cat["source_id"])}
    visits=group["visits"]
    targets={k for k in baseline["fields"][field]["visits"][visits[0]]["methods"]["referenceAtmosphere"]["pooled"]["residualsMag"]}
    stars=sorted({str(r[c]) for r in group["pairs"] if r["ccd"]=="S12" for c in ("blue","red")} & targets)
    if len(stars)!=contrast["fields"][field]["S12"]["stars"] or len(stars)!=4:
        raise ValueError("S12 cohort differs")
    measurements={}
    for v in visits:
        with images["opened"](v,"sci") as sci,images["opened"](v,"dq") as dq:
            if sci[0].header["EXPNUM"]!=dq[0].header["EXPNUM"]:
                raise ValueError("SCI/DQ mismatch")
            _,world=images["skies"](cat,sci[0].header)
            chip=sci["S12"]
            image,quality=chip.data,dq["S12"].data
            sat=min(chip.header[k] for k in ("SATURATA","SATURATB"))
            wcs=images["wcs"](chip.header)
            measurements[v]={}
            for sid in stars:
                xy=np.array(wcs.world_to_pixel(world[lookup[sid]]))
                phot,reason=fluxes(image,quality,xy,sat)
                ref=baseline["fields"][field]["visits"][v]["measurements"][sid]["flux"]
                if phot is None or phot["largeFluxDetectorUnits"]!=ref:
                    raise ValueError("Baseline pixel flux differs")
                center,reason=centroid(image,quality,xy,phot["localBackground"][0])
                new_phot=None
                shift=None
                if center is not None:
                    shift=float(np.linalg.norm(center-xy))
                    new_phot,reason=fluxes(image,quality,center,sat)
                measurements[v][sid]={"centroidFailure":reason,"shiftPixels":shift,"gaiaCenter":xy.tolist(),
                    "centroid":None if center is None else center.tolist(),"fluxes":dict(zip(methods,both(phot)+both(new_phot),strict=True))}
    outcome={}
    for method in methods:
        vflux={v:{s:measurements[v][s]["fluxes"][method] for s in stars} for v in visits}
        missing=sum(x is None for d in vflux.values() for x in d.values())
        if missing:
            outcome[method]={"missing":missing}
            continue
        change={}
        for v1,v2 in combinations(visits,2):
            absolute=[abs(delta(vflux[v1],vflux[v2],a,b)) for a,b in combinations(stars,2)]
            change[f"{v1}/{v2}"]={"maxAbsoluteMag":max(absolute),"medianAbsoluteMag":statistics.median(absolute)}
        outcome[method]={"compared":True,"pairs":change,"maxAbsoluteMag":max(c["maxAbsoluteMag"] for c in change.values())}
    original=max(c["summary"]["maxAbsoluteMag"] for c in contrast["fields"][field]["S12"]["doubleDifference"].values())
    if not math.isclose(original,outcome["gaia_primary"]["maxAbsoluteMag"],abs_tol=1e-12):
        raise ValueError("Original contrast differs")
    fields[field]={"completeStars":len(stars),"measurements":measurements,"outcome":outcome,"baselineVerified":True}
report={"schema":plan["schema"],"fields":fields,"scientificClosures":0}
with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
