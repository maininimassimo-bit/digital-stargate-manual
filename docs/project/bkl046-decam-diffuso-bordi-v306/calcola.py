from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).parent

def pinned(path,pin):
    data=Path(path).read_bytes()
    if sha256(data).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path}")
    return data

plan=json.loads(pinned(ROOT/"protocollo.json","a547a33fc9755e5353103f27e53e09572144515cc5d10cb1e83475905da45d9e"))
code_path=Path("O:/BKL046-DECam-M83-centratura-v298/calcola.py")
code=pinned(code_path,"f57f720ca5720ad4c1febec72a1ba4743719a2fe2ee545633f9b3ab0e0aa0e63").decode().split("\ndef fluxes",1)
if len(code)!=2:
    raise ValueError("Pinned image helper boundary missing")
scope={"__file__":str(code_path),"__name__":"pinned_helpers"}
exec(compile(code[0],str(code_path),"exec"),scope)
np,images=scope["np"],scope["images"]
visits={field:v["visits"] for field,v in scope["frozen"]["fields"].items()}
y,x=np.mgrid[:96,:96]
basis=np.stack([np.ones_like(x),(x-47.5)/48,(y-47.5)/48],axis=-1)

def measure(before,injection,valid,mask,model):
    values=np.stack([before,before+injection],axis=-1)
    target=valid&(injection>=0.2)
    if not target.any():
        return {"status":"NO_VALID_TARGET"}
    p=[]
    v=[]
    for y0 in range(0,96,8):
        for x0 in range(0,96,8):
            idx=np.s_[y0:y0+8,x0:x0+8]
            allowed=mask[idx]
            if allowed.sum()<32:
                continue
            p.append(np.median(basis[idx][allowed],axis=0))
            v.append(np.median(values[idx][allowed],axis=0))
    if len(p)<12:
        return {"status":"INSUFFICIENT_FIT_SUPPORT","cells":len(p)}
    if model=="constant":
        delta=np.median(v,axis=0)
        background_change=float(delta[1]-delta[0])
    else:
        solution,_,rank,_=np.linalg.lstsq(np.array(p),np.array(v),rcond=None)
        if rank!=3:
            return {"status":"RANK_DEFICIENT","cells":len(p)}
        background_change=basis@(solution[:,1]-solution[:,0])
    recovered=injection-background_change
    flux=float(np.sum(recovered[target])/np.sum(injection[target]))
    shape=float(np.linalg.norm((recovered-injection)[valid])/np.linalg.norm(injection[valid]))
    return {"status":"MEASURED","cells":len(p),"fluxRatio":flux,"relativeL2":shape,
            "jointWithin5Percent":abs(flux-1)<=0.05 and shape<=0.05}

fields={}
for field, field_visits in visits.items():
    results=[]
    geometry={}
    for visit in field_visits:
        with images["opened"](visit,"sci") as sci,images["opened"](visit,"dq") as dq:
            if sci[0].header["EXPNUM"]!=dq[0].header["EXPNUM"]:
                raise ValueError("SCI/DQ mismatch")
            chip=sci["S12"]
            frame,quality=chip.data,dq["S12"].data
            ny,nx=frame.shape
            if min(ny,nx)<384 or frame.shape!=quality.shape:
                raise ValueError(f"Unexpected detector shape {frame.shape}")
            geometry[visit]={"shape":[ny,nx],"datasec":chip.header.get("DATASEC"),"detsec":chip.header.get("DETSEC")}
            for side in ("left","right"):
                for q in (25,50,75):
                    cy=ny*q//100
                    patch=np.s_[cy-48:cy+48,:96] if side=="left" else np.s_[cy-48:cy+48,-96:]
                    original=frame[patch].astype(float)
                    qual=quality[patch]
                    if side=="right":
                        original,qual=original[:,::-1],qual[:,::-1]
                    valid=np.isfinite(original)&(qual==0)
                    for where,cx in (("near_edge",12),("interior",48)):
                        for profile,sx,sy in (("filament",3,18),("broad",18,24)):
                            fake=2*np.exp(-0.5*((x-cx)**2/sx**2+(y-47.5)**2/sy**2))
                            for mask_name in ("blind_dq","oracle_1percent"):
                                mask=valid if mask_name=="blind_dq" else valid&(fake<=0.02)
                                for model in ("constant","affine"):
                                    results.append({
                                        "visit":visit,"side":side,"detectorYPercent":q,"position":where,"profile":profile,
                                        "mask":mask_name,"model":model,**measure(original,fake,valid,mask,model)})
    summary={}
    for position in ("near_edge","interior"):
        for profile in ("filament","broad"):
            for mask_name in ("blind_dq","oracle_1percent"):
                for model in ("constant","affine"):
                    group=[r for r in results if (r["position"],r["profile"],r["mask"],r["model"])==(position,profile,mask_name,model)]
                    measured=[r for r in group if r["status"]=="MEASURED"]
                    if len(group)!=18:
                        raise ValueError("Unexpected group size")
                    summary["/".join((position,profile,mask_name,model))]={
                        "status":dict(Counter(r["status"] for r in group)),
                        "medianFluxRatio":statistics.median(r["fluxRatio"] for r in measured) if measured else None,
                        "medianRelativeL2":statistics.median(r["relativeL2"] for r in measured) if measured else None,
                        "jointWithin5Percent":sum(r["jointWithin5Percent"] for r in measured)}
    fields[field]={"geometry":geometry,"summary":summary,"results":results}
report={"schema":plan["schema"],"fields":fields,"scientificClosures":0}
with (ROOT / sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
