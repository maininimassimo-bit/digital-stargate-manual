from hashlib import sha256
import json
from pathlib import Path
import sys

UPSTREAM="f9994bb256278b9780ecab157c69deac0377c107884d4a4b37a657f3582516da"


def kernel(distance,method):
    t=abs(distance)
    if method=="bilinear":
        return max(0,1-t)
    if method!="cubicKeys":
        raise ValueError("Unexpected shift kernel")
    a=-0.5
    if t<1:
        return (a+2)*t**3-(a+3)*t*t+1
    if t<2:
        return a*t**3-5*a*t*t+8*a*t-4*a
    return 0


def score(field,science,dq,stars,settings,patch,np):
    height,width=science.shape
    if not all(14<=x<width-14 and 14<=y<height-14 for x,y in stars):
        raise ValueError("Derivative support outside detector")
    flux=patch(science,stars,14).astype(float)
    flags=patch(dq,stars,14).astype(np.uint16)
    def sub(v,x,y):
        return v[:,2+y:27+y,2+x:27+x]
    valid=np.ones((len(stars),25,25),dtype=bool)
    for dx in range(-2,3):
        for dy in range(-2,3):
            values=sub(flux,dx,dy)
            valid &= np.isfinite(values)&((sub(flags,dx,dy)&(0xffff^2050))==0)
    counts=valid.sum(axis=(1,2))
    if counts.min()<300:
        raise ValueError("Insufficient common derivative support")
    ref=sub(flux,0,0)
    xp,xm=sub(flux,1,0),sub(flux,-1,0)
    yp,ym=sub(flux,0,1),sub(flux,0,-1)
    cross=(sub(flux,1,1)-sub(flux,-1,1)-sub(flux,1,-1)+sub(flux,-1,-1))/4
    first=[(xp-xm)/2,(yp-ym)/2]
    second=[xp+xm-2*ref,yp+ym-2*ref,cross]
    y,x=np.mgrid[-12:13,-12:13].astype(float)
    poly=np.column_stack([np.ones(625),x.ravel()/12,y.ravel()/12,
                           (x.ravel()/12)**2,(x*y).ravel()/144,(y.ravel()/12)**2])
    background=settings["background"]
    x_world=np.asarray([s[0] for s in stars])[:,None,None]+x[None,:,:]
    pattern=background["amplitudeDn"]*np.sin(2*np.pi*x_world/background["periodPixels"]+
                                             np.deg2rad(background["phaseDeg"]))
    designs={"gainOnly":[ref],"shift":[ref,*first],"shiftAndCurvature":[ref,*first,*second]}
    weights={}
    conditions={}
    for name,layers in designs.items():
        w=np.zeros((len(stars),len(layers),625))
        condition=[]
        for i,good in enumerate(valid.reshape(-1,625)):
            regressors=np.column_stack([v[i].ravel()[good] for v in layers])
            # Remove nuisance background before normalizing the signal basis.
            q,r=np.linalg.qr(poly[good],mode="reduced")
            if np.linalg.matrix_rank(r)!=r.shape[1]:
                raise ValueError("Background basis lost rank")
            clean=regressors-q@(q.T@regressors)
            scales=np.linalg.norm(clean,axis=0)
            if np.any(scales<=0) or not np.isfinite(scales).all():
                raise ValueError("Pixel derivative basis is degenerate")
            unit=clean/scales
            u,s,v=np.linalg.svd(unit,full_matrices=False)
            k=float(s.max()/s.min())
            if not np.isfinite(k) or k>100:
                raise ValueError("Normalized gain and derivative basis is ill conditioned")
            condition.append(k)
            pinv=(v.T/s)@u.T
            w[i][:,good]=pinv/scales[:,None]
        weights[name]=w
        conditions[name]={"p95":float(np.percentile(condition,95)),"max":max(condition)}

    def model(test,gain,dx,dy):
        delta=np.where(valid,test-ref,0).reshape(-1,625)
        summary={}
        for name,w in weights.items():
            value=np.einsum("ijk,ik->ij",w,delta)
            amp=value[:,0]
            error=abs(100*(amp-gain))
            stats={"p95AbsoluteGainErrorPp":float(np.percentile(error,95)),
                    "medianEstimatedGainPercent":float(np.median(amp)*100)}
            if value.shape[1]>=3:
                shifts=value[:,1:3]/(1+amp[:,None])
                truth=np.asarray([dx,dy])
                distance=np.linalg.norm(shifts-truth,axis=1)
                stats.update(p95VectorShiftErrorPx=float(np.percentile(distance,95)),
                             medianEstimatedShiftPx=np.median(shifts,axis=0).tolist())
            summary[name]=stats
        return summary

    cases=[]
    for method in settings["injectionKernels"]:
        for dx,dy in settings["shiftsPixels"]:
            changed=np.zeros_like(ref)
            for x0 in range(-2,3):
                for y0 in range(-2,3):
                    weight=kernel(dx-x0,method)*kernel(dy-y0,method)
                    if weight:
                        changed+=weight*sub(flux,x0,y0)
            for gain in settings["gains"]:
                cases.append({"field":field,"kernel":method,"trueShiftPx":[dx,dy],
                              "trueGain":gain,"scores":model(changed*(1+gain)+pattern,gain,dx,dy)})
    return {"anchors":len(stars),"minimumCommonPixels":int(counts.min()),
            "basisCondition":conditions,"cases":cases}


def main(deps,inputs,acquisition,anchor_file,oracle_file,upstream,protocol,out):
    sys.path.insert(0,str(deps))
    from astropy.io import fits
    import numpy as np
    raw=upstream.read_bytes()
    if sha256(raw).hexdigest()!=UPSTREAM:
        raise ValueError("Upstream pinned reader changed")
    old={"__name__":"paired_sources"}
    exec(compile(raw,str(upstream),"exec"),old)
    anchors=json.loads(old["lock_bytes"](anchor_file,old["ANCHORS"]))["results"]
    pins=json.loads(old["lock_bytes"](acquisition,old["ACQUISITION"]))
    settings=json.loads(protocol.read_bytes())
    scope={"__name__":"fixed_oracle"}
    exec(compile(old["lock_bytes"](oracle_file,old["METH"]),str(oracle_file),"exec"),scope)
    results={}
    for field in settings["fields"]:
        science=old["pixels"](inputs/f"{field}-sci.fits",pins[field]["science"],fits)
        dq=old["pixels"](inputs/f"{field}-dq.fits",pins[field]["mask"],fits)
        if science.shape!=dq.shape:
            raise ValueError("Detector alignment differs")
        stars=[tuple(p) for p in anchors[field]["anchorPositions"]]
        results[field]=score(field,science,dq,stars,settings,scope["patches"],np)
    result={"fields":results,"protocolSha256":sha256(protocol.read_bytes()).hexdigest(),
            "unchangedWcsInFixture":True,"nativeExecutions":0,"scientificClosures":0}
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
