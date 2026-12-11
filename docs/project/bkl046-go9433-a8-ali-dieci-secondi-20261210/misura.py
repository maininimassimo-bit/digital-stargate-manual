"""Compare matched, unflagged stellar wings on the 1 s and 10 s detector frames."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


ROOT=Path(__file__).resolve().parent
PLAN="f765259ff0689f61f737c762110b4a32875f833a2b7835086c19efaF95afdfd4".lower()
ASTRO="763d3f0ed03332598d864f63ad3caf28a154f77652a0c16ce39b995368d516ad"
REG="85267f3b793ac67c35330e8ff115cd30f94c4e4edd83692c985179ccd5560306"
PHOTO="d968a1118948cf8e0f28965f0c579ed6ccecd3c687a81cf05616887f39e2e375"
APERTURE="823b4d65f2495b30b55ada5a48bc2f5e86de023abc869ac6be0f6a5d9e5e5783"


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"{path.name} differs")
    return raw


def coords(center,inner,outer):
    x,y=np.rint(center).astype(int)
    span=outer+1
    dy,dx=np.mgrid[-span:span+1,-span:span+1]
    points=np.column_stack(((dx+x).ravel(),(dy+y).ravel()))
    distance=np.linalg.norm(points-center,axis=1)
    return points[(distance>=inner)&(distance<outer)]


def pixels(frame,points):
    data,dq,err,_,_=frame
    x,y=points.T
    if np.any((x<0)|(x>=data.shape[1])|(y<0)|(y>=data.shape[0])):
        raise ValueError("Aperture crosses chip edge")
    return data[y,x],dq[y,x],err[y,x]


def background(frame,center):
    data,dq,_=pixels(frame,coords(center,18,24))
    good=data[(dq==0)&np.isfinite(data)].astype(float)
    if len(good)<.70*len(data):
        return None
    sky=np.median(good)
    sigma=1.2533*1.4826*np.median(np.abs(good-sky))/np.sqrt(len(good))
    return sky,sigma,len(good)


def sum_flux(values,errors,pam,sky):
    center,sigma,_=sky
    flux=float(np.sum((values.astype(float)-center)*pam))
    noise=float(np.hypot(np.linalg.norm(errors.astype(float)*pam),sigma*pam.sum()))
    return flux,noise


def sector(valid,mask,data10,err10,w10,sky10,data1,err1,w1,sky1):
    expected=int(mask.sum())
    keep=valid&mask
    actual=int(keep.sum())
    result={"pixelsExpected":expected,"pixelsMatched":actual}
    if not expected or actual<.50*expected:
        return {**result,"status":"coverage-refused"}
    f10,e10=sum_flux(data10[keep],err10[keep],w10[keep],sky10)
    f1,e1=sum_flux(data1[keep],err1[keep],w1[keep],sky1)
    row={**result,"tenSecondsElectrons":f10,"a8Electrons":f1,"tenSecondsConditionalSigma":e10,
         "a8ConditionalSigma":e1}
    if min(e10,e1)<=0 or f10<10*e10 or f1<10*e1:
        return {**row,"status":"snr-refused"}
    ratio=f10/(10*f1)
    return {**row,"status":"measured","tenSecondsToScaledA8":ratio,
            "ratioConditionalSigma":ratio*float(np.hypot(e10/f10,e1/f1))}


def ring(a8,other,peak1,peak10,translation,pams,limits,sky1,sky10):
    points=coords(peak10,*limits)
    world=other[3].all_pix2world(points,0)
    projected=a8[3].all_world2pix(world,0,quiet=True,maxiter=30,tolerance=1e-5)+translation
    if not np.isfinite(projected).all():
        raise ValueError("WCS sample is nonfinite")
    nearest=np.rint(projected).astype(int)
    _,index,counts=np.unique(nearest,axis=0,return_inverse=True,return_counts=True)
    data1,dq1,e1=pixels(a8,nearest)
    data10,dq10,e10=pixels(other,points)
    valid=(counts[index]==1)&(dq10==0)&(dq1==0)&np.isfinite(data1)&np.isfinite(data10)&(
        e1>0)&(e10>0)&np.isfinite(e1)&np.isfinite(e10)
    x1,y1=nearest.T
    x10,y10=points.T
    args=(data10,e10,pams[other[4]][y10,x10],sky10,data1,e1,pams[a8[4]][y1,x1],sky1)
    quadrant=(x10>=peak10[0]).astype(int)+2*(y10>=peak10[1]).astype(int)
    return {"radiiPixels":list(limits),"collidingSamples":int(np.count_nonzero(counts[index]!=1)),
            "maxNearestPixelDistance":float(np.linalg.norm(projected-nearest,axis=1).max()),
            "a8DqNonzero":int(np.count_nonzero(dq1)),"tenSecondsDqNonzero":int(np.count_nonzero(dq10)),
            "full":sector(valid,np.ones(len(valid),dtype=bool),*args),
            "sectors":{str(key):sector(valid,quadrant==key,*args) for key in range(4)}}


if __name__=="__main__":
    archive,a8_path,runtime,output=map(Path,sys.argv[1:])
    checked(ROOT/"PROTOCOLLO.md",PLAN)
    prior=ROOT.parent/"BKL046-GO9433-A8-Registrazione-20261210"
    checked(prior/"registra.py",ASTRO)
    astro=runpy.run_path(str(prior/"registra.py"))
    regions=json.loads(checked(prior/"riscontro-0.json",REG))["rows"]
    photo=ROOT.parent/"BKL046-GO9433-A8-Fotometria-20261210/riscontro-0.json"
    peaks={row["ordinal"]:row for row in json.loads(checked(photo,PHOTO))["rows"]}
    source=archive/"bkl046-ngc104-go9433-aperture-v762/flux-aperture.py"
    code=checked(source,APERTURE).decode().split("\none,reg1=visit(",1)[0]
    base=archive/"bkl046-ngc104-go9433-fits-v756"
    sys.argv=[str(source),str(base),str(archive/"bkl046-ngc104-go9433-short-matches-v757/short-matches.json"),
              str(output),str(runtime),str(archive/"bkl046-ngc104-go9433-pam-v759")]
    api={"__name__":"pinned_aperture","__file__":str(source)}
    exec(compile(code,str(source),"exec"),api)
    np=api["np"]
    load=astro["image"]
    load.__globals__.update({name:api[name] for name in ("fits","WCS","np")})
    a8=load(a8_path,astro["A8"],1.0,"j6mfa8v8q")
    rows=[]
    for visit,(exposure,_,_) in astro["VISITS"].items():
        entry=api["manifest"][exposure]
        frames=load(base/entry["file"],entry["sha256"],10.0,exposure)
        for region in regions:
            if region["visit"]!=visit:
                continue
            ordinal=region["ordinal"]
            if not region["qualified"]:
                raise ValueError("A8 registration refused")
            frame=a8[region["a8Extension"]]
            where=np.array(peaks[ordinal]["peakXY"])
            shift=np.array(region["translationXY"])
            world=frame[3].all_pix2world((where-shift)[None,:],0)
            targets=[]
            for other in frames.values():
                center=other[3].all_world2pix(world,0,quiet=True)[0]
                height,width=other[0].shape
                if 25<center[0]<width-25 and 25<center[1]<height-25:
                    targets.append((other,center))
            if len(targets)!=1:
                raise ValueError("Long source position not uniquely in SCI")
            other,center=targets[0]
            sky1,sky10=background(frame,where),background(other,center)
            row={"ordinal":ordinal,"visit":visit,"tenSecondsCenterXY":center.tolist(),
                 "tenSecondsChip":other[4],"a8CenterXY":where.tolist()}
            if sky1 is None or sky10 is None:
                rows.append({**row,"status":"background-refused"})
                continue
            rings=[ring(frame,other,where,center,shift,api["pams"],limits,sky1,sky10)
                   for limits in ((5,9),(9,13))]
            rows.append({**row,"status":"diagnostic-counts","rings":rings})
    report={"schema":"BKL046_GO9433_A8_TEN_SECOND_WING_TRANSFER_V1","protocolSha256":PLAN,
            "registrationSha256":REG,"a8PhotometrySha256":PHOTO,"rows":rows,
            "saturatedCoreLinearityValidated":False,"longExposureLinearityValidated":False,
            "scientificClosures":0,"nativeExecutions":0}
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    for row in rows:
        print(row["ordinal"],row["status"],[(r["radiiPixels"],r["full"]) for r in row.get("rings",[])])
