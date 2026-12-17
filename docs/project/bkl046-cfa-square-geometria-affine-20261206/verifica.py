"""Verify the polygon kernel and evaluate it on measured M42 affine geometry."""
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

ROOT=Path(__file__).parent.parent
GEOMETRY=ROOT/"BKL046-CFA-stabilita-stelle-registrazione-20261206/verifica.py"
GEOMETRY_SHA="bf17ece52a74b80525d343fd3b4fc209c3547cdf382e009dbc1dc351790fd5ea"


def rational(polygon,center,radius):
    p=[(x-center[0],y-center[1]) for x,y in polygon]
    for axis,sign in ((0,-1),(0,1),(1,-1),(1,1)):
        if not p:
            return F(0)
        out=[]
        for a,b in zip(p[-1:]+p[:-1],p,strict=True):
            inside_a=sign*a[axis]<=radius
            inside_b=sign*b[axis]<=radius
            if inside_a!=inside_b:
                t=(sign*radius-a[axis])/(b[axis]-a[axis])
                out.append(tuple(x+t*(y-x) for x,y in zip(a,b,strict=True)))
            if inside_b:
                out.append(b)
        p=out
    return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(p,p[1:]+p[:1],strict=True)))/2


def test(np,square):
    cases=0
    worst=0.
    for matrix in ([[1,0],[0,1]],[[1,F(1,8)],[F(-3,16),1]],[[F(3,4),F(-1,4)],[F(1,4),F(5,4)]],
                   [[-1,F(1,8)],[F(1,8),1]]):
        det=abs(matrix[0][0]*matrix[1][1]-matrix[0][1]*matrix[1][0])
        numeric=np.asarray(matrix,dtype=float)
        corners=[(F(-1,4),F(-1,4)),(F(1,4),F(-1,4)),(F(1,4),F(1,4)),(F(-1,4),F(1,4))]
        for step in (F(7,10),F(1)):
            for center in [(F(1,32),F(-3,8)),(F(-7,16),F(5,32)),(F(1,8),F(3,8)),(F(0),F(0))]:
                patch=[tuple(center[i]+sum(x*y for x,y in zip(matrix[i],node,strict=True)) for i in range(2))
                       for node in corners]
                sample,pixels,w=square.overlap(np.asarray([center],dtype=float),numeric,float(step))
                actual={tuple(x):float(y) for x,y in zip(pixels,w,strict=True)}
                for x in range(-2,3):
                    for y in range(-2,3):
                        expected=rational(patch,(x,y),step/2)/det
                        val=actual.get((x,y),0.)
                        worst=max(worst,abs(float(expected)-val))
                        assert abs(float(expected)-val)<1e-14
                        cases+=1

    # Pixel bins tile the reference plane. Their contribution from one native
    # square drop must sum to the projected reference area of that drop.
    grid=np.arange(-6,7,dtype=float)*.5
    x,y=np.meshgrid(grid,grid)
    shape=np.column_stack((x.ravel(),y.ravel()))
    a=np.array([[.97,.05],[-.03,1.02]])
    s,pix,w=square.overlap(shape@a.T,a,.7)
    loss=abs(float(w[(pix==0).all(axis=1)].sum())-.49/abs(np.linalg.det(a)))
    assert loss<1e-14
    xy=np.array([[.25,.25],[-.25,.0],[.5,-.5],[-.3,.33]])
    rgb=square.rgb_support(xy,np.eye(2),1.)
    assert np.allclose(rgb.sum(axis=1),.25,rtol=0,atol=1e-14)
    return {"rationalComparisons":cases,"maxAbsoluteAreaDifference":worst,"singleDropConservationError":loss}


def pose_geometry(np,square):
    raw=GEOMETRY.read_bytes()
    if sha256(raw).hexdigest()!=GEOMETRY_SHA:
        raise ValueError("Frozen disjoint fit code differs")
    g=runpy.run_path(str(GEOMETRY))
    cohort,astrometry=[json.loads(g["read"](g["CFA"]/name,pin)) for name,pin in g["M42_PINS"].items()]
    frames=astrometry["results"]
    ids=cohort["sourceIds"]
    training=np.flatnonzero(cohort["trainingMask"])
    held=np.flatnonzero(np.logical_not(cohort["trainingMask"]))
    assert len(training)==20 and len(held)==24 and [r["name"] for r in frames]==cohort["frames"]

    def coords(frame):
        positions={m["sourceId"]:m["xyGreen"] for m in frame["matches"]}
        return 2*np.asarray([positions[sid] for sid in ids])+.5

    reference=coords(frames[0])
    offset=np.array([-7,-3.5,0,3.5,7])
    x,y=np.meshgrid(offset,offset)
    grid=np.column_stack((x.ravel(),y.ravel()))
    design=np.column_stack((np.ones(len(reference)),reference))
    results=[]
    for frame in frames[1:]:
        actual=coords(frame)
        coef,_,rank,_=np.linalg.lstsq(design[training],actual[training],rcond=None)
        assert rank==3
        matrix=coef[1:].T
        center=design[held]@coef
        assert np.allclose(center,g["affine"](np,reference[training],actual[training],reference[held]),rtol=0,atol=1e-9)
        same=(center[:,None,:]+grid).reshape(-1,2)
        transformed=(center[:,None,:]+grid@matrix.T).reshape(-1,2)
        measurements={}
        for pixfrac in (.7,1.):
            affine=square.rgb_support(transformed,matrix,pixfrac)
            shift=square.rgb_support(same,np.eye(2),pixfrac)
            delta=np.abs(affine-shift)/.25*100
            measurements[str(pixfrac)]={band:{
                "maxAreaChangePercentagePoints":float(delta[:,i].max()),
                "medianAreaChangePercentagePoints":float(np.median(delta[:,i])),
                "nonzeroSupportStatusChanges":int(np.count_nonzero((affine[:,i]>1e-14)!=(shift[:,i]>1e-14))),
            } for i,band in enumerate("RGB")}
            if pixfrac==1.:
                assert np.allclose(affine.sum(axis=1),.25,rtol=0,atol=1e-13)
        results.append({"name":frame["name"],"linearMap":matrix.tolist(),
                        "determinant":float(np.linalg.det(matrix)),"byPixfrac":measurements})
    return {"astrometricInputs":g["M42_PINS"],"calibrationStars":len(training),"heldStars":len(held),
            "offsetsNativePixelsPerAxis":offset.tolist(),"samplesPerFrame":len(grid)*len(held),"frames":results}


if __name__=="__main__":
    sys.path[:0]=[str(Path(sys.argv[1])),str(Path(__file__).parent)]
    import numpy as np
    import square
    report={"schema":"BKL046_M42_AFFINE_SQUARE_GEOMETRY_V1","tests":test(np,square),
            "actualM42Transforms":pose_geometry(np,square),"sampleValuesUsed":False,
            "pixelCensoringApplied":False,"pixInsightStarted":False,"scientificClosure":False}
    with Path(sys.argv[2]).open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")
