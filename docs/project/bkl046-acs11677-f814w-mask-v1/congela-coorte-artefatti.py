"""Freeze a DQ4096-blind cohort of isolated, one-visit compact detector peaks."""
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
import sys

base=Path(__file__).resolve().parent
source=Path(r"O:\BKL046-ACS11677-F814W-10s-v1")
sys.path.insert(0,r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np

limits=((45,120),(120,350),(350,4000))
quota=96
margin=12
rng_seed=671046
radius=4
yy,xx=np.mgrid[-radius:radius+1,-radius:radius+1]
r2=yy**2+xx**2
sky_annulus=r2>=12


def sha(p):
    with p.open("rb") as f:return file_digest(f,"sha256").hexdigest()


def load(stack):
    pins=json.loads((base/"inputs.json").read_bytes())["shorts"]
    frames={}
    for root,meta in sorted(pins.items()):
        path=source/"flc"/meta["file"]
        assert sha(path)==meta["sha256"],root
        h=stack.enter_context(fits.open(path,memmap=False))
        frames[root]={}
        for ext in (1,2):
            sci,err,dq=(h[k,ext] for k in ("SCI","ERR","DQ"))
            # Discard archive 4096 before any selection or characterization.
            quality=np.asarray(dq.data,dtype=np.uint16)&0xEFFF
            frames[root][ext]=(sci.data,err.data,quality,WCS(sci.header,fobj=h),sci.header["CCDCHIP"])
    return pins,frames


def window(frame,pos):
    sci,err,dq,_,_=frame
    if not np.isfinite(pos).all():
        return None
    x,y=np.rint(pos).astype(int)
    ny,nx=sci.shape
    if not (margin<=x<nx-margin and margin<=y<ny-margin):
        return None
    ix=np.s_[y-radius:y+radius+1,x-radius:x+radius+1]
    z,e,q=sci[ix],err[ix],dq[ix]
    clean=np.isin(q,[0,64])&np.isfinite(z)&np.isfinite(e)&(e>0)
    if not clean[r2<=5].all() or (clean&sky_annulus).sum()<30:
        return None
    v=z-np.median(z[clean&sky_annulus])
    return v,e,clean


def find_candidates(frame):
    sci,err,dq,_,_=frame
    z=sci[margin:-margin,margin:-margin]
    e=err[margin:-margin,margin:-margin]
    q=dq[margin:-margin,margin:-margin]
    ok=(z>=45)&(z<4050)&(e>0)&(z>=8*e)&np.isin(q,[0,64])
    ymax,xmax=np.nonzero(ok)
    y,x=ymax+margin,xmax+margin
    q=z[ok]
    neighbour=np.maximum.reduce([sci[y+dy,x+dx] for dy in (-1,0,1) for dx in (-1,0,1) if dx or dy])
    choose=neighbour<=0.50*q
    return np.column_stack((x[choose],y[choose]))


def select(root,ext,frames,rng):
    frame=frames[root][ext]
    candidates=find_candidates(frame)
    w=frame[3]
    world=w.all_pix2world(candidates,0)
    other={}
    for target,planes in frames.items():
        if target==root:
            continue
        other[target]={i:f[3].all_world2pix(world,0,quiet=True) for i,f in planes.items()}
    selected=[]
    bands=[0]*len(limits)
    for i in rng.permutation(len(candidates)):
        x,y=map(int,candidates[i])
        target=window(frame,candidates[i])
        if target is None:
            continue
        v,e,quality=target
        peak=float(v[radius,radius])
        index=next((j for j,(lo,hi) in enumerate(limits) if lo<=peak<hi),None)
        if index is None or bands[index]>=quota or peak/e[radius,radius]<8:
            continue
        if vmax(v, (r2>0)&(r2<=2)) > 0.45*peak:
            continue
        comparisons=[]
        ambiguous=False
        for short,coords in other.items():
            seen=[]
            for j,predicted in coords.items():
                match=window(frames[short][j],predicted[i])
                if match is not None:
                    sub,sigma,_=match
                    use=r2<=5
                    seen.append(dict(reference=short,ext=j, peak=float(vmax(sub,use)),
                                     peakSnr=float(vmax(sub/sigma,use))))
            if len(seen)>1 or any(q["peak"]>=.15*peak or q["peakSnr"]>=5 for q in seen):
                ambiguous=True
                break
            comparisons.extend(seen)
        if ambiguous or len(comparisons)<2:
            continue
        selected.append(dict(root=root,ext=ext,chip=int(frame[4]),xy=[x,y],peak=peak,peakBand=index,
                             snr=float(peak/e[radius,radius]),comparison=comparisons))
        bands[index]+=1
        if all(n==quota for n in bands):
            break
    return selected


def vmax(v,mask):
    return float(np.max(v[mask]))


def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    rng=np.random.default_rng(rng_seed)
    with ExitStack() as stack:
        pins,frames=load(stack)
        rows=[point for r in frames for ext in frames[r]
              for point in select(r,ext,frames,rng)]
    assert rows and len({(r["root"],r["ext"],tuple(r["xy"])) for r in rows})==len(rows)
    report=dict(protocol="MASK_BLIND_COMPACT_ONE_VISIT_PEAKS_V1",inputPins=pins, seed=rng_seed,
                bands=limits,quotaPerChipBand=quota,minimumSNR=8,referenceMaximumSNR=5,
                referenceMaxPeakFraction=.15,maximumAdjacentPeakFraction=.45,minimumOtherVisits=2,
                archived4096UsedForSelection=False,candidateMaskUsedForSelection=False,
                population="Morphologically compact transients selected without evaluation masks",
                exactPhysicalTruthEstablished=False,records=rows)
    raw=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    dest=base/"coorte-artefatti-compatti.json"
    if verify:
        assert dest.read_bytes()==raw
    else:
        with dest.open("xb") as f:f.write(raw)
    print(len(rows),sha(dest))

if __name__=="__main__":
    main()
