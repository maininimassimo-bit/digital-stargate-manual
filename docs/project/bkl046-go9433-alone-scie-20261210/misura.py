"""Reproduce the v477 measurement and read the neighbouring charge separately."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


ROOT=Path(__file__).resolve().parent
PLAN="3ff8b0c62587a7d3a3230f9504df8835f92f05e74d474f3f4357445ad2ff77e2"
FAR_PLAN="fede0133e6dc1fa6b2827533403d3b392eea8eb2eef20baca7ae5ca63c3caa1f"
UNION_CODE="5384208ea9656c194807c82f5ca64ba309800a5e0467f5906f83da0f5832c3af"
UNION="b1d15dd93b6608b672d96c179e38a36006a88dcd6c7bc3d9341edeb1bc8d0fb2"


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"{path.name} differs")
    return raw


def read_added(np, new, bounds, sci, dq, pam, shift):
    xmin,xmax=(value+shift for value in bounds)
    if xmin<19 or xmax+19>=dq.shape[1] or any(y<0 or y>=dq.shape[0] for _,y in new):
        return {"status":"chip-edge"}
    left,right=np.arange(xmin-19,xmin-9),np.arange(xmax+10,xmax+20)
    rows={}
    for x,y in sorted(new,key=lambda pt:(pt[1],pt[0])):
        rows.setdefault(y,[]).append(x+shift)
    histogram=Counter(int(dq[y,x]) for y,positions in rows.items() for x in positions)
    charge=[]
    positive=0
    for y,positions in rows.items():
        good=[side[(dq[y,side]==0)&np.isfinite(sci[y,side])] for side in (left,right)]
        if min(map(len,good))<5:
            return {"status":"background-refused","failedRow":int(y),"flags":dict(sorted(histogram.items()))}
        bg=float(np.median(sci[y,np.concatenate(good)].astype(float)))
        for x in positions:
            if dq[y,x]!=0:
                continue
            value=float((sci[y,x]-bg)*pam[y,x])
            if not np.isfinite(value):
                raise ValueError("Nonfinite added charge")
            positive+=int(value>0)
            charge.append(value)
    total=float(np.sum(charge))
    return {"status":"diagnostic-counts","flags":dict(sorted(histogram.items())),
            "validPixels":len(charge),"aboveBackgroundPixels":positive,"electrons":total,
            "electronsPerValidPixel":total/len(charge) if charge else None}


def halo(np,row,points,sci,dq,pam,shifts):
    if row["status"]!="diagnostic-counts":
        raise ValueError("Frozen base aperture was refused")
    x,y=np.rint(row["projectedLongPeak"]).astype(int)
    disk={(x+dx,y+dy) for dx in range(-5,6) for dy in range(-5,6) if dx*dx+dy*dy<=25}
    component={tuple(point) for point in points}
    union=component|disk
    if len(union)!=row["componentPixels"]+row["aperturePixels"]-row["overlapPixels"]:
        raise ValueError("Frozen union did not reproduce")
    results=[]
    for axis,(ux,uy) in (("column",(0,1)),("row",(1,0))):
        for radius in (1,2,3):
            grown={(px+i*ux,py+i*uy) for px,py in component for i in range(-radius,radius+1)}
            new=grown-union
            full=grown|union
            bounds=min(x for x,_ in full),max(x for x,_ in full)
            samples=[]
            for shift in shifts:
                sample=read_added(np,new,bounds,sci,dq,pam,shift)
                if sample["status"]=="diagnostic-counts":
                    sample["toScaledA8"]=sample["electrons"]/row["scaledA8Electrons"]
                samples.append({"shiftX":shift,**sample})
            results.append({"axis":axis,"radius":radius,"addedPixels":len(new),"samples":samples})
    return results


if __name__=="__main__":
    far_mode=sys.argv[1:2]==["--far-controls"]
    if far_mode:
        sys.argv.pop(1)
    archive,a8_path,runtime,output=map(Path,sys.argv[1:])
    checked(ROOT/"PROTOCOLLO.md",PLAN)
    if far_mode:
        checked(ROOT/"PROTOCOLLO-CONTROLLI-DISTANTI.md",FAR_PLAN)
    shifts=(0,-36,36,-48,48) if far_mode else (0,-20,20)
    previous=ROOT.parent/"BKL046-GO9433-Unione-Apertura-Scia-20261210"
    code=checked(previous/"misura.py",UNION_CODE).decode()
    boundary="        return evaluate(api["
    if code.count(boundary)!=1:
        raise ValueError("Frozen union invocation differs")
    code=code.replace(boundary,"        result = evaluate(api[")
    completion='                        wcs,offset,points,data,flags,pam,counts[ordinal])'
    if code.count(completion)!=1:
        raise ValueError("Frozen union invocation end differs")
    code=code.replace(completion,completion+'\n        result["halo"] = halo(api["np"],result,points,data,flags,pam)\n        return result')
    with TemporaryDirectory(prefix="go9433-halo-") as directory:
        intermediate=Path(directory)/"riscontro.json"
        sys.argv=[str(previous/"misura.py"),str(archive),str(a8_path),str(runtime),str(intermediate)]
        exec(compile(code,str(previous/"misura.py"),"exec"),
             {"__name__":"__main__","__file__":str(previous/"misura.py"),
              "halo":lambda *args:halo(*args,shifts)})
        observed=json.loads(intermediate.read_bytes())
    base=json.loads(checked(previous/"riscontro-0.json",UNION))
    by_ordinal={str(row["ordinal"]):row.pop("halo") for row in observed["rows"]}
    if observed!=base:
        raise ValueError("Frozen union result did not reproduce")
    report={"schema":"BKL046_GO9433_A8_TRAIL_HALO_V1","protocolSha256":PLAN,"unionSha256":UNION,
            "regions":by_ordinal,"physicalRecoveryValidated":False,"scientificClosures":0,"nativeExecutions":0}
    if far_mode:
        report["additionalControlsProtocolSha256"]=FAR_PLAN
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    for ordinal,rows in by_ordinal.items():
        print(ordinal,[(row["axis"],row["radius"],[s.get("toScaledA8") for s in row["samples"]]) for row in rows])
