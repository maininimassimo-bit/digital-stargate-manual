"""Evaluate a held-out triangle registration of Deep47Tuc and HSC positions."""
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import csv
import io
import json
import sys
import warnings


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
DEEP=Path("O:/BKL046-ACS11677-DEEP47TUC-v1")
PINS={"catalogue":"bcedbc057f9fc1a1dd0fb6d7c02a80a48c04ece8be041ef2ef90748f78d7a943",
      "header":"098cdd4cb10134690dd3f180012536dde71b02b2f501cf9bd4bc43818563f784",
      "hsc":"483f658534a6844eeafeccfdfc4e5a3d6ffc9e5a5169808dae65da34deff470b",
      "positions":"9ab33611afe7f2b43e15f2cdeb72a48dc80de29001386185bb0290f2afb4c2bb"}
OFFSET=(2515,3750)
PIVOT=complex(425,425)
RADIUS=1.5
SHIFT_LIMIT=160
SCALE_MIN,SCALE_MAX=.90,1.10
NULLS=(12,-12,12j,-12j,18+18j,-18+18j,18-18j,-18-18j)


def read(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PINS[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw


def pack(values):
    return values[...,0]+1j*values[...,1]


def unpack(values,np):
    return np.stack((values.real,values.imag),axis=-1)


def triangle_library(points,np,tree_class):
    _,near=tree_class(unpack(points,np)).query(unpack(points,np),k=min(13,len(points)))
    indices=sorted({tuple(sorted((i,int(j),int(k)))) for i,neighbors in enumerate(near)
                    for j,k in combinations(neighbors[1:],2) if i not in (j,k)})
    values=points[np.array(indices)]
    opposite=np.abs(values[:,[1,2,0]]-values[:,[2,0,1]])
    order=np.argsort(opposite,axis=1)
    sides=np.take_along_axis(opposite,order,axis=1)
    valid=(sides[:,2]>=25)&(sides[:,2]<=200)&(sides[:,0]/sides[:,2]>.25)&(
           (sides[:,0]+sides[:,1]-sides[:,2])/sides[:,2]>.06)&(
           np.diff(sides,axis=1).min(axis=1)/sides[:,2]>.025)
    return (sides[valid,:2]/sides[valid,2,None],
            np.take_along_axis(values,order,axis=1)[valid],sides[valid,2])


def fit(a,b,np,reflected=False):
    if reflected:
        a=a.conj()
    centre_a=a.mean(axis=-1)
    centre_b=b.mean(axis=-1)
    ac=a-centre_a[...,None]
    bc=b-centre_b[...,None]
    slope=np.sum(ac.conj()*bc,axis=-1)/np.sum(np.abs(ac)**2,axis=-1)
    intercept=centre_b-slope*centre_a
    return slope,intercept


def solve(points,destination,withheld,np,tree_class):
    base=points[~withheld]
    sky_test=points[withheld]
    sky_feat,sky_tri,sky_length=triangle_library(base,np,tree_class)
    pix_feat,pix_tri,pix_length=triangle_library(destination,np,tree_class)
    distances,near=tree_class(pix_feat).query(sky_feat,k=5,distance_upper_bound=.015)
    select=distances<.015
    src_idx=np.repeat(np.arange(len(sky_feat))[:,None],5,axis=1)[select]
    dst_idx=near[select]
    ratio=pix_length[dst_idx]/sky_length[src_idx]
    scales=(ratio>=SCALE_MIN)&(ratio<=SCALE_MAX)
    a,b=sky_tri[src_idx[scales]],pix_tri[dst_idx[scales]]
    tree=tree_class(unpack(destination,np))

    def associations(source,s,t,excluded=()):
        d,j=tree.query(unpack(s*source+t,np))
        used=set(excluded)
        out=[]
        for distance,i,k in sorted(zip(d,range(len(source)),j)):
            if distance<=RADIUS and k not in used:
                used.add(k)
                out.append((float(distance),i,int(k)))
        return out

    profiles=[]
    for reflected in (False,True):
        slopes,intercepts=fit(a,b,np,reflected)
        transformed=slopes[:,None]*(a.conj() if reflected else a)+intercepts[:,None]
        centre=PIVOT.conjugate() if reflected else PIVOT
        viable=(np.max(np.abs(transformed-b),axis=1)<=2.5)&(
            np.abs(slopes*centre+intercepts-PIVOT)<=SHIFT_LIMIT)&(
            np.abs(slopes)>=SCALE_MIN)&(np.abs(slopes)<=SCALE_MAX)
        slopes,intercepts=slopes[viable],intercepts[viable]
        if not len(slopes):
            continue
        training=base.conj() if reflected else base
        hypothesis=slopes[:,None]*training+intercepts[:,None]
        d,_=tree.query(unpack(hypothesis,np))
        counts=(d<=RADIUS).sum(axis=1)
        for index in np.argsort(-counts,kind="stable")[:80]:
            s,t=slopes[index],intercepts[index]
            pairs=associations(training,s,t)
            if len(pairs)<3:
                continue
            s,t=fit(np.array([training[i] for _,i,_ in pairs]),
                    np.array([destination[j] for _,_,j in pairs]),np)
            if not SCALE_MIN<=abs(s)<=SCALE_MAX or abs(s*centre+t-PIVOT)>SHIFT_LIMIT:
                continue
            pairs=associations(training,s,t)
            if pairs:
                profiles.append((len(pairs),sum(row[0] for row in pairs),reflected,s,t,pairs,len(slopes)))
    if not profiles:
        return {"trained":0,"withheld":0,"qualified":False}
    trained,_,reflection,s,t,training_pairs,seeds=sorted(
        profiles,key=lambda row:(-row[0],row[1],row[2],row[3].real,row[3].imag,row[4].real,row[4].imag))[0]
    sky_test=sky_test.conj() if reflection else sky_test
    used={j for _,_,j in training_pairs}
    held=associations(sky_test,s,t,used)
    null=[len(associations(sky_test,s,t+delta,used)) for delta in NULLS]
    p90=float(np.quantile([distance for distance,_,_ in held],.9)) if held else None
    return dict(trained=trained,withheld=len(held),qualified=trained>=8 and len(held)>=4
                and len(held)>max(null) and p90<=RADIUS, reflected=reflection,scale=float(abs(s)),
                rotationDegrees=float(np.degrees(np.angle(s))),translationAtPivotPixels=float(abs(
                    s*(PIVOT.conjugate() if reflection else PIVOT)+t-PIVOT)),
                withheldP90Pixels=p90,withheldCountsUnderShiftedControls=null,boundedSeedsOfChosenParity=seeds,
                complexSlope=[float(s.real),float(s.imag)],intercept=[float(t.real),float(t.imag)])


def main():
    report=Path(sys.argv[1])
    sys.path[0:0]=[str(BASE/"BKL046-F656N-NGC6440-pairability-20261204"/"runtime-scipy"),
                   "O:/BKL046-ACS-WFC-runtime-7.2.0"]
    import numpy as np
    from astropy.io.fits import Header
    from astropy.wcs import WCS,FITSFixedWarning
    from scipy.spatial import cKDTree

    header=Header.fromstring(read(DEEP/"drz-primary-header.fits","header").decode("ascii"),sep="")
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=FITSFixedWarning)
        wcs=WCS(header)
    catalogue=np.loadtxt(io.BytesIO(read(DEEP/"catalog.txt","catalogue")),comments="#")
    physical=catalogue[:,1:3]-1-OFFSET
    keep=np.all((physical>0)&(physical<850),axis=1)
    pix=physical[keep][np.argsort(catalogue[keep,3],kind="stable")][:250]
    target_raw=read(BASE/"BKL046-GO9433-Deep47Tuc-blend-HSC-20261204"/"riscontro.json","positions")
    targets=np.asarray(json.loads(target_raw)["candidateMosaicPixelPositions"])-OFFSET
    hsc=csv.DictReader(io.StringIO(read(BASE/"BKL046-GO9433-picchi-HSC-astrometria-locale-20261204"/"hsc-astrometria.csv",
                                       "hsc").decode("utf-8-sig")))
    rows=sorted((row for row in hsc if row["A_F606W"] and int(row["A_F606W_N"] or 0)>=4 and row["AbsCorr"]=="Y"),
                key=lambda row:float(row["A_F606W"]))
    projected=wcs.all_world2pix([[float(row["MatchRA"]),float(row["MatchDec"])] for row in rows],0)-OFFSET
    outside=np.linalg.norm(projected[:,None,:]-targets[None,:,:],axis=2).min(axis=1)>55
    sky=projected[outside&np.all((projected>SHIFT_LIMIT+10)&(projected<850-SHIFT_LIMIT-10),axis=1)][:90]
    withheld=np.arange(len(sky))%3==0
    check=np.array([0,5+2j,3+9j])
    s,t=fit(check,check*(1.02+.03j)+(2+1j),np)
    assert abs(s-(1.02+.03j))<1e-12 and abs(t-(2+1j))<1e-12
    rng=np.random.default_rng(4137)
    fixture=pack(rng.uniform(200,650,(64,2)))
    centre=PIVOT
    basis=1.02*np.exp(.23j)
    shift=centre+20-11j-basis*centre
    truth=basis*fixture+shift
    noise=pack(rng.uniform(0,850,(150,2)))
    parked=np.arange(len(fixture))%3==0
    reproduced=solve(fixture,np.r_[truth,noise],parked,np,cKDTree)
    assert reproduced["qualified"] and reproduced["withheld"]==np.count_nonzero(parked)
    registration=solve(pack(sky),pack(pix),withheld,np,cKDTree)
    result=dict(schema="BKL046_DEEP47TUC_TRIANGLE_SIMILARITY_V1",pins=PINS,
                candidateSkyAnchors=len(sky),nativeCatalogueAnchors=len(pix),registration=registration,
                heldCandidatesExcluded=True,syntheticPositiveRecovered=True,astrometricSourceClassificationQualified=False,
                scientificClosures=0,nativeExecutions=0)
    with report.open("x",encoding="utf-8") as file:
        json.dump(result,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    print(json.dumps(result))


if __name__=="__main__":
    main()
