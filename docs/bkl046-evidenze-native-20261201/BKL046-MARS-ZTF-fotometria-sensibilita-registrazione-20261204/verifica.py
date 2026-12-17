"""Stress-test paired photometry against residual registration errors."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import types

ROOT=Path(__file__).parent.parent
PRIOR=ROOT/"BKL046-MARS-ZTF-XP-fotometria-appaiata-20261204"
PINS={"verifica.py":"a9bbd2d54e59b313a365948cc6bd30846f80bf8143007888d7b08e0c58943191",
      "misura.py":"e3ca695769f26ec0a0fc5571611a52537a2c5497e34052d1b418dee2be02ecc9"}
STEPS=(.005,.01,.025,.05,.1)
DIRECTIONS=((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1))

def load():
    for name,pin in PINS.items():
        if sha256((PRIOR/name).read_bytes()).hexdigest()!=pin:
            raise ValueError(f"Different paired estimator dependency: {name}")
    m=types.ModuleType("paired_fixture")
    m.__file__=str(PRIOR/"verifica.py")
    exec(compile((PRIOR/"verifica.py").read_bytes(),m.__file__,"exec"),m.__dict__)
    return m

def bilinear(im,dq,dx,dy,np):
    core=im[1:-1,1:-1]
    result=np.zeros_like(core)
    flags=np.zeros_like(dq[1:-1,1:-1])
    h,w=core.shape
    sx,sy=(1 if dx>=0 else -1),(1 if dy>=0 else -1)
    for ix,wx in ((0,1-abs(dx)),(sx,abs(dx))):
        for iy,wy in ((0,1-abs(dy)),(sy,abs(dy))):
            if wx*wy:
                patch=np.s_[1+iy:1+iy+h,1+ix:1+ix+w]
                result+=im[patch]*(wx*wy)
                flags|=dq[patch]
    return result,flags

def metrics(values,radii,np):
    array=np.asarray(values,dtype=float)
    if not len(array):
        raise ValueError("No stars with valid paired photometry")
    return {str(radius):dict(medianSignedPp=float(np.median(array[:,i])),
                             p90AbsolutePp=float(np.quantile(np.abs(array[:,i]),.9)),
                             maxAbsolutePp=float(np.max(np.abs(array[:,i]))))
            for i,radius in enumerate(radii)}

def evaluate(field,meta,starlists,matches,m):
    np=m.np
    sources=m.sources
    im,dq=(m.fits.getdata(sources.checked(sources.INPUTS/f"{field}-{ending}.fits",meta[role]["sha256"]),
                        memmap=False) for role,ending in (("science","sci"),("mask","dq")))
    by_id={row["gaiaSource"]:row for row in matches}
    if len(by_id)!=len(matches) or im.shape!=dq.shape:
        raise ValueError("Image, mask, or matches differ")
    scenarios=[(0.,0.,0.)]
    for step in STEPS:
        for xx,yy in DIRECTIONS:
            norm=(xx*xx+yy*yy)**.5
            scenarios.append((step,step*xx/norm,step*yy/norm))
    errors={s:{} for s in scenarios}
    star_ids={s:set() for s in scenarios}
    reasons={s:{} for s in scenarios}
    pad=m.half+1
    for ref in starlists:
        row=by_id[ref["gaiaSource"]]
        if (row["ztfSource"]!=ref["ztfSource"] or row["sector"]!=ref["sector"]):
            raise ValueError("Frozen source selection changed")
        x,y=row["peak"]
        if not (pad<=x<im.shape[1]-pad and pad<=y<im.shape[0]-pad):
            raise ValueError("Crop does not include bilinear support")
        data=im[y-pad:y+pad+1,x-pad:x+pad+1].astype(float)
        mask=dq[y-pad:y+pad+1,x-pad:x+pad+1]
        original=data[1:-1,1:-1]
        before_mask=mask[1:-1,1:-1]
        for s in scenarios:
            _,dx,dy=s
            shifted,flags=bilinear(data,mask,dx,dy,np)
            try:
                pair=m.measure.paired_apertures(original,shifted*1.02+25,before_mask,flags,
                                                radii=m.radii,annulus=m.annulus,minimum=m.minimum)
            except m.measure.PairDomainError as error:
                code=str(error)
                reasons[s][code]=reasons[s].get(code,0)+1
                continue
            err=[(pair["flux"][str(r)]["fractionalChange"]-.02)*100 for r in m.radii]
            errors[s][ref["gaiaSource"]]=err
            star_ids[s].add(ref["gaiaSource"])
    if len(errors[scenarios[0]])!={"Orion":224,"M20":307}[field] or np.max(np.abs(list(errors[scenarios[0]].values())))>5e-12:
        raise ValueError("Zero-displacement control failed")
    out={}
    for step in (0.,*STEPS):
        group=[s for s in scenarios if s[0]==step]
        shared=sorted(set.intersection(*(star_ids[s] for s in group)))
        rows=[]
        for s in group:
            if len(errors[s])+sum(reasons[s].values())!=len(starlists):
                raise ValueError("Incomplete accounting of frozen sample")
            rows.append(dict(dx=s[1],dy=s[2],accepted=len(errors[s]),rejected=reasons[s],
                             errors=metrics(list(errors[s].values()),m.radii,np),
                             sharedErrors=metrics([errors[s][star] for star in shared],m.radii,np)))
        out[str(step)]=dict(directions=rows,starsAcceptedAllDirections=len(shared),
                            worstDirectionalP90AbsPp={str(r):max(row["errors"][str(r)]["p90AbsolutePp"] for row in rows)
                                                      for r in m.radii})
    return out

def main():
    m=load()
    a=m.np.arange(25).reshape(5,5).astype(float)
    q=m.np.zeros(a.shape,dtype=m.np.uint16)
    q[2,2]=4
    shifted,flags=bilinear(a,q,.25,-.5,m.np)
    assert m.np.allclose(shifted,a[1:-1,1:-1]+.25-2.5)
    assert flags.sum()==16
    meta,original,matches=m.preflight()
    results={name:evaluate(name,meta[name],original["results"][name]["records"],matches[name]["records"],m)
             for name in ("Orion","M20")}
    payload=dict(schema="BKL046_MARS_PAIRED_PHOTOMETRY_RESIDUAL_SHIFT_V1",results=results,
                 pairedEstimatorDependencies=PINS, protocolSha256=m.pin, injectedGainPercent=2,
                 injectedPedestalDn=25, syntheticInterpolation="bilinear with union of contributing DQ flags",
                 nativeExecutions=0, scientificClosures=0)
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(payload,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")

if __name__=="__main__":
    main()
