"""Freeze lower-amplitude detector transients without looking at either 4096 mask."""
from collections import deque, Counter
from contextlib import ExitStack
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
compact=run_path(str(base/"congela-coorte-artefatti.py"))
np=compact["np"]
radius=6
yy,xx=np.mgrid[-radius:radius+1,-radius:radius+1]
distance=yy*yy+xx*xx
annulus=(distance>=25)&(distance<=52)
seed=671048
quota=64


def component(selection):
    visited=set()
    pending=deque([(radius,radius)])
    while pending:
        y,x=pending.popleft()
        if (y,x) in visited or not (0<=y<selection.shape[0] and 0<=x<selection.shape[1]) or not selection[y,x]:
            continue
        visited.add((y,x))
        pending.extend((y+dy,x+dx) for dy in (-1,0,1) for dx in (-1,0,1) if dx or dy)
    return np.array(sorted(visited),dtype=int)


def trace(frame,x,y):
    sci,err,dq,_,_=frame
    box=np.s_[y-radius:y+radius+1,x-radius:x+radius+1]
    z,e,q=sci[box],err[box],dq[box]
    if (q&(256|2048)).any():
        return None
    good=np.isin(q,[0,64])&np.isfinite(z)&np.isfinite(e)&(e>0)
    sky=annulus&good
    if sky.sum()<35:
        return None
    flux=z-np.median(z[sky])
    peak=float(flux[radius,radius])
    if not 14<=peak<350 or peak/e[radius,radius]<5:
        return None
    bright=good&(flux>=np.maximum(6,3*e))
    points=component(bright)
    if not 3<=len(points)<=21:
        return None
    yx=points-radius
    if np.abs(yx).max()>=radius:
        return None
    vals=flux[tuple(points.T)]
    if peak!=vals.max() or np.count_nonzero(vals==peak)!=1:
        return None
    eig,dir=np.linalg.eigh(np.cov(yx.T))
    if eig[1]<=0 or eig[0]/eig[1] > .20:
        return None
    axis=dir[:,-1]
    span=float(np.ptp(yx@axis))
    if span<2.0 or abs(axis[1]) < .22:
        return None
    by_pixel=[[int(x+dx),int(y+dy),float(signal)]
              for (dy,dx),signal in zip(yx,vals,strict=True)]
    return peak,span,by_pixel


def select(root,ext,frames,rng):
    frame=frames[root][ext]
    sci,err,dq,wcs,chip=frame
    m=compact["margin"]
    z=sci[m:-m,m:-m]
    e=err[m:-m,m:-m]
    dq=dq[m:-m,m:-m]
    good=(z>=14)&(z<400)&(e>0)&(z>=5*e)&np.isin(dq,[0,64])
    ys,xs=np.nonzero(good)
    ys+=m
    xs+=m
    peaks=z[good]
    is_max=peaks>=np.maximum.reduce([sci[ys+dy,xs+dx] for dx in (-1,0,1) for dy in (-1,0,1) if dx or dy])
    candidates=np.column_stack((xs[is_max],ys[is_max]))
    worlds=wcs.all_pix2world(candidates,0)
    other={r:{i:f[3].all_world2pix(worlds,0,quiet=True) for i,f in planes.items()}
           for r,planes in frames.items() if r!=root}
    seen=set()
    rows=[]
    bands=Counter()
    for i in rng.permutation(len(candidates)):
        x,y=map(int,candidates[i])
        if (x,y) in seen:
            continue
        found=trace(frame,x,y)
        if found is None:
            continue
        peak,span,pixels=found
        band="14-65" if peak<65 else "65-350"
        if bands[band]>=quota or any((a,b) in seen for a,b,_ in pixels):
            continue
        reference=[]
        rejected=False
        for r,coords in other.items():
            views=[]
            for j,pos in coords.items():
                cut=compact["window"](frames[r][j],pos[i])
                if cut is not None:
                    z,err,_=cut
                    valid=compact["r2"]<=5
                    views.append(dict(root=r,ext=j,maxElectrons=float(z[valid].max()),
                                      maxSNR=float(np.max(z[valid]/err[valid]))))
            if len(views)>1 or any(x["maxElectrons"]>=.15*peak or x["maxSNR"]>=4.5 for x in views):
                rejected=True
                break
            reference.extend(views)
        if rejected or len(reference)<2:
            continue
        seen.update((a,b) for a,b,_ in pixels)
        rows.append(dict(root=root,ext=ext,chip=int(chip),peakXY=[x,y],peak=peak,
                         peakBand=band,traceSpan=span,footprint=pixels,reference=reference))
        bands[band]+=1
        if len(bands)==2 and all(v==quota for v in bands.values()):
            break
    return rows


def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    rng=np.random.default_rng(seed)
    with ExitStack() as stack:
        pins,frames=compact["load"](stack)
        rows=[r for root,planes in frames.items() for ext in planes for r in select(root,ext,frames,rng)]
    assert rows
    data=dict(protocol="F814W_MASK_BLIND_WEAK_ELONGATED_TRANSIENTS_V1",inputPins=pins,seed=seed,
              quotaPerBandChip=quota,ignore4096DuringSelection=True,anyEvaluationMaskUsed=False,
              minimumOtherVisits=2,minimumPeak=14,maximumPeak=350,minimumTracePixel=6,minimumTracePixelSNR=3.0,minimumPeakSNR=5,
              allowedTraceSize=[3,21],minimumSpanPx=2,maximumCovarianceRatio=.2,records=rows)
    body=(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"coorte-artefatti-deboli.json"
    if verify:
        assert out.read_bytes()==body
    else:
        with out.open("xb") as f:f.write(body)
    print(len(rows),compact["sha"](out))

if __name__=="__main__":
    main()
