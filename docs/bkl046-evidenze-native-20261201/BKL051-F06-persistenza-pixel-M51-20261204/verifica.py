"""Measure whether variance-tail pixels repeat across disjoint original frame pairs."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import sys

HERE=Path(__file__).parent
WORK=HERE.parent
HELPER=WORK/"BKL051-F06-deriva-flat-M51-20261204"/"verifica.py"
PLAN=WORK/"BKL051-F06-trasferimento-fotonico-M51-20261204"/"protocollo.json"
PINS={"reader":"15899b4e72417c2b2a4fd192328e99d8e9aa9b55fbbe61bbc1a447974f603754",
      "plan":"4c7e960e4a68ed7df25323b8118b79cbbb49b0a448126320dd0e45f71754fd22"}
TAILS=(.001,.01)
CONTROLS=((17,31),(-17,31),(17,-31),(-17,-31),(61,79),(-61,79),(61,-79),(-61,-79))

def read(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PINS[key]:
        raise ValueError(f"Different pinned source: {key}")
    return raw

def highest(matrix,fraction,np):
    flat=matrix.ravel()
    take=max(1,int(round(len(flat)*fraction)))
    split=np.partition(flat,len(flat)-take)[len(flat)-take]
    keep=np.flatnonzero(flat>split)
    more=np.flatnonzero(flat==split)[:take-len(keep)]
    selected=np.concatenate((keep,more))
    if len(selected)!=take or len(np.unique(selected))!=take:
        raise ValueError("Invalid deterministic rank selection")
    return selected

def split_metrics(train,test,np):
    total=float(test.sum(dtype=np.float64))
    if not np.isfinite(total) or total<=0:
        raise ValueError("Invalid held-out semivariance")
    summary={}
    h,w=train.shape
    for fraction in TAILS:
        selected=highest(train,fraction,np)
        limits=highest(test,fraction,np)
        overlap=int(np.intersect1d(selected,limits,assume_unique=True).size)
        yy,xx=np.unravel_index(selected,train.shape)
        references=[]
        for dy,dx in CONTROLS:
            idx=((yy+dy)%h,(xx+dx)%w)
            references.append(float(test[idx].sum(dtype=np.float64))*100/total)
        summary[str(fraction)]=dict(selectedPixels=len(selected),repeatRankOverlap=overlap,
            heldOutEnergyPercent=float(test.ravel()[selected].sum(dtype=np.float64))*100/total,
            spatialShiftEnergyPercent=references)
    return summary

def main():
    report=Path(sys.argv[1])
    text=read(HELPER,"reader").decode()
    token='attrs["imageType"] == "FLAT"'
    if text.count(token)!=1:
        raise ValueError("Pinned reader boundary differs")
    src={"__name__":"fixed_xisf","__file__":str(HELPER)}
    exec(compile(text.replace(token,'attrs["imageType"] == row["frameKind"]',1),str(HELPER),"exec"),src)
    plan=json.loads(read(PLAN,"plan"))
    sys.path.insert(0,str(src["RUNTIME"]))
    import numpy as np
    # Analytic controls for exact threshold ties and shared versus shifted signal.
    small=np.zeros((20,30),dtype=float)
    small[6:8,5:7]=10
    assert len(highest(small,.01,np))==6
    assert split_metrics(small,small,np)["0.01"]["heldOutEnergyPercent"]==100
    material=json.loads(src["pinned"](src["MATERIAL"]/"material.json",src["MATERIAL_SHA"]))
    contract=src["bound_json"](material["calibrationContract"])
    design=src["bound_json"](material["calibrationPairDesign"])
    groups={row["groupRef"]:row for row in design["groups"] if row["groupRef"] in plan["groups"]}
    refs={row["inputRef"]:row for row in contract["snapshot"]["rows"]}
    available={key for row in groups.values() for pair in row["pairs"] for key in pair["inputRefs"]}
    if list(groups)!=plan["groups"] or len(available)!=60 or set(plan["inputDigests"])!=available:
        raise ValueError("Frozen population changed")
    prefix=PureWindowsPath("K:/DigitalStarGate/BKL051/work")
    out={}
    all_seen=set()
    for name,group in groups.items():
        moments=[]
        pair_refs=[]
        for pair in group["pairs"]:
            keys=pair["inputRefs"]
            data=[]
            for key in keys:
                row=refs[key]
                if key in all_seen or row["sha256"]!=plan["inputDigests"][key] or row["frameKind"]!=group["frameKind"]:
                    raise ValueError("Pair identity is duplicated or different")
                all_seen.add(key)
                path=WORK.joinpath(*PureWindowsPath(row["path"]).relative_to(prefix).parts)
                data.append(src["pixels"](np,row,{**row,"path":path}))
            a,b=data
            difference=a.astype(np.float64)-b
            difference-=difference.mean(dtype=np.float64)
            moment=(difference*difference*.5).astype(np.float32)
            moments.append(moment)
            pair_refs.append(keys)
        if len(moments)!=5:
            raise ValueError("Frozen pair count differs")
        earlier=np.mean(np.stack(moments[:3]),axis=0,dtype=np.float64)
        later=np.mean(np.stack(moments[3:]),axis=0,dtype=np.float64)
        split_before=max(datetime.fromisoformat(refs[key]["dateObs"]) for pair in pair_refs[:3] for key in pair)
        split_after=min(datetime.fromisoformat(refs[key]["dateObs"]) for pair in pair_refs[3:] for key in pair)
        if split_before>=split_after:
            raise ValueError("Pairs are not disjoint in chronological order")
        out[name]=dict(filter=group["filter"],pairRefs=pair_refs,
                       chronologicalSeparationSeconds=(split_after-split_before).total_seconds(),
                       earlierToLater=split_metrics(earlier,later,np),
                       laterToEarlier=split_metrics(later,earlier,np),
                       earlierFullMeanAdu2=float(earlier.mean()),laterFullMeanAdu2=float(later.mean()))
    data=dict(schema="BKL051_F06_M51_DISJOINT_PAIR_PIXEL_TAIL_V1",pins=PINS,
              inputFrames=len(all_seen),arrayGeometry=[2752,2160],pairsByGroup=out,
              rankedFraction=list(TAILS),fixedToroidalShiftPixels=CONTROLS,
              estimator="Mean per-pixel half-square of pairwise frame-centered differences",
              pixelCorrectionProposed=False,calibrationTransferQualified=False,
              nativeExecutions=0,scientificClosures=0)
    print(src["stable_write"](report,data))

if __name__=="__main__":
    main()
