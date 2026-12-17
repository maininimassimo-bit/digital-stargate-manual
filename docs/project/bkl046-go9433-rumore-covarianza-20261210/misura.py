"""Compare observed and propagated noise on co-registered physical exposures."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


ROOT=Path(__file__).resolve().parent
PLAN="a0bdc5b5239cfef7d424c44731edbaf67c69dd339c9148188ace7f59bc16cd1c"
ASTRO="763d3f0ed03332598d864f63ad3caf28a154f77652a0c16ce39b995368d516ad"
REG="85267f3b793ac67c35330e8ff115cd30f94c4e4edd83692c985179ccd5560306"
APERTURE="823b4d65f2495b30b55ada5a48bc2f5e86de023abc869ac6be0f6a5d9e5e5783"
SIDE=64


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"{path.name} differs")
    return raw


def mad(values):
    return float(1.4826*np.median(np.abs(values-np.median(values))))


def sampling(frames,world,pams):
    for data,dq,err,wcs,chip in frames.values():
        mapped=wcs.all_world2pix(world,0,quiet=True,maxiter=30,tolerance=1e-5)
        if not np.isfinite(mapped).all():
            continue
        x,y=np.floor(mapped).astype(int).T
        ny,nx=data.shape
        if any((x.min()<0,y.min()<0,x.max()>=nx-1,y.max()>=ny-1)):
            continue
        tx,ty=(mapped-np.floor(mapped)).T
        sx,sy=x[:,None]+np.array([0,1,0,1]),y[:,None]+np.array([0,0,1,1])
        pix,flags,sig=data[sy,sx],dq[sy,sx],err[sy,sx]
        valid=np.all((flags==0)&np.isfinite(pix)&np.isfinite(sig)&(sig>0),axis=1)
        pam=pams[chip][sy,sx]
        exact=np.eye(4)[(tx>=.5).astype(int)+2*(ty>=.5).astype(int)]
        bilinear=np.column_stack(((1-tx)*(1-ty),tx*(1-ty),(1-tx)*ty,tx*ty))
        return valid,sx+nx*sy,pix* pam,sig.astype(float)*pam,exact,bilinear
    return None


def aperture_sigma(ids,coefficients):
    _,index=np.unique(ids,return_inverse=True)
    weights=np.bincount(index,weights=coefficients)
    return float(np.linalg.norm(weights))


def read_mode(first,second,keep,k):
    left,right=first[k],second[k]
    weights0,weights1=left*first[3],right*second[3]
    residual=(np.sum(left*first[2],axis=1)-np.sum(right*second[2],axis=1))
    residual-=np.median(residual[keep])
    inv=np.sqrt(np.sum(weights0**2+weights1**2,axis=1))
    z=np.full(len(residual),np.nan)
    z[keep]=residual[keep]/inv[keep]
    image=z.reshape(SIDE,SIDE)
    correlations=[]
    for u,v in ((image[:,:-1],image[:,1:]),(image[:-1,:],image[1:,:])):
        valid=np.isfinite(u)&np.isfinite(v)
        correlations.append(float(np.corrcoef(u[valid],v[valid])[0,1]) if valid.sum()>2 else None)
    values=[]
    for top in range(0,SIDE,4):
        for left_x in range(0,SIDE,4):
            ids=((top+np.arange(4))[:,None]*SIDE+left_x+np.arange(4)).ravel()
            if not keep[ids].all():
                continue
            numer=float(residual[ids].sum())
            diagonal=float(np.linalg.norm(inv[ids]))
            full=np.hypot(*(aperture_sigma(frame[1][ids].ravel(),weights[ids].ravel())
                            for frame,weights in ((first,weights0),(second,weights1))))
            values.append([numer/diagonal,numer/full,float(full/diagonal)])
    return {"standardizedPixelMad":mad(z[keep]),"lagOneCorrelationXY":correlations,
            "blocks":[list(row) for row in values],
            "medianExpectedBlockIncrease":float(np.median(np.array(values)[:,2])) if values else None}


def measure(ref,frames,shifts,pam,center):
    x,y=map(int,center)
    r=SIDE//2
    roi=np.s_[y-r:y+r,x-r:x+r]
    data=ref[0][roi]
    flags=ref[1][roi]
    if data.shape!=(SIDE,SIDE):
        return {"centerXY":center,"status":"reference-edge"}
    good=(flags==0)&np.isfinite(data)
    valid=data[good]
    if valid.size<.70*data.size:
        return {"centerXY":center,"status":"reference-background-refused"}
    cutoff=np.median(valid)+5*max(mad(valid),1)
    keep=~binary_dilation(~good|(data>cutoff),structure=np.ones((7,7),dtype=bool)).ravel()
    dx,dy=np.meshgrid(np.arange(-r,r),np.arange(-r,r))
    grid=np.column_stack(((dx+x).ravel(),(dy+y).ravel()))
    a,b=[sampling(frame,ref[3].all_pix2world(grid-shift,0),pam) for frame,shift in zip(frames,shifts)]
    if a is None or b is None:
        return {"centerXY":center,"status":"no-common-chip"}
    keep &= a[0]&b[0]
    if keep.sum()<512:
        return {"centerXY":center,"status":"insufficient-common-pixels","validPixels":int(keep.sum())}
    return {"centerXY":center,"status":"diagnostic-counts","validPixels":int(keep.sum()),
            "nearest":read_mode(a,b,keep,4),"bilinear":read_mode(a,b,keep,5)}


if __name__=="__main__":
    archive,a8_path,runtime,scipy,output=map(Path,sys.argv[1:])
    checked(ROOT/"PROTOCOLLO.md",PLAN)
    sys.path[:0]=[str(runtime),str(scipy)]
    from scipy.ndimage import binary_dilation
    directory=ROOT.parent/"BKL046-GO9433-A8-Registrazione-20261210"
    checked(directory/"registra.py",ASTRO)
    astro=runpy.run_path(str(directory/"registra.py"))
    indexed={row["ordinal"]:row for row in json.loads(checked(directory/"riscontro-0.json",REG))["rows"]}
    registrations=[indexed[ordinal] for ordinal in (1079,1152)]
    if any(not row["qualified"] or row["a8Extension"]!=registrations[0]["a8Extension"] for row in registrations):
        raise ValueError("Common A8 registration missing")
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
    a8=load(a8_path,astro["A8"],1.0,"j6mfa8v8q")[registrations[0]["a8Extension"]]
    frames=[]
    for row in registrations:
        exposure=astro["VISITS"][row["visit"]][0]
        entry=api["manifest"][exposure]
        frames.append(load(base/entry["file"],entry["sha256"],10.0,exposure))
    shifts=[np.array(row["translationXY"]) for row in registrations]
    center=np.rint(registrations[0]["registeredCenterXY"]).astype(int)
    rows=[measure(a8,frames,shifts,api["pams"],[int(center[0])+dx,int(center[1])+dy])
          for dy in range(-200,201,100) for dx in range(-200,201,100)]
    accepted=[row for row in rows if row["status"]=="diagnostic-counts"]
    summaries={}
    for mode in ("nearest","bilinear"):
        blocks=np.array([b for row in accepted for b in row[mode]["blocks"]])
        if not len(blocks):
            raise ValueError("No complete blocks")
        summaries[mode]={"completeBlocks":len(blocks),"diagonalNormalizedMad":mad(blocks[:,0]),
                         "reuseNormalizedMad":mad(blocks[:,1]),"medianExpectedIncrease":float(np.median(blocks[:,2])),
                         "medianLagOneXY":np.median([row[mode]["lagOneCorrelationXY"] for row in accepted],axis=0).tolist()}
    report={"schema":"BKL046_GO9433_PHYSICAL_RESAMPLING_NOISE_V1","protocolSha256":PLAN,"registrationSha256":REG,
            "rows":rows,"regionsAccepted":len(accepted),"summary":summaries,"scientificClosures":0,"nativeExecutions":0}
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    print(len(accepted),summaries)
