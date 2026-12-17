"""Project equal-weight CFA Square footprints along measured M42 trajectories."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PIN="98b46ea6fd386c24cb28933e5433b0f16989c167185407865b8804e45de052d3"


def overlap(np, samples, output, width):
    native=output+samples
    base=np.floor(native).astype(np.int64)
    index=base[None]+np.arange(-1,3)[:,None,None]
    weights=np.maximum(0,np.minimum(native[None]+.25,index+width/2)-
                       np.maximum(native[None]-.25,index-width/2))
    parity=np.stack([np.where(index%2==phase,weights,0).sum(axis=0) for phase in (0,1)])
    return parity


def footprints(np, trajectory, width):
    axes=np.arange(-7,8,2,dtype=float)*.25
    x,y=np.meshgrid(axes,axes)
    dx=overlap(np,trajectory[:,0][None,:],x.reshape(64,1),width)
    dy=overlap(np,trajectory[:,1][None,:],y.reshape(64,1),width)
    return np.stack((dx[0]*dy[0], dx[0]*dy[1]+dx[1]*dy[0], dx[1]*dy[1]),axis=0)


def summary(np, geometries):
    frames=(geometries>1e-14).sum(axis=-1)
    weights=geometries.sum(axis=-1)
    norm=np.square(geometries).sum(axis=-1)
    eff=np.divide(weights**2,norm,out=np.zeros_like(norm),where=norm>1e-28)
    return dict(pixels=int(frames.size),covered=int((frames>0).sum()),
                coveredByAtLeastTwoFrames=int((frames>=2).sum()),
                completeSourceApertures=int((frames>0).all(axis=1).sum()),
                completeAfterAnySingleFrameRemoval=int((frames>=2).all(axis=1).sum()),
                medianEffectiveFrames=float(np.median(eff[frames>0])) if (frames>0).any() else 0)


def main():
    runtime,input_path,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    raw=input_path.read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("Frozen Gaia matches differ")
    frames=json.loads(raw)["results"]
    positions=[{r["sourceId"]:r["xyGreen"] for r in frame["matches"]} for frame in frames]
    ids=sorted(set.intersection(*(set(f) for f in positions)))
    if len(ids)!=187 or len(frames)!=16:
        raise ValueError("Unexpected trajectory scope")
    coords=2*np.asarray([[frame[s] for frame in positions] for s in ids],dtype=float)+.5
    control_repeat=footprints(np,np.zeros((4,2)),1)
    control_grid=footprints(np,np.asarray([[0,0],[1,0],[0,1],[1,1]],dtype=float),1)
    if list((control_repeat.sum(axis=-1)>0).sum(axis=1))!=[16,32,16] or not (control_grid.sum(axis=-1)>0).all():
        raise ValueError("Known CFA phase controls differ")
    for test in (control_repeat,control_grid):
        if not np.allclose(test.sum(axis=0),.25,rtol=0,atol=1e-14):
            raise ValueError("Frame-area partition fails")
    result={}
    for width in (.7,1.0):
        geom=np.stack([footprints(np,star,width) for star in coords])
        if width==1 and not np.allclose(geom.sum(axis=1),.25,rtol=0,atol=1e-13):
            raise ValueError("Measured offsets do not partition full drops")
        result[str(width)]={channel:summary(np,geom[:,c]) for c,channel in enumerate("RGB")}
        result[str(width)]["allColours"]=dict(
            completeSourceApertures=int((geom.sum(axis=-1)>1e-14).all(axis=(1,2)).sum()),
            completeAfterAnySingleFrameRemoval=int(((geom>1e-14).sum(axis=-1)>=2).all(axis=(1,2)).sum()))
    report=dict(schema="BKL046_M42_LOCAL_SQUARE_FOOTPRINTS_V1",sourceSha256=PIN,sourceCount=187,
                frames=16,outputGrid=[8,8],outputStepNativePixels=.5,kernel="Square",
                transform="local translation by observed per-source centroid",pattern="RGGB",
                equalWeight=True,result=result,photometricFluxVerified=False,
                detectorDqApplied=False,pixInsightStarted=False,scientificClosures=0)
    with out.open("x", encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True)
        f.write("\n")


if __name__=="__main__":
    main()
