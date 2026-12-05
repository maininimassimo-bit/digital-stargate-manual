"""Measure CFA phase diversity on the Gaia-matched M42 sensor trajectories."""
from collections import Counter
import hashlib
from itertools import product
import json
from pathlib import Path
import sys

PIN="98b46ea6fd386c24cb28933e5433b0f16989c167185407865b8804e45de052d3"


def codes(np, coordinates):
    near=np.floor(coordinates+.5).astype(np.int64)
    return 2*(near[...,1]%2)+near[...,0]%2


def histogram(values):
    return {str(k):int(v) for k,v in sorted(Counter(map(int,values)).items())}


def diversity(np, phases):
    return np.stack([(phases==n).any(axis=1) for n in range(4)],axis=1).sum(axis=1)


def bounded_classes(np, trajectories, radius):
    lo=np.floor(trajectories-radius+.5).astype(np.int64)
    hi=np.floor(trajectories+radius+.5).astype(np.int64)
    robust=np.zeros(trajectories.shape[0],dtype=int)
    possible=np.zeros_like(robust)
    for code,(y,x) in enumerate(product((0,1),repeat=2)):
        certain=((lo[...,0]==hi[...,0])&(lo[...,1]==hi[...,1])&
                 (lo[...,0]%2==x)&(lo[...,1]%2==y))
        eligible=(((lo[...,0]%2==x)|(lo[...,0]!=hi[...,0]))&
                  ((lo[...,1]%2==y)|(lo[...,1]!=hi[...,1])))
        robust+=certain.any(axis=1)
        possible+=eligible.any(axis=1)
    return {"phasesGuaranteedByAtLeastOneFrame":histogram(robust),
            "marginallyPossiblePhases":histogram(possible),
            "fourPhasesGuaranteed":int((robust==4).sum())}


def main():
    runtime,infile,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    raw=infile.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PIN:
        raise ValueError("Frozen Gaia matches differ")
    frames=json.loads(raw)["results"]
    if len(frames)!=16 or len({f["name"] for f in frames})!=16:
        raise ValueError("Expected 16 distinct source frames")
    matched=[]
    for frame in frames:
        objects={r["sourceId"]:r["xyGreen"] for r in frame["matches"]}
        if len(objects)!=len(frame["matches"]):
            raise ValueError("Duplicate Gaia identity")
        matched.append(objects)
    ids=sorted(set.intersection(*(set(frame) for frame in matched)))
    if len(ids)!=187:
        raise ValueError("Unexpected common Gaia cohort")
    coords=2*np.asarray([[frame[sid] for frame in matched] for sid in ids],dtype=float)+.5
    if not np.isfinite(coords).all():
        raise ValueError("Nonfinite Gaia trajectory")
    phases=codes(np,coords)
    counts=diversity(np,phases)
    all_covers=[int((diversity(np,np.delete(phases,n,axis=1))==4).sum()) for n in range(16)]
    rel=coords-coords[:,:1]
    origin_covers=diversity(np,codes(np,rel))
    for variant in (coords[...,::-1],-coords):
        if not np.array_equal(diversity(np,codes(np,variant)),counts):
            raise ValueError("Orientation metamorphic control differs")
    controls={
        "constant":int((diversity(np,np.zeros((187,16),dtype=int))==1).sum()),
        "complete":int((diversity(np,np.tile(np.arange(4),4)[None,:].repeat(187,axis=0))==4).sum()),
    }
    if set(controls.values())!={187}:
        raise ValueError("Synthetic phase controls differ")
    report=dict(schema="BKL046_M42_GAIA_CFA_NEAREST_PHASE_DIVERSITY_V1",sourceSha256=PIN,frames=16,
                commonSources=187,nominalDistinctPhaseHistogram=histogram(counts),
                relativeDitherDistinctPhaseHistogram=histogram(origin_covers),
                completeAfterRemovingOneFrameRange=[min(all_covers),max(all_covers)],
                sensitivity={str(r):bounded_classes(np,coords,r) for r in (.1,.25,.5)},
                controls=controls,syntheticUncertaintyRadiusNotCalibrated=True,
                measuresOnlyNearestCentroidPhase=True,drizzleSupportVerified=False,
                scientificClosures=0,pixInsightStarted=False)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,sort_keys=True,indent=2)
        f.write("\n")


if __name__=="__main__":
    main()
