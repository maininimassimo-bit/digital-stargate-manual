from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import runpy
import sys
import numpy as np

here = Path(__file__).parent
repo = Path(sys.argv[1])
raw = (here/"protocollo.json").read_bytes()
plan = json.loads(raw)
def digest(data):
    return sha256(data).hexdigest()
prior = repo/"BKL046-DECam-fondo-guadagno-differenze-v476"
script, pr = (prior / name for name in ("verifica.py","protocollo.json"))
assert digest(script.read_bytes())==plan["priorCodeSha256"]
assert digest(pr.read_bytes())==plan["priorProtocolSha256"]
edge = (repo/"BKL046-DECam-flat-bordi-v509/riscontro.json").read_bytes()
assert digest(edge)==plan["v509Sha256"]
helpers = runpy.run_path(str(script))
_, io, fields = helpers["images_from_archive"](json.loads(pr.read_bytes()))
visits = fields[plan["field"]]["visits"]
assert len(visits)==len(set(visits))==3
frames = {}
for visit in visits:
    with io["opened"](visit,"sci") as sci, io["opened"](visit,"dq") as dq:
        a, b = sci["S12"],dq["S12"]
        assert sci[0].header["FILTER"].split()[0]=="r" and sci[0].header["PROCTYPE"]=="InstCal"
        assert a.header["CCDNUM"]==23 and a.header["DETSEC"]==plan["scienceDetsec"]
        assert a.data.shape==b.data.shape==tuple(plan["scienceShapeYX"])
        frames[visit] = (np.array(a.data,dtype=np.float32),np.array(b.data),io["wcs"](a.header))

side=plan["blockPixels"]
height,width=plan["scienceShapeYX"]
yb,xb = np.indices((height//side,width//side)).reshape(2,-1)
cy,cx = yb*side+side/2,xb*side+side/2
dy,dx = np.meshgrid(plan["sampleOffsets"],plan["sampleOffsets"],indexing="ij")
ty=(cy[:,None]+dy.ravel()).astype(int)
tx=(cx[:,None]+dx.ravel()).astype(int)
assert tx.min()>=0 and ty.min()>=0 and tx.max()<width and ty.max()<height

def distance(y,x):
    return np.minimum.reduce([y,height-y,x,width-x])

dist=distance(cy,cx)
limit=plan["bandsPixels"][-1]
center=dist>=limit
bands = {f"{lo}-{hi}":(dist>=lo)&(dist<hi) for lo,hi in
         zip(plan["bandsPixels"][:-1],plan["bandsPixels"][1:],strict=True)}
c=plan["checkerboardPixels"]//side
parity=(yb//c+xb//c)%2

def transfer(reference,target):
    src,srcdq,sw=frames[reference]
    dst,dstdq,tw=frames[target]
    # The first column holds block-center geometry, separate from the 16 measurements.
    world=tw.pixel_to_world_values(np.column_stack((cx,tx)),np.column_stack((cy,ty)))
    with np.errstate(invalid="ignore"):
        rx,ry=sw.world_to_pixel_values(*world)
    ref_center=np.isfinite(rx[:,0])&np.isfinite(ry[:,0])&(distance(ry[:,0],rx[:,0])>=limit)
    rx,ry=rx[:,1:],ry[:,1:]
    valid=np.isfinite(rx)&np.isfinite(ry)&(rx>=0)&(ry>=0)&(rx<width-1)&(ry<height-1)
    ix=np.rint(np.where(valid,rx,0)).astype(int)
    iy=np.rint(np.where(valid,ry,0)).astype(int)
    ref, tgt = src[iy,ix],dst[ty,tx]
    valid &= (srcdq[iy,ix]==0)&(dstdq[ty,tx]==0)&np.isfinite(ref)&np.isfinite(tgt)
    count=valid.sum(axis=1)
    support=ref_center&(count>=plan["minSamples"])
    ra=np.full(cx.shape,np.nan)
    ta=np.full(cx.shape,np.nan)
    for output,values in ((ra,ref),(ta,tgt)):
        output[support]=np.nanmedian(np.where(valid[support],values[support],np.nan),axis=1)
    design=np.stack((ra,np.ones_like(cx),2*cx/width-1,2*cy/height-1),axis=1)
    views=[]
    for fit in (0,1):
        train=center&support&(parity==fit)
        assert train.sum()>=plan["minBlocks"]
        scale=np.median(np.abs(ta[train]))
        if not np.isfinite(scale) or scale<=0:
            raise ValueError("Invalid training normalization")
        keep=train.copy()
        for iteration in range(4):
            coef,_,rank,_=np.linalg.lstsq(design[keep],ta[keep],rcond=None)
            assert rank==4
            residual=(ta-design@coef)/scale
            if iteration<3:
                mid=np.median(residual[keep])
                mad=np.median(np.abs(residual[keep]-mid))
                if mad<=0:
                    break
                keep=train&(np.abs(residual-mid)<=4*1.4826*mad)
                assert keep.sum()>=plan["minBlocks"]
        strata={}
        for name, region in {"center":center&(parity!=fit),**bands}.items():
            eligible=region&support
            assert not (eligible&train).any()
            n=int(eligible.sum())
            strata[name]={"targetBlocks":int(region.sum()),"referenceCenterOverlap":int((region&ref_center).sum()),
                          "pairedBlocks":n,"p95AbsoluteFraction":float(np.quantile(np.abs(residual[eligible]),.95))
                          if n>=plan["minBlocks"] else None}
        views.append({"reference":reference,"target":target,"fitHalf":fit,"trainEligible":int(train.sum()),
                      "trainRetained":int(keep.sum()),"held":strata})
    return views

rows=[row for ref,tgt in permutations(visits,2) for row in transfer(ref,tgt)]
summary={}
for band in rows[0]["held"]:
    cells=[row["held"][band] for row in rows]
    result=[cell["p95AbsoluteFraction"] for cell in cells if cell["p95AbsoluteFraction"] is not None]
    summary[band]={"measured":len(result),"planned":len(cells),"p95RangeFraction":[min(result),max(result)] if result else None,
                   "pairedBlockRange":[min(cell["pairedBlocks"] for cell in cells),
                                       max(cell["pairedBlocks"] for cell in cells)]}
record={"protocolSha256":digest(raw),"rows":rows,"summary":summary,"numpy":np.__version__,
        "nativeStarted":False,"scientificClosure":False}
with Path(sys.argv[2]).open("x",encoding="utf-8",newline="\n") as out:
    json.dump(record,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(summary,sort_keys=True))