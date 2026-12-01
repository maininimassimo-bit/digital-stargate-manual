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

plan=json.loads(pinned(ROOT/"protocollo.json","0f7f8e7e500279642862708cc7eca05a719c1ac5dcbb0e903ed31a4108df6909"))
code_path=Path("O:/BKL046-DECam-M83-centratura-v298/calcola.py")
code=pinned(code_path,"f57f720ca5720ad4c1febec72a1ba4743719a2fe2ee545633f9b3ab0e0aa0e63").decode().split("\ndef fluxes",1)
if len(code)!=2:
    raise ValueError("Pinned image helper boundary missing")
scope={"__file__":str(code_path),"__name__":"pinned_helpers"}
exec(compile(code[0],str(code_path),"exec"),scope)
np,images=scope["np"],scope["images"]
selection=scope["frozen"]["fields"]
iy,ix=np.mgrid[:128,:128]
x=(ix-63.5)/64
y=(iy-63.5)/64
add_truth=20+8*x-6*y
gain_truth=0.03+0.02*x
training=ix>=32
held=~training

def open_values(sci,dq):
    if sci[0].header["EXPNUM"]!=dq[0].header["EXPNUM"]:
        raise ValueError("SCI/DQ mismatch")
    chip=sci["S12"]
    img,qual=chip.data,dq["S12"].data
    if img.shape!=qual.shape:
        raise ValueError("SCI/DQ shape mismatch")
    return img,qual,images["wcs"](chip.header)

def interpolate(ref,quality,rx,ry):
    h,w=ref.shape
    valid=np.isfinite(rx)&np.isfinite(ry)&(rx>=0)&(ry>=0)&(rx<w-1)&(ry<h-1)
    rounded_x=np.where(valid,np.floor(rx),0).astype(int)
    rounded_y=np.where(valid,np.floor(ry),0).astype(int)
    dx=np.where(valid,rx-rounded_x,0.)
    dy=np.where(valid,ry-rounded_y,0.)
    value=np.zeros(rx.shape,dtype=float)
    for ox,oy,weight in ((0,0,(1-dx)*(1-dy)),(1,0,dx*(1-dy)),(0,1,(1-dx)*dy),(1,1,dx*dy)):
        z=ref[rounded_y+oy,rounded_x+ox]
        q=quality[rounded_y+oy,rounded_x+ox]
        valid&=np.isfinite(z)&(q==0)
        value+=np.where(np.isfinite(z),z,0.)*weight
    return value,valid

def rms(values):
    return float(np.sqrt(np.mean(np.square(values))))

def evaluate(original,ref,valid):
    train=valid&training
    test=valid&held
    fractions={"train":float(train.sum()/training.sum()),"held":float(test.sum()/held.sum())}
    if min(fractions.values())<.5:
        return {"coverage":fractions,"status":"INSUFFICIENT_SUPPORT"}
    normalize=float(np.median(abs(ref[train])))
    if normalize<=0:
        return {"coverage":fractions,"status":"NONPOSITIVE_SCALE"}
    s=ref/normalize
    delta_gain=gain_truth*original
    baseline=original-ref
    cases={"additive":(add_truth,np.zeros_like(original)),
           "multiplicative":(np.zeros_like(original),delta_gain),
           "mixed":(add_truth,delta_gain)}
    outcomes={}
    for name in ("additive_plane","mixed_plane_gain"):
        columns=[np.ones_like(x),x,y]
        if name=="mixed_plane_gain":
            columns.extend([s,x*s])
        design=np.stack(columns,axis=-1)
        rhs=[baseline]
        for a,b in cases.values():
            rhs.append(baseline+a+b)
        matrix,rhs=design[train],np.stack(rhs,axis=-1)[train]
        coef,_,rank,sing=np.linalg.lstsq(matrix,rhs,rcond=None)
        condition=None if sing[-1]<=0 else float(sing[0]/sing[-1])
        if rank!=len(columns) or condition is None or condition>1e5:
            outcomes[name]={"status":"UNIDENTIFIABLE_DESIGN","condition":condition}
            continue
        scores={}
        for i,(case,(a,b)) in enumerate(cases.items(),1):
            dc=coef[:,i]-coef[:,0]
            vi=design[test]
            target=(a+b)[test]
            total=rms(vi@dc-target)/rms(target)
            row={"relativeRmseTotal":total,"within5Percent":total<=.05}
            if name=="mixed_plane_gain":
                diff_a=rms(vi[:,:3]@dc[:3]-a[test])
                diff_b=rms(vi[:,3:]@dc[3:]-b[test])
                row["additiveRelativeRmse" if case!="multiplicative" else "spuriousAdditiveFraction"]=diff_a/rms(a[test] if case!="multiplicative" else target)
                row["multiplicativeRelativeRmse" if case!="additive" else "spuriousMultiplicativeFraction"]=diff_b/rms(b[test] if case!="additive" else target)
            scores[case]=row
        outcomes[name]={"status":"MEASURED","condition":condition,"cases":scores}
    return {"coverage":fractions,"status":"TESTED","models":outcomes}

fields={}
for field,group in selection.items():
    first,*targets=group["visits"]
    results=[]
    with images["opened"](first,"sci") as rs,images["opened"](first,"dq") as rq:
        ref,rquality,rmapper=open_values(rs,rq)
        for visit in targets:
            with images["opened"](visit,"sci") as ts,images["opened"](visit,"dq") as tq:
                target,tquality,tmapper=open_values(ts,tq)
                ny,nx=target.shape
                for side in ("left","interior","right"):
                    tx=ix if side=="left" else (nx-1-ix if side=="right" else nx//2-64+ix)
                    for q in (25,50,75):
                        ty=ny*q//100-64+iy
                        world=tmapper.pixel_to_world(tx,ty)
                        rx,ry=rmapper.world_to_pixel(world)
                        r,good=interpolate(ref,rquality,rx,ry)
                        a=target[ty,tx].astype(float)
                        valid=good&(tquality[ty,tx]==0)&np.isfinite(a)
                        results.append({"reference":first,"target":visit,"side":side,"detectorYPercent":q,
                                        **evaluate(a,r,valid)})
    summary={}
    for side in ("left","interior","right"):
        cases=[r for r in results if r["side"]==side]
        row={"status":dict(Counter(r["status"] for r in cases))}
        for model in ("additive_plane","mixed_plane_gain"):
            scores=[r["models"][model]["cases"] for r in cases if r.get("models",{}).get(model,{}).get("status")=="MEASURED"]
            row[model]={case:{"count":len(scores),"within5Percent":sum(s[case]["within5Percent"] for s in scores),
                             "medianRelativeRmse":statistics.median(s[case]["relativeRmseTotal"] for s in scores) if scores else None}
                        for case in ("additive","multiplicative","mixed")}
        summary[side]=row
    fields[field]={"summary":summary,"results":results}
report={"schema":plan["schema"],"fields":fields,"scientificClosures":0}
with (ROOT / sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
