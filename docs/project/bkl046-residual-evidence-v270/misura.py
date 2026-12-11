from collections import deque
from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
from pathlib import Path
import runpy
import sys

root=Path(__file__).resolve().parent
adc=Path("O:/BKL046-Omega-UVIS-veto-ADC-v1")
short=Path("O:/BKL046-Omega-UVIS-ADC-riferimenti-brevi-v1")
src=Path("O:/BKL046-UVIS-F814W-replica-archivio-v1")
fpr=Path("O:/BKL046-UVIS-F814W-omega-FPR-v1")
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
from astropy.coordinates import SkyCoord
import astropy.units as u
from astropy.wcs import WCS
import numpy as np

def checked(path, expected):
    with path.open("rb") as f:
        assert file_digest(f,"sha256").hexdigest()==expected,path
    return path

def get(path,pin):
    return json.loads(checked(path,pin).read_bytes())

def full_well_connected(q, seed):
    hit=(q&256)!=0
    seen=set()
    queue=deque(seed)
    ny,nx=hit.shape
    while queue:
        y,x=queue.popleft()
        if (y,x) in seen or not (0<=y<ny and 0<=x<nx and hit[y,x]):
            continue
        seen.add((y,x))
        queue.extend((y+dy,x+dx) for dy in (-1,0,1) for dx in (-1,0,1) if dx or dy)
    assert seen and set(seed)<=seen
    ys,xs=np.asarray(sorted(seen)).T
    return dict(pixels=len(seen),verticalExtent=int(np.ptp(ys)+1),
        touchesReadoutBoundary=bool((ys==0).any() or (ys==ny-1).any() or (xs==0).any() or (xs==nx-1).any()))

def detector_xy(table, world):
    w,offset,matrix,_=table
    return offset + w.all_world2pix(world,0,quiet=True) @ matrix

def supports(point, radius, table, steps):
    grid=(np.arange(-steps,steps)+0.5)/steps
    x,y=np.meshgrid(grid,grid)
    r=np.hypot(x,y)
    circle=r<=1
    sky=point.directional_offset_by(np.arctan2(x[circle],y[circle])*u.rad,r[circle]*radius*u.arcsec)
    world=np.column_stack((sky.ra.deg,sky.dec.deg))
    centers={}
    hits=[]
    for number, row in table.items():
        xy=detector_xy(row,world)
        ny,nx=row[-1].shape
        centers[number]=detector_xy(row,np.array([[point.ra.deg,point.dec.deg]]))[0].tolist()
        valid=np.isfinite(xy).all(axis=1)&(xy[:,0]>=-.5)&(xy[:,0]<nx-.5)&(xy[:,1]>=-.5)&(xy[:,1]<ny-.5)
        hits.append(valid)
    return dict(fraction=float(np.logical_or.reduce(hits).mean()),
                perChip={k:float(v.mean()) for k,v in zip(table,hits,strict=True)},
                centerByChip=centers)

def main():
    raw=(root/"protocollo.json").read_bytes()
    p=json.loads(raw)
    ledger=get(adc/"riscontro-posizioni.json",p["sourceADC"])
    references=get(short/"riscontro.json",p["shortComparison"])
    verified=[r for r in references["records"] if any(q.get("withinFive") for q in r["secondReferences"].values())]
    assert len(verified)==1
    selected=verified[0]["adcPair"]
    pieces=runpy.run_path(str(checked(adc/"posizioni-ADC.py",p["adcEngine"])))["pieces"]
    frames={q["root"]:q for q in get(src/"riscontro-impronte-omega12339.json",p["footprint"])["frames"]}
    fits_solutions=get(fpr/"riscontro-astrometria-fpr-v2.json",p["fpr"])["frames"]
    tables={}
    trails={}
    with ExitStack() as stack:
        for rid in p["exposures"]:
            frame=frames[rid]
            h=stack.enter_context(fits.open(checked(src/"flc"/frame["leaf"],frame["sha256"]),memmap=False))
            assert h[0].header["EXPTIME"]==697 and h[0].header["DETECTOR"]=="UVIS"
            table={}
            parts=[]
            for s in (e for e in h if e.name=="SCI"):
                chip=s.header["CCDCHIP"]
                q=np.asarray(h["DQ",s.ver].data,dtype=np.uint16)
                fit=fits_solutions[rid]["chips"][str(chip)]
                assert fit["status"]=="PASS" and q.shape==(2051,4096)
                coef=np.array(fit["coef"])
                table[chip]=(WCS(s.header,fobj=h).celestial,coef[0],np.eye(2)+coef[1:]/4096,q)
                for pt in pieces(q):
                    centers=np.mean(pt,axis=0)[::-1]
                    y,x=centers[::-1]
                    observed=ledger["clusters"][rid][len(parts)]
                    assert observed["chip"]==chip and observed["adcPixels"]==len(pt)
                    assert np.allclose(observed["detectorXY"],centers)
                    parts.append(dict(adcPixels=len(pt),centerRowEdgePixels=float(min(y,2050-y)),
                        adcTouchesBoundary=any(y in (0,2050) or x in (0,4095) for y,x in pt),
                        fullWell=full_well_connected(q,pt)))
            assert len(parts)==ledger["clusterCounts"][rid]
            tables[rid],trails[rid]=table,parts
    records=[]
    for matched in ledger["matches"]:
        entries=[ledger["clusters"][rid][i] for rid,i in zip(p["exposures"],matched["pair"],strict=True)]
        a,b=(SkyCoord(*c["sky"],unit="deg") for c in entries)
        center=a.directional_offset_by(a.position_angle(b),a.separation(b)/2)
        trials={}
        exposure_trails={}
        for rid,index in zip(p["exposures"],matched["pair"],strict=True):
            exposure_trails[rid]=trails[rid][index]
            trials[rid]=[]
            for radius in p["apertureRadiiPixels"]:
                r=radius*p["plateScaleArcsec"]
                coarse,fine=(supports(center,r,tables[rid],steps) for steps in p["halfGrid"])
                assert abs(coarse["fraction"]-fine["fraction"])<=0.006
                trials[rid].append(dict(radiusPixels=radius,**fine))
        records.append(dict(adcPair=matched["pair"],hasQualifiedShortReference=matched["pair"]==selected,
                            apertureGeometry=trials,longTrails=exposure_trails))
    assert len(records)==17
    case,=(x for x in records if x["hasQualifiedShortReference"])
    over=sum(all(row["fraction"]>=p["upperSupportRequired"] for rs in x["apertureGeometry"].values()
                 for row in rs if row["radiusPixels"]==12) for x in records)
    total=sum(x["centerRowEdgePixels"]<=2 for row in records for x in row["longTrails"].values())
    summary=dict(protocolSha256=sha256(raw).hexdigest(),matchedPairs=len(records),instancesWithinTwoRows=total,
                 pairsPassingGeometric12=over,qualifiedShortPair=case,
                 scientificClosures=0,nativeRuns=0,records=records)
    data=(json.dumps(summary,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    dest=root/"riscontro.json"
    if sys.argv[1:]==["--verify"]:
        assert dest.read_bytes()==data
    else:
        with dest.open("xb") as f:f.write(data)
    print(json.dumps({k:v for k,v in summary.items() if k!="records"},indent=2))

if __name__=="__main__":
    main()
