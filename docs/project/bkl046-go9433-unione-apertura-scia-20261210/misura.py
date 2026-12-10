"""Transfer measured A8 peaks to long frames and sum unmerged charge classes."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


ROOT=Path(__file__).resolve().parent
PLAN="e920631fc41db480cf2f6c2f5bd467ed639e1dd673ec2284dea594ae601eb8eb"
ASTRO="8e2616974cf4b4e7520708293a5379b03c8f1bf296928ba3433416b86ee584ea"
PROXIMITY="acf918cbe030491238ddfe3e78cfdb7df6caeddd5bc9bcfab3b55f306b36b3ce"
REGISTER="85267f3b793ac67c35330e8ff115cd30f94c4e4edd83692c985179ccd5560306"
PHOTO="d968a1118948cf8e0f28965f0c579ed6ccecd3c687a81cf05616887f39e2e375"
TRAIL="723ac490fa92bfc36460ed4e8d32980a38ad4c67b2c4c962465ea1bf759a5aa9"
A8_LOADER="763d3f0ed03332598d864f63ad3caf28a154f77652a0c16ce39b995368d516ad"


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"{path.name} differs")
    return raw


def sums(np,area,component,data,flags,pam):
    xmin,xmax=min(x for x,_ in area),max(x for x,_ in area)
    if xmin<19 or xmax+19>=flags.shape[1]:
        return None
    left,right=np.arange(xmin-19,xmin-9),np.arange(xmax+10,xmax+20)
    groups={}
    for x,y in sorted(area,key=lambda point:(point[1],point[0])):
        groups.setdefault(y,[]).append(x)
    counts={model:{key:[] for key in ("trail256","trailMixed","apertureClean","apertureFlagged")}
            for model in ("median","linear")}
    for y,columns in groups.items():
        good=[side[(flags[y,side]==0)&np.isfinite(data[y,side])] for side in (left,right)]
        if min(map(len,good))<5:
            return None
        l,r=(float(np.median(data[y,side])) for side in good)
        lc,rc=(float(np.median(side)) for side in good)
        primary=float(np.median(data[y,np.concatenate(good)].astype(float)))
        for x in columns:
            dq=int(flags[y,x])
            if (x,y) in component:
                key="trail256" if dq==256 else "trailMixed"
            else:
                key="apertureClean" if dq==0 else "apertureFlagged"
            for model,bg in (("median",primary),("linear",l+(r-l)*(x-lc)/(rc-lc))):
                counts[model][key].append(float((data[y,x]-bg)*pam[y,x]))
    return {model:{key:float(np.sum(group)) for key,group in values.items()} for model,values in counts.items()}


def evaluate(np,ordinal,a8_wcs,registration,photo,long_wcs,long_offset,points,data,flags,pam,prior):
    peak=np.array(photo["peakXY"])
    world=a8_wcs.all_pix2world((peak-np.array(registration["translationXY"]))[None,:],0)
    pos=long_wcs.all_world2pix(world,0,quiet=True,maxiter=30,tolerance=1e-5)[0]+long_offset
    if not np.isfinite(pos).all():
        raise ValueError("Nonfinite peak projection")
    distance=float(np.linalg.norm(points-pos,axis=1).min())
    row={"ordinal":ordinal,"peakA8":peak.tolist(),"projectedLongPeak":pos.tolist(),
         "minDistanceToComponentPixels":distance}
    if distance>3:
        return {**row,"status":"peak-outside-component"}
    x,y=np.rint(pos).astype(int)
    if x<5 or y<5 or x+5>=flags.shape[1] or y+5>=flags.shape[0]:
        return {**row,"status":"aperture-crosses-chip-edge"}
    component={tuple(point) for point in points}
    disk={(x+dx,y+dy) for dx in range(-5,6) for dy in range(-5,6) if dx*dx+dy*dy<=25}
    original=sums(np,component,component,data,flags,pam)
    if original is None:
        raise ValueError("Original background unexpectedly refused")
    for key,original_key in (("trail256","only256RecordedElectrons"),("trailMixed","mixedRecordedElectrons")):
        if abs(original["median"][key]-prior[original_key])>1e-6:
            raise ValueError("Original diagnostic charge differs")
    added=disk-component
    row.update(componentPixels=len(component),aperturePixels=len(disk),overlapPixels=len(disk&component),
               addedFlagCounts=dict(sorted(Counter(int(flags[py,px]) for px,py in added).items())))
    values=sums(np,component|disk,component,data,flags,pam)
    if values is None:
        return {**row,"status":"union-background-refused"}
    baseline=photo["apertures"]["5"]
    if baseline["status"]!="measured":
        raise ValueError("A8 aperture refused")
    expected=340*baseline["electrons"]
    for model,totals in values.items():
        totals["unionWithoutFlaggedApertureElectrons"]=sum(totals[key] for key in ("trail256","trailMixed","apertureClean"))
        totals["unionIncludingFlaggedApertureElectrons"]=totals["unionWithoutFlaggedApertureElectrons"]+totals["apertureFlagged"]
        totals["unionWithoutFlaggedApertureToScaledA8"]=totals["unionWithoutFlaggedApertureElectrons"]/expected
        totals["unionIncludingFlaggedApertureToScaledA8"]=totals["unionIncludingFlaggedApertureElectrons"]/expected
    return {**row,"status":"diagnostic-counts","models":values,"scaledA8Electrons":expected}


if __name__=="__main__":
    archive,a8_path,dependencies,output=map(Path,sys.argv[1:])
    checked(ROOT/"PROTOCOLLO.md",PLAN)
    proximity=ROOT.parent/"BKL046-GO9433-Scie-Astometria-20261210"
    register=ROOT.parent/"BKL046-GO9433-A8-Registrazione-20261210"
    photo=ROOT.parent/"BKL046-GO9433-A8-Fotometria-20261210"
    checked(register/"registra.py",A8_LOADER)
    loader=runpy.run_path(str(register/"registra.py"))
    registered={row["ordinal"]:row for row in json.loads(checked(register/"riscontro-0.json",REGISTER))["rows"]}
    photometry={row["ordinal"]:row for row in json.loads(checked(photo/"riscontro-0.json",PHOTO))["rows"]}
    long_dir=ROOT.parent/"BKL046-GO9433-Scie-Fondo-Bilaterale-20261210"
    counts={row["ordinal"]:next(item for item in row["countDiagnostic"] if item["flankGap"]==10)
            for row in json.loads(checked(long_dir/"riscontro.json",TRAIL))["observations"]}
    source=proximity/"misura.py"
    code=checked(source,ASTRO).decode()
    boundary='result.append({"visit": label, "ordinal": ordinal, "sameChipCandidates": near})'
    if code.count(boundary)!=1:
        raise ValueError("Registration boundary differs")
    injected='result.append({"visit": label, "ordinal": ordinal, "sameChipCandidates": near, "union": measure(ordinal,w2,offset,points,b,bdq,api["pams"][chip])})'
    frozen={"__name__":"pinned_proximity","__file__":str(source)}
    exec(compile(code.replace(boundary,injected),str(source),"exec"),frozen)
    geometry=json.loads(checked(archive/"BKL046-GO9433-scie-chip-intero-20261203/riscontro.json",frozen["GEOMETRY"]))
    ref=ROOT.parent/"BKL046-GO9433-Scie-Riferimento-Breve-20261210/riscontro.json"
    refs={(row["visit"],row["ordinal"]):row for row in json.loads(checked(ref,frozen["REFERENCE"]))["rows"]}
    source=archive/"bkl046-ngc104-go9433-aperture-v762/flux-aperture.py"
    code=checked(source,frozen["PROGRAM"]).decode().split("\none,reg1=visit(",1)[0]
    sys.argv=[str(source),str(archive/"bkl046-ngc104-go9433-fits-v756"),
              str(archive/"bkl046-ngc104-go9433-short-matches-v757/short-matches.json"),
              str(output),str(dependencies),str(archive/"bkl046-ngc104-go9433-pam-v759")]
    api={"__name__":"pinned_aperture","__file__":str(source)}
    exec(compile(code,str(source),"exec"),api)
    load=loader["image"]
    load.__globals__.update({name:api[name] for name in ("fits","WCS","np")})
    a8=load(a8_path,loader["A8"],1.0,"j6mfa8v8q")

    def measure(ordinal,wcs,offset,points,data,flags,pam):
        registration=registered[ordinal]
        if not registration["qualified"]:
            raise ValueError("A8 registration refused")
        return evaluate(api["np"],ordinal,a8[registration["a8Extension"]][3],registration,photometry[ordinal],
                        wcs,offset,points,data,flags,pam,counts[ordinal])

    frozen["measure"]=measure
    rows=[row for pair in frozen["PAIRS"] for row in frozen["compare"](api,geometry["observations"],refs,*pair)]
    previous=json.loads(checked(proximity/"riscontro.json",PROXIMITY))["rows"]
    if [{k:v for k,v in row.items() if k!="union"} for row in rows]!=previous:
        raise ValueError("Frozen proximity analysis differs")
    values=[{**row["union"],"visit":row["visit"]} for row in rows]
    report={"schema":"BKL046_GO9433_A8_TRAIL_APERTURE_UNION_V1","protocolSha256":PLAN,"rows":values,
            "physicalRecoveryValidated":False,"nativeExecutions":0,"scientificClosures":0}
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    for row in values:
        print(row["ordinal"],row["status"],row["minDistanceToComponentPixels"],row.get("addedFlagCounts"),
              (row.get("models") or {}).get("median",{}).get("unionWithoutFlaggedApertureToScaledA8"))
