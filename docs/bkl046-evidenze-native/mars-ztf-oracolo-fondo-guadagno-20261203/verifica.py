from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys

ANCHORS="383dc1789ee8eea56af49327b1b0bda5a3290ea44f98e1f13b0b93e427026841"
ACQUISITION="c3cc5bb7e3c76861f02f5400321e52f8c02f48e3d810bf945cceaf9dc1da3c9c"
METH="c41359c2ea48c2d0a711a17a3a058b17b180e6ac57fbac7aa968163e3c3b4022"


def lock_bytes(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw


def pixels(path,pin,fits):
    if path.stat().st_size!=pin["byteLength"]:
        raise ValueError(f"Unexpected length: {path.name}")
    with path.open("rb") as f:
        if file_digest(f,"sha256").hexdigest()!=pin["sha256"]:
            raise ValueError(f"SHA256 mismatch: {path.name}")
    return fits.getdata(path,memmap=False)


def percentile(values,np):
    return {"medianErrorPp":float(np.median(values)),
            "p95AbsoluteErrorPp":float(np.percentile(abs(values),95))}


def estimate(field,science,dq,stars,settings,patch,np):
    h,w=science.shape
    if not all(13<=x<w-13 and 13<=y<h-13 for x,y in stars):
        raise ValueError("Frozen population cannot support registration control")
    base=patch(science,stars,12).astype(float)
    shifted=patch(science,[(x+1,y) for x,y in stars],12).astype(float)
    good=(patch(dq,stars,12).astype(np.uint16)&(0xffff^2050))==0
    y,x=np.mgrid[-12:13,-12:13]
    radius=np.hypot(x,y)
    aperture=radius<=7
    annulus=(8<=radius)&(radius<=12)
    if not good[:,aperture].all() or (good[:,annulus].sum(axis=1)<.75*annulus.sum()).any():
        raise ValueError("Frozen photometric aperture support changed")
    if not np.isfinite(base).all() or not np.isfinite(shifted).all():
        raise ValueError("Fixture has nonfinite samples")
    sky=good[:,annulus]
    cut=np.where(sky,base[:,annulus],np.nan)
    reference_flux=(base[:,aperture]-np.nanmedian(cut,axis=1)[:,None]).sum(axis=1)
    if (reference_flux<=0).any():
        raise ValueError("Invalid reference flux")
    offsets={k:np.asarray([star[i] for star in stars])[:,None,None]+axis[None,:,:]
             for k,i,axis in (("x",0,x),("y",1,y))}
    weights={}
    for degree in settings["localBackgroundDegrees"]:
        basis=np.column_stack([(x/12).ravel()**j*(y/12).ravel()**(total-j)
                               for total in range(degree+1) for j in range(total+1)])
        weight=np.zeros((len(stars),25*25),dtype=float)
        for i,(ref,use) in enumerate(zip(base.reshape(-1,625),good.reshape(-1,625),strict=True)):
            q,r=np.linalg.qr(basis[use],mode="reduced")
            if np.linalg.matrix_rank(r)!=r.shape[1]:
                raise ValueError("Masked polynomial is rank deficient")
            residual=ref[use]-q@(q.T@ref[use])
            norm=residual@residual
            if norm<=0 or not np.isfinite(norm):
                raise ValueError("Gain and background are degenerate")
            weight[i,use]=residual/norm
        weights[degree]=weight

    def compare(delta,gain):
        treated=base+delta
        flux=(treated[:,aperture]-np.nanmedian(np.where(sky,treated[:,annulus],np.nan),axis=1)[:,None]).sum(axis=1)
        result={"annulus":percentile(100*(flux/reference_flux-1-gain),np)}
        for degree,weight in weights.items():
            estimated=np.sum(weight*delta.reshape(-1,625),axis=1)
            result[f"pairedDegree{degree}"]=percentile(100*(estimated-gain),np)
        return result

    cases=[]
    for direction in settings["directions"]:
        for period in settings["periodPixels"]:
            for phase in settings["phasesDeg"]:
                profile=settings["amplitudeDn"]*np.sin(2*np.pi*offsets[direction]/period+np.deg2rad(phase))
                for gain in settings["gains"]:
                    cases.append({"field":field,"axis":direction,"periodPixels":period,"phaseDeg":phase,"trueGain":gain,
                                  "scores":compare(profile+gain*base,gain)})
    control=settings["perturbationControl"]
    if control["axis"]!="x":
        raise ValueError("Shift control axis differs")
    displacement=compare((shifted-base)*control["shiftPixels"],0)
    identity=compare(np.zeros_like(base),0)
    if max(row["p95AbsoluteErrorPp"] for row in identity.values())>1e-10:
        raise ValueError("Identity check failed")
    return {"anchors":len(stars),"cases":cases,"shiftControlScores":displacement,"identityScores":identity}


def main(deps,inputs,acquisition,anchor_file,oracle_file,protocol,out):
    sys.path.insert(0,str(deps))
    from astropy.io import fits
    import numpy as np
    anchors=json.loads(lock_bytes(anchor_file,ANCHORS))["results"]
    pins=json.loads(lock_bytes(acquisition,ACQUISITION))
    settings=json.loads(protocol.read_bytes())
    scope={"__name__":"fixed_oracle"}
    exec(compile(lock_bytes(oracle_file,METH),str(oracle_file),"exec"),scope)
    results={}
    for field in settings["fields"]:
        science=pixels(inputs/f"{field}-sci.fits",pins[field]["science"],fits)
        dq=pixels(inputs/f"{field}-dq.fits",pins[field]["mask"],fits)
        if science.shape!=dq.shape:
            raise ValueError("Detector alignment differs")
        stars=[tuple(p) for p in anchors[field]["anchorPositions"]]
        results[field]=estimate(field,science,dq,stars,settings,scope["patches"],np)
    result={"fields":results,"protocolSha256":sha256(protocol.read_bytes()).hexdigest(),
            "nativeExecutions":0,"scientificClosures":0}
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
