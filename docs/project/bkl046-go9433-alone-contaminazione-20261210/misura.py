"""Screen the transverse halo against peaks resolved in the A8 exposure."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory


ROOT=Path(__file__).resolve().parent
PLAN="af8e73d7121d9890a4d71ff5e27c360fc73c45c4a33f50bbdc804e638cff1b21"
UNION_CODE="5384208ea9656c194807c82f5ca64ba309800a5e0467f5906f83da0f5832c3af"
UNION="b1d15dd93b6608b672d96c179e38a36006a88dcd6c7bc3d9341edeb1bc8d0fb2"
HALO_CODE="984443af118ea96e76c4483574af82c3ddd016e5de40bc34a27521fad1c72ea1"
HALO="21a497e44d40d0a48b64beadddc099c1224856dd5cf2fa0f296c60b7f10f338b"


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"{path.name} differs")
    return raw


def peaks(np,data,dq,err,bounds,peak):
    left,right,bottom,top=bounds
    result=[]
    rejected_background=0
    for y in range(bottom,top+1):
        for x in range(left,right+1):
            if (x-peak[0])**2+(y-peak[1])**2<=36:
                continue
            value,sigma=float(data[y,x]),float(err[y,x])
            if not np.isfinite([value,sigma]).all() or sigma<=0:
                continue
            adjacent=np.delete(data[y-1:y+2,x-1:x+2].ravel(),4)
            if not np.all(value>adjacent):
                continue
            mask=np.s_[y-5:y+6,x-5:x+6]
            local=data[mask]
            usable=local[(dq[mask]==0)&np.isfinite(local)]
            if len(usable)<109:
                rejected_background+=1
                continue
            excess=value-float(np.median(usable))
            if excess>=max(35,8*sigma):
                result.append({"a8XY":[x,y],"aboveBackgroundElectrons":excess,"peakErrElectrons":sigma,
                               "dq":int(dq[y,x])})
    return result,rejected_background


def assess(np,rough,registration,frame,objective_wcs,offset,points,data,dq,pam,read_added,expected):
    x,y=np.rint(rough["projectedLongPeak"]).astype(int)
    component={tuple(point) for point in points}
    disk={(x+dx,y+dy) for dx in range(-5,6) for dy in range(-5,6) if dx*dx+dy*dy<=25}
    grown={(px+dx,py) for px,py in component for dx in range(-3,4)}
    full=component|disk|grown
    added=grown-(component|disk)
    if len(added)!=expected["addedPixels"]:
        raise ValueError("Frozen halo mask differs")
    points=np.array(sorted(added))
    data8,dq8,err8,wcs8,_=frame
    translation=np.array(registration["translationXY"])
    world=objective_wcs.all_pix2world(points-offset,0)
    coords=wcs8.all_world2pix(world,0,quiet=True,maxiter=30,tolerance=1e-5)+translation
    if not np.isfinite(coords).all():
        raise ValueError("Nonfinite A8 halo footprint")
    x0,y0=np.floor(coords.min(axis=0)).astype(int)-7
    x1,y1=np.ceil(coords.max(axis=0)).astype(int)+7
    ny,nx=data8.shape
    if x0<5 or y0<5 or x1>=nx-5 or y1>=ny-5:
        raise ValueError("A8 halo search crossed detector boundary")
    bounds=tuple(map(int,(x0,x1,y0,y1)))
    stars,rejected=peaks(np,data8,dq8,err8,bounds,rough["peakA8"])
    distances=[]
    if stars:
        world=wcs8.all_pix2world(np.array([star["a8XY"] for star in stars])-translation,0)
        fitted=objective_wcs.all_world2pix(world,0,quiet=True,maxiter=30,tolerance=1e-5)+offset
        if not np.isfinite(fitted).all():
            raise ValueError("Nonfinite competing peaks")
        for star,xy in zip(stars,fitted):
            distance=np.linalg.norm(points-xy,axis=1)
            distances.append(distance)
            star.update(longXY=xy.tolist(),minDistanceToHaloPixels=float(distance.min()))
    flank=min(px for px,_ in full),max(px for px,_ in full)
    baseline=read_added(np,added,flank,data,dq,pam,0)
    expected=expected["samples"][0]
    if any(baseline[key]!=value for key,value in expected.items() if key not in ("shiftX","toScaledA8","flags")):
        raise ValueError("Frozen halo charge differs")
    limited={}
    for radius in (3,5):
        excluded=np.any(np.array(distances)<=radius,axis=0) if distances else np.zeros(len(points),dtype=bool)
        kept={tuple(point) for point in points[~excluded]}
        result=read_added(np,kept,flank,data,dq,pam,0)
        limited[str(radius)]={"excludedPixels":int(excluded.sum()),"measure":result}
    return {"a8Bounds":bounds,"rejectedLocalBackgroundMaxima":rejected,"competingPeaks":stars,
            "haloElectronsUnmasked":baseline["electrons"],"haloPixels":len(added),
            "maskedCharge":limited,"scaledA8Electrons":rough["scaledA8Electrons"]}


if __name__=="__main__":
    archive,a8_path,runtime,output=map(Path,sys.argv[1:])
    checked(ROOT/"PROTOCOLLO.md",PLAN)
    union=ROOT.parent/"BKL046-GO9433-Unione-Apertura-Scia-20261210"
    halo=ROOT.parent/"BKL046-GO9433-Alone-Scie-20261210"
    code=checked(union/"misura.py",UNION_CODE).decode()
    checked(halo/"misura.py",HALO_CODE)
    api=runpy.run_path(str(halo/"misura.py"))
    prior=json.loads(checked(halo/"riscontro-distanti-0.json",HALO))["regions"]
    expected={key:next(item for item in rows if item["axis"]=="row" and item["radius"]==3)
              for key,rows in prior.items()}
    boundary="        return evaluate(api["
    completion='                        wcs,offset,points,data,flags,pam,counts[ordinal])'
    if code.count(boundary)!=1 or code.count(completion)!=1:
        raise ValueError("Frozen union invocation differs")
    code=code.replace(boundary,"        result = evaluate(api[")
    code=code.replace(completion,completion+
                      '\n        result["contamination"] = assess(api["np"],result,registration,a8[registration["a8Extension"]],wcs,offset,points,data,flags,pam,read_added,expected[str(ordinal)])\n        return result')
    with TemporaryDirectory(prefix="go9433-halo-contamination-") as work:
        intermediate=Path(work)/"riscontro.json"
        sys.argv=[str(union/"misura.py"),str(archive),str(a8_path),str(runtime),str(intermediate)]
        exec(compile(code,str(union/"misura.py"),"exec"),
             {"__name__":"__main__","__file__":str(union/"misura.py"),"assess":assess,
              "read_added":api["read_added"],"expected":expected})
        observed=json.loads(intermediate.read_bytes())
    base=json.loads(checked(union/"riscontro-0.json",UNION))
    evidence={str(row["ordinal"]):row.pop("contamination") for row in observed["rows"]}
    if observed!=base:
        raise ValueError("Frozen union result did not reproduce")
    report={"schema":"BKL046_GO9433_A8_HALO_COMPETING_PEAKS_V1","protocolSha256":PLAN,"unionSha256":UNION,
            "haloSha256":HALO,"regions":evidence,"contaminationExcluded":False,
            "physicalRecoveryValidated":False,"scientificClosures":0,"nativeExecutions":0}
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    for ordinal,row in evidence.items():
        print(ordinal,len(row["competingPeaks"]),row["haloElectronsUnmasked"],
              {r:(value["excludedPixels"],value["measure"].get("electrons")) for r,value in row["maskedCharge"].items()})
