from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).parent

def pinned(path,pin):
    data=Path(path).read_bytes()
    if sha256(data).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path}")
    return data

plan=json.loads(pinned(ROOT/"protocollo.json","f746e666b7fce9ef89f210a705b2c5449bd9773ccfd2fcde5f766bbacfccc7bd"))
previous=json.loads(pinned("O:/BKL046-DECam-iniezioni-flusso-comune-v301/riscontro.json",plan["recoverySha256"]))
code_path=Path("O:/BKL046-DECam-M83-iniezioni-v300/calcola.py")
code=pinned(code_path,"48415a18c170dd9b4bd1f4b95db7d21091601d84c866554f5ab49097bd62d3ee").decode().split("\nfields={}",1)
if len(code)!=2:
    raise ValueError("Pinned helper boundary missing")
scope={"__file__":str(code_path),"__name__":"pinned_helpers"}
exec(compile(code[0],str(code_path),"exec"),scope)
np=scope["np"]
images,centers,aperture=scope["images"],scope["centers"],scope["aperture"]
fit=scope["fit"]
offsets=scope["offsets"]

def blank(image,quality,xy):
    half=aperture["half"]
    x,y=np.rint(xy).astype(int)
    ny,nx=image.shape
    if not (half<=x<nx-half and half<=y<ny-half):
        return None
    dx=aperture["xx"]+x-xy[0]
    dy=aperture["yy"]+y-xy[1]
    obs=image[y-half:y+half+1,x-half:x+half+1].astype(float)
    qual=quality[y-half:y+half+1,x-half:x+half+1]
    off=aperture["off"]
    distance=(dx[:,:,None,None]+off[None,None,:,None])**2+(dy[:,:,None,None]+off[None,None,None,:])**2
    weight=np.mean(distance<25,axis=(2,3))
    ring=((dx*dx+dy*dy)>=49)&((dx*dx+dy*dy)<100)
    use=(weight>0)|ring
    if not (np.isfinite(obs[use]).all() and (qual[use]==0).all()):
        return None
    background,=fit(dx[ring],dy[ring],obs[ring],0)
    return float(np.sum((obs[weight>0]-background)*weight[weight>0]))

def summary(values):
    data=sorted(map(abs,values))
    return {"count":len(data),"median":statistics.median(data),"p90":data[math.ceil(0.90*len(data))-1]}

fields={}
limit=0.05
for field,obj in centers["fields"].items():
    coords=obj["measurements"]
    locations={}
    for visit,objects in coords.items():
        with images["opened"](visit,"sci") as sci,images["opened"](visit,"dq") as dq:
            if sci[0].header["EXPNUM"]!=dq[0].header["EXPNUM"]:
                raise ValueError("SCI/DQ mismatch")
            image,quality=sci["S12"].data,dq["S12"].data
            locations[visit]={sid:{f"{dx},{dy}":blank(image,quality,np.array(src["gaiaCenter"])+[dx,dy])
                            for dx,dy in offsets} for sid,src in objects.items()}
    tiers={}
    for flux,profiles in previous["fields"][field]["injections"].items():
        def evaluate(injections):
            actual,unexplained=[],[]
            confusion=Counter()
            checks=[]
            for offset,visits in injections.items():
                for v,stars in visits.items():
                    for sid,entry in stars.items():
                        if entry["status"]!="OK":
                            confusion["injectionUnavailable"]+=1
                            continue
                        blank_here=locations[v][sid][offset]
                        if blank_here is None:
                            raise ValueError("Expected valid original stamp")
                        truth=entry["ratios"]["constant"]-1
                        pred=blank_here/int(flux)
                        actual.append(truth)
                        unexplained.append(truth-pred)
                        other=[p for k,p in locations[v][sid].items() if k!=offset]
                        if any(p is None for p in other):
                            confusion["heldOutUnavailable"]+=1
                            continue
                        prediction=statistics.median(map(abs,other))/int(flux)
                        measured_bad=abs(truth)>limit
                        accepted=prediction<=limit
                        outcome=("falseSafe" if measured_bad else "acceptedWithinLimit") if accepted else (
                            "abstainedOverLimit" if measured_bad else "abstainedWithinLimit")
                        confusion[outcome]+=1
                        checks.append({"visit":v,"sourceId":sid,"offset":offset,"observedSignedFraction":truth,
                                       "predictedFraction":prediction,"outcome":outcome})
            return {"rawError":summary(actual),"unexplainedErrorAfterSameStampBlank":summary(unexplained),
                    "heldOutCounts":dict(confusion),"heldOutChecks":checks}
        tiers[flux]={w:evaluate(per_offset) for w,per_offset in profiles.items()}
    fields[field]={"signedBlankDetectorUnits":locations,"tiers":tiers}
report={"schema":plan["schema"],"fields":fields,"scientificClosures":0}
with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
