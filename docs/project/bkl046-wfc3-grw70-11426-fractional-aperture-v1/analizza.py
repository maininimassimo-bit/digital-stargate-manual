from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from math import log10
from pathlib import Path
import sys

PIN = {
    "acquisizione.json": "9ef2ef24e5724285a51a176e36c572b3eaa11171f0d94d900e4cf4829e907c3c",
    "protocollo.json": "a5a55823e81051807d6a72ca341c1044ab0b5b7590a8b69205b75880548a0387",
}
NOISE="306037c4620d42564a971b24b5a199144231a68c246a574c2568c1658f1982ca"
GRID="b8861049b9ed2250244fe0049a4eeb2de96e42a29f117c3a52d8f43001e79a78"
COLORS=("F438W-F606W","F438W-F814W","F606W-F814W")
RESOLUTIONS=(8,16,32,64)


def pin(path,expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Unexpected input: {path}")
    return raw


def freeze(path,value):
    data=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as output:
            output.write(data)
    return sha256(data).hexdigest()


def area_flux(np,gx,gy,valid,data,x,y,r,level):
    dx,dy=np.abs(gx-x),np.abs(gy-y)
    touched=(np.maximum(dx-.5,0)**2+np.maximum(dy-.5,0)**2)<r*r
    if not valid[touched].all():
        return None
    full=(dx+.5)**2+(dy+.5)**2<=r*r
    boundary=touched&~full
    bx,by=np.broadcast_arrays(gx-x,gy-y)
    bx,by=bx[boundary],by[boundary]
    shifted=data[boundary]-level
    inside=float(np.sum(data[full]-level))
    result={}
    for n in RESOLUTIONS:
        offsets=(np.arange(n)+.5)/n-.5
        spans=(bx[:,None,None]+offsets[None,:,None])**2+(by[:,None,None]+offsets[None,None,:])**2
        weights=np.count_nonzero(spans<=r*r,axis=(1,2))/(n*n)
        result[n]=inside+float(np.dot(shifted,weights))
    return result


def frame(np,pam,fits,payload,states,center,plan):
    with fits.open(BytesIO(payload),memmap=False) as image:
        sci,=[h for h in image if h.name=="SCI" and h.header["CCDCHIP"]==1]
        h=sci.header
        err,dq=(image[k,h["EXTVER"]] for k in ("ERR","DQ"))
        sx,sy=(abs(float(h[k])) for k in ("LTV1","LTV2"))
        if not sx.is_integer() or not sy.is_integer():
            raise ValueError("Nonintegral PAM footprint")
        sx,sy=int(sx),int(sy)
        ny,nx=sci.shape
        area=pam[sy:sy+ny,sx:sx+nx]
        signal=sci.data.astype(float)*area
        noise=err.data.astype(float)*area
        clean=(dq.data==0)&np.isfinite(signal)&np.isfinite(noise)&(noise>0)
    yy,xx=np.ogrid[:ny,:nx]
    lo,hi=plan["skyAnnulus"]
    rows=[]
    for old in states:
        shift=old["offsetPx"]
        row=dict(offsetPx=shift,state="INTEGER_"+old["state"])
        rows.append(row)
        if old["state"]!="VALID":
            continue
        x,y=(a+b for a,b in zip(center,shift,strict=True))
        rad=(xx-x)**2+(yy-y)**2
        sky=(rad>=lo*lo)&(rad<=hi*hi)&clean
        if int(sky.sum())!=old["skyPixels"]:
            raise ValueError("Sky support differs from integer aperture")
        level=float(np.median(signal[sky]))
        for r in (5,10):
            replay=float(np.sum(signal[rad<=r*r]-level))
            if abs(replay/old["fluxElectrons"][str(r)]-1)>1e-9:
                raise ValueError("Integer flux did not replay")
        aperture={r:area_flux(np,xx,yy,clean,signal,x,y,r,level) for r in (5,10)}
        if any(v is None for v in aperture.values()):
            row["state"]="FRACTIONAL_DQ_SUPPORT"
            continue
        if any(not 0<aperture[5][n]<aperture[10][n] for n in RESOLUTIONS):
            row["state"]="FRACTIONAL_NONPOSITIVE"
            continue
        growth={str(n):2500*log10(aperture[10][n]/aperture[5][n]) for n in RESOLUTIONS}
        row.update(state="VALID",integerGrowthMmag=old["growthMmag"],fractionalGrowthMmag=growth)
    return rows


def main():
    root,parent,deps,target=map(Path,sys.argv[1:])
    sys.path.insert(0,str(deps))
    import numpy as np
    import astropy
    from astropy.io import fits
    if (np.__version__,astropy.__version__)!=("2.3.5","7.2.0"):
        raise ValueError("Numerical runtime differs")
    noise=json.loads(pin(root/"riscontro-incertezza.json",NOISE))
    grid=json.loads(pin(root/"riscontro-microcentro.json",GRID))
    plan=json.loads(pin(parent/"protocollo.json",PIN["protocollo.json"]))
    capture=json.loads(pin(parent/"acquisizione.json",PIN["acquisizione.json"]))
    files={r["file"]:r["sha256"] for a in capture["records"] for r in a["entries"]}
    pam=fits.getdata(BytesIO(pin(parent/"UVIS1wfc3_map.fits",plan["pam"]["1"])))
    protocol=freeze(root/"protocollo.json",dict(schema="BKL046_IAAU61_FRACTIONAL_APERTURE_V1",parents=PIN,
        noiseReport=NOISE,centerGridReport=GRID,resolutions=RESOLUTIONS,radii=[5,10],
        mask="Any strict geometric circle-square intersection must pass DQ and ERR, independent of sampled resolution.",
        scope="Fractional area assumes a uniform value within a pixel; the original sky median and pointings remain fixed."))
    result=[]
    for a,b in zip(noise["dithers"],grid["dithers"],strict=True):
        if a["dither"]!=b["dither"] or a["states"].keys()!=b["states"].keys():
            raise ValueError("Grid cohort differs")
        bands={band:frame(np,pam,fits,pin(parent/"source"/v["file"],files[v["file"]]),
                          b["states"][band],v["centerXY"],plan) for band,v in a["states"].items()}
        result.append(dict(dither=a["dither"],states=bands))
    summary={}
    for color in COLORS:
        a,b=color.split("-")
        all_frames=[result[g]["states"][band] for g,band in ((0,a),(0,b),(1,a),(1,b))]
        cases=[{tuple(r["offsetPx"]):r for r in f if r["state"]=="VALID"} for f in all_frames]
        shared=sorted(set.intersection(*(set(v) for v in cases)))
        sgn=(1,-1,-1,1)
        spans={}
        for scale in ("integer","8","16","32","64"):
            def growth(row):
                return row["integerGrowthMmag"] if scale=="integer" else row["fractionalGrowthMmag"][scale]
            values={shift:sum(s*growth(rows[shift]) for s,rows in zip(sgn,cases,strict=True)) for shift in shared}
            arrays=[s*np.array([growth(r) for r in rows.values()]) for s,rows in zip(sgn,cases,strict=True)]
            spans[scale]=dict(nominalMmag=values.get((0.,0.)),commonRangeMmag=[min(values.values()),max(values.values())] if values else None,
                independentRangeMmag=[sum(float(v.min()) for v in arrays),sum(float(v.max()) for v in arrays)] if all(v.size for v in arrays) else None)
        convergence=max((abs(r["fractionalGrowthMmag"]["64"]-r["fractionalGrowthMmag"]["32"])
                         for f in cases for r in f.values()),default=None)
        summary[color]=dict(sharedCases=len(shared),validOffsetsByFrame=[len(r) for r in cases],
                            maxFrameChange32To64Mmag=convergence,contrast=spans)
    outcomes=Counter(r["state"] for g in result for f in g["states"].values() for r in f)
    digest=freeze(target,dict(protocolSha256=protocol,summary=summary,dithers=result,offsetOutcomes=dict(outcomes),
                              scientificClosures=0,nativeExecutions=0))
    print(digest,json.dumps(dict(outcomes=outcomes,summary=summary),sort_keys=True))


if __name__=="__main__":
    main()

