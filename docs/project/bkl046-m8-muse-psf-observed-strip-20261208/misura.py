"""Explore compact held regions of the common M8 kernel footprint."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from statistics import median
import sys

PIN="0ce7a058d9072a56dd7e9911e320f49e2cb9e8c2e04428360b276f7739388f75"


def read(path,pin):
    blob=path.read_bytes()
    if sha256(blob).hexdigest()!=pin:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return blob


def distance(a,b):
    return max(abs(i-j) for i,j in zip(a,b,strict=True))


def partition(cells, axis, direction, guard):
    center=median(cell[axis] for cell in cells) if cells else 0
    low=[cell for cell in cells if cell[axis]<center]
    high=[cell for cell in cells if cell[axis]>center]
    train,held=(low,high) if direction=="lower" else (high,low)
    filtered=[cell for cell in train if all(distance(cell,target)>guard for target in held)]
    assert all(distance(a,b)>guard for a,b in product(filtered,held))
    return filtered,held,center,len(train)-len(filtered),len(cells)-len(low)-len(high)


def main(runtime,cubes,baseline,spatial,angular,parent,output):
    policy=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    original=json.loads(read(parent/"riscontro.json",policy["parentInsufficientResultSha256"]))
    parent_policy=json.loads(read(parent/"protocollo.json",policy["parentProtocolSha256"]))
    assert all(f["status"]=="INSUFFICIENT_SUPPORT" for pair in original["pairs"] for g in pair["grids"]
               for f in g["cases"])
    assert policy["blockWidthArcsec"]==2 and parent_policy["kernelRadiusArcsec"]==2
    assert policy["guardedBlockDistance"]==2 and policy["minObservedCenters"]==4
    code=read(parent/"misura.py",policy["parentCodeSha256"])
    context=dict(__file__=str(parent/"misura.py"),__name__="m8_pinned_psf")
    exec(compile(code,context["__file__"],"exec"),context)

    def evaluate(np,angular,source,x,y,left,right,archived,old_folds,settings,grid,spatial):
        angular["reproduce_reference"](np,source,x,y,left[0],right[0],archived,grid)
        assert grid["sampleStepArcsec"]==1 and settings["kernelRadiusArcsec"]==2
        phase=archived["phaseArcsec"]
        assert phase==old_folds["phaseArcsec"] and phase in (0,2)
        new_phase=policy["newPhasesArcsec"][phase//2]
        params=[dict(side="none",sigmaArcsec=0)]+[dict(side=side,sigmaArcsec=sigma)
                                for side in ("left","right") for sigma in settings["gaussianSigmaArcsec"]]
        a=np.stack([left[0]]+left[1:]+[left[0]]*(len(left)-1))
        b=np.stack([right[0]]*len(right)+right[1:])
        assert a.shape==b.shape and len(params)==len(a)
        supported=np.isfinite(a).all(axis=(0,1)) & np.isfinite(b).all(axis=(0,1))
        width=policy["blockWidthArcsec"]
        gx,gy=np.floor_divide(x-new_phase,width),np.floor_divide(y-new_phase,width)
        occupancy={}
        for i in np.flatnonzero(supported):
            cell=(int(gx[i]),int(gy[i]))
            occupancy.setdefault(cell,[]).append(i)
        assert all(1<=len(indices)<=4 for indices in occupancy.values())
        cells=[cell for cell,indices in sorted(occupancy.items()) if len(indices)==policy["minObservedCenters"]]
        lookup={cell:i for i,cell in enumerate(cells)}
        cases=[]
        for axis,direction in product((0,1),("lower","upper")):
            train,held,cut,guarded,axis_excluded=partition(cells,axis,direction,policy["guardedBlockDistance"])
            viable=len(train)>=policy["trainingMinimumBlocks"] and len(held)>=policy["testMinimumBlocks"]
            case=dict(axis="xy"[axis],trainingDirection=direction,cutCell=cut,guardedTraining=guarded,
                      excludedCenterAxis=axis_excluded,training=train,held=held,
                      status="EVALUATED" if viable else "INSUFFICIENT_SUPPORT")
            if viable:
                # A center in a cell three indices away is at least five samples away.
                # Radius two stencils therefore share no sample across train and held.
                assert all(distance((x[i],y[i]),(x[j],y[j]))>4 for c,d in product(train,held)
                           for i,j in product(occupancy[c],occupancy[d]))
                aa,bb=[np.stack([item[:,:,occupancy[c]].mean(axis=-1)/1e17 for c in cells],axis=1)
                       for item in (a,b)]
                names=source["METRICS"]
                endpoints={name:names.index(name) for name in settings["testMetrics"]}
                case["models"]=context["run_models"](np,aa,bb,[lookup[c] for c in train],[lookup[c] for c in held],
                                                      names.index(settings["fitMetric"]),endpoints,params)
            cases.append(case)
        return dict(phaseArcsec=new_phase,referencePhaseArcsec=phase,commonSkyFullFootprint=int(supported.sum()),
                    retainedBlocks=len(cells),occupiedBlocks=len(occupancy),cases=cases,
                    support=[dict(cell=cell,matchedCenters=len(indices)) for cell,indices in sorted(occupancy.items())])

    context["compare"]=evaluate
    draft=output.with_suffix(".raw.json")
    context["main"](runtime,cubes,baseline,spatial,angular,draft)
    report=json.loads(draft.read_bytes())
    report.update(schema="BKL046_M8_MUSE_PSF_OBSERVED_STRIP_V1",stripProtocolSha256=PIN,
                  parentInsufficientResultSha256=policy["parentInsufficientResultSha256"],
                  exploratoryRebin=True, sharedSkyAcrossFolds=True,trainTestStencilsDisjoint=True)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))