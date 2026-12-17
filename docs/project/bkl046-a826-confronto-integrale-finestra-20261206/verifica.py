"""Compare a MUSE window cube with the corresponding directly sampled full cube."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import sys

SPATIAL = ("CRPIX1","CRPIX2","CRVAL1","CRVAL2","CTYPE1","CTYPE2","CUNIT1","CUNIT2",
           "CD1_1","CD1_2","CD2_1","CD2_2")
SPECTRAL = ("CTYPE3","CUNIT3","CRVAL3","CRPIX3","CD3_3")
CROSS = ("CD1_3","CD2_3","CD3_1","CD3_2")


def pin(path, expected):
    with path.open("rb") as f:
        if file_digest(f,"sha256").hexdigest()!=expected:
            raise ValueError(f"{path.name}: fingerprint differs")


def geometry(hdu,np):
    h=hdu.header
    for name in (*SPATIAL,*SPECTRAL,*CROSS):
        if h.count(name)!=1:
            raise ValueError(f"WCS card missing or repeated: {name}")
    if hdu.data.ndim!=3 or h["CTYPE3"]!="AWAV" or h["CUNIT3"]!="Angstrom" or h["CD3_3"]<=0:
        raise ValueError("Spectral grid differs")
    if any(h[k]!=0 for k in CROSS):
        raise ValueError("WCS axes are coupled")
    z=h["CRVAL3"]+(np.arange(hdu.data.shape[0])+1-h["CRPIX3"])*h["CD3_3"]
    return hdu.data.shape,tuple(h[k] for k in SPATIAL),z


def spatial_same(left,right,np):
    return all(a==b if isinstance(a,str) else np.isclose(a,b,rtol=0,atol=1e-12)
               for a,b in zip(left,right,strict=True))


def difference(left,right,np):
    a,b=np.isfinite(left),np.isfinite(right)
    delta=right[a&b]-left[a&b]
    return {"finiteInFull":int(a.sum()),"finiteInWindow":int(b.sum()),
            "finiteSupportDifferences":int(np.count_nonzero(a^b)),"finitePairs":int(delta.size),
            "differingFiniteValues":int(np.count_nonzero(delta)),
            "maxAbsoluteDifference":float(np.max(np.abs(delta))) if delta.size else None,
            "rmsDifference":float(np.sqrt(np.mean(delta**2))) if delta.size else None}


def planes(ext,where):
    import numpy as np
    return np.stack([ext.data[i].astype(np.float64) for i in where])


def compare(big,small,fits,np):
    with fits.open(big,memmap=True) as a, fits.open(small,memmap=True) as b:
        full_shape,full_sky,allwaves=geometry(a["DATA"],np)
        small_shape,small_sky,winwaves=geometry(b["DATA"],np)
        if small_shape[0]!=11 or full_shape[0]<=11 or full_shape[1:]!=small_shape[1:]:
            raise ValueError("Cubes have different spatial coverage or unexpected spectral depth")
        if not spatial_same(full_sky,small_sky,np):
            raise ValueError("Spatial WCS differs")
        wave_matches=[np.flatnonzero(np.abs(allwaves-x)<=1e-9) for x in winwaves]
        if any(len(i)!=1 for i in wave_matches):
            raise ValueError("Window spectral centers have no direct full match")
        z=[int(i[0]) for i in wave_matches]
        if z!=list(range(z[0],z[0]+11)) or z[0]==0 or z[-1]==full_shape[0]-1:
            raise ValueError("Window is not an interior contiguous part of the full grid")
        core=list(range(3,8))
        ia=[z[i] for i in core]
        by_hdu={}
        for hdu in ("DATA","STAT"):
            for cube,shape,sky,waves in [(a,full_shape,full_sky,allwaves),(b,small_shape,small_sky,winwaves)]:
                q,p,l=geometry(cube[hdu],np)
                if q!=shape or not spatial_same(p,sky,np) or not np.array_equal(l,waves):
                    raise ValueError(f"{hdu} grid differs from DATA")
            if not a[hdu].header.get("BUNIT") or a[hdu].header["BUNIT"]!=b[hdu].header.get("BUNIT"):
                raise ValueError(f"{hdu} units differ")
            by_hdu[hdu]=(planes(a[hdu],ia),planes(b[hdu],core))
        dq_presence=("DQ" in a,"DQ" in b)
        if dq_presence[0]!=dq_presence[1]:
            raise ValueError("DQ presence differs")
        dq_equivalent=None
        if dq_presence[0]:
            for cube,shape,sky,waves in [(a,full_shape,full_sky,allwaves),(b,small_shape,small_sky,winwaves)]:
                q,p,l=geometry(cube["DQ"],np)
                if q!=shape or not spatial_same(p,sky,np) or not np.array_equal(l,waves):
                    raise ValueError("DQ grid differs from DATA")
            dq_equivalent=bool(np.array_equal(planes(a["DQ"],ia),planes(b["DQ"],core),equal_nan=True))
        flux1,flux2=by_hdu["DATA"]
        var1,var2=by_hdu["STAT"]
        support1=np.isfinite(flux1)&np.isfinite(var1)&(var1>0)
        support2=np.isfinite(flux2)&np.isfinite(var2)&(var2>0)
        metrics={}
        for lo,hi in [(1,3),(0,4)]:
            x,y=flux1[2]-.5*(flux1[lo]+flux1[hi]),flux2[2]-.5*(flux2[lo]+flux2[hi])
            m1=np.all(support1[[lo,2,hi]],axis=0)
            m2=np.all(support2[[lo,2,hi]],axis=0)
            entry=difference(np.where(m1,x,np.nan),np.where(m2,y,np.nan),np)
            wsp=m1&m2
            entry["medianSignedDifference"]=float(np.median(y[wsp]-x[wsp])) if wsp.any() else None
            metrics[f"{lo},2,{hi}"]=entry
        plane_metrics={k:[difference(ae,be,np) for ae,be in zip(*v,strict=True)] for k,v in by_hdu.items()}
        finite_agree=all(row["finitePairs"]>0 and row["finiteSupportDifferences"]==row["differingFiniteValues"]==0
                         for rows in plane_metrics.values() for row in rows)
        return {"requestedFiveCentersAngstrom":winwaves[3:8].tolist(),
                "directSourcePlaneIndexes":ia,"windowPlaneIndexes":core,"commonSpatialShapeYX":list(small_shape[1:]),
                "individualPlaneMeasures":plane_metrics,"controlContrastMeasures":metrics,
                "positiveFiniteSupportDifferences":int(np.count_nonzero(support1^support2)),
                "dqHduPresent":dq_presence[0],"dqExactWhenPresent":dq_equivalent,
                "dataStatAndSupportExactlyEqual":finite_agree and bool(np.array_equal(support1,support2)),
                "actualReducedTableSharedVerifiedByThisTool":False,"scientificClosure":False}


def main():
    parser=ArgumentParser(description=__doc__)
    for name in ("runtime","full","window","output"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--full-sha256",required=True)
    parser.add_argument("--window-sha256",required=True)
    args=parser.parse_args()
    sys.path.insert(0,str(args.runtime))
    import numpy as np
    from astropy.io import fits
    pin(args.full,args.full_sha256)
    pin(args.window,args.window_sha256)
    result=compare(args.full,args.window,fits,np)
    result.update(fullSha256=args.full_sha256,windowSha256=args.window_sha256)
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()