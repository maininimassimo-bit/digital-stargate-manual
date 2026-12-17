"""Compare spatial repeatability of F06 lag covariance across two archived sessions."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path, PureWindowsPath
import sys

AXES="80d218df02c905bb1bcdea41118c1d153b251f913cdca9d8d163746f43f1b2e0"
FLAT="15899b4e72417c2b2a4fd192328e99d8e9aa9b55fbbe61bbc1a447974f603754"
KERNEL="a22ccabcb9cae0f40bb7548c5749100a92ba3971e4545882e1fb7e2aef940b5b"
PRIOR="7b5ea1f29bff3d64600343244f8c23ed6cbeb8fd985f55bd4488b196a9d673a8"
LAGS=("0,1","0,2","1,0")


def verified(path,pin):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=pin:
        raise ValueError(f"{path.name}: fingerprint differs")
    return content


def module(path,pin):
    scope={"__name__":"fixed_source","__file__":str(path)}
    exec(compile(verified(path,pin),str(path),"exec"),scope)
    return scope


def centered(z, remove_axes):
    out=z-z.mean()
    if remove_axes:
        out=out-out.mean(axis=0)-out.mean(axis=1)[:,None]
    return out


def corr(np,a,b):
    denom=np.linalg.norm(a)*np.linalg.norm(b)
    if denom==0:
        raise ValueError("Constant covariance plane")
    return float(np.sum(a*b)/denom)


def by_epoch(np,a,b, remove_axes):
    p=[centered(x,remove_axes) for x in a]
    q=[centered(y,remove_axes) for y in b]
    centers=[np.mean(p,axis=0),np.mean(q,axis=0)]
    matched=corr(np,*centers)
    nh,nw=centers[0].shape
    shifted=[corr(np,centers[0],np.roll(centers[1],(i,j),(0,1)))
             for i in range(nh) for j in range(nw) if i or j]
    cross=[corr(np,x,y) for x in p for y in q]
    march=[corr(np,x,y) for x,y in combinations(p,2)]
    september=[corr(np,x,y) for x,y in combinations(q,2)]
    return {"sameDetectorPositionCorrelationOfSessionMeans":matched,
            "allDisjointImagePairsAcrossEpochs":cross,
            "disjointPairCorrelationsWithinMarch":march,
            "disjointPairCorrelationsWithinSeptember":september,
            "cyclicShiftControls":shifted,"cyclicShiftControlsAtLeastSamePosition":sum(v>=matched for v in shifted)}


def run(root,runtime):
    material=module(root/"BKL051-F06-deriva-flat-M51-20261204/verifica.py",FLAT)
    kernel=module(root/"BKL051-F06-sensibilita-spaziale-covarianza-20261206/verifica.py",KERNEL)
    axes=json.loads(verified(root/"BKL051-F06-rumore-componenti-assi-20261206/riscontro.json",AXES))
    old=json.loads(verified(root/"BKL051-F06-rumore-correlazioni-locali-20261206/sintesi.json",PRIOR))
    assert old["pairCount"]==28
    package=json.loads(material["pinned"](material["MATERIAL"]/"material.json",material["MATERIAL_SHA"]))
    collection=material["bound_json"](package["calibrationContract"])
    refs={row["inputRef"]:row for row in collection["snapshot"]["rows"]}
    archive=PureWindowsPath("K:/DigitalStarGate/BKL051/work")
    seen={}
    sys.path.insert(0,str(runtime))
    import numpy as np

    def decode(ref):
        info=refs[ref]
        assert info["sha256"]==axes["flatFileSha256"][ref] and ref not in seen
        relative=PureWindowsPath(info["path"]).relative_to(archive)
        assert ".." not in relative.parts
        seen[ref]=info["sha256"]
        return material["pixels"](np,info,dict(info,path=root.joinpath(*relative.parts)))

    filters=[]
    for group in axes["filterStatistics"]:
        assert [x["date"] for x in group["byDate"]]==["2026-03-22","2026-09-16"]
        sessions=[]
        for session in group["byDate"]:
            cases=[]
            for pair in session["pairs"]:
                a,b=(decode(x) for x in pair["inputRefs"])
                q=float(a.sum(dtype=np.uint64)/b.sum(dtype=np.uint64))
                assert q==pair["q"]
                cases.append(kernel["measure"](np,a,b,q))
            sessions.append(cases)
        assert list(map(len,sessions))==[5,2]
        answer={}
        for lag in LAGS:
            answer[lag]={}
            for grid in kernel["GRIDS"]:
                v1,v2=([r[lag]["grid"][grid]["tile"].reshape(grid,grid) for r in cases] for cases in sessions)
                answer[lag][grid]={"allSpatialStructure":by_epoch(np,v1,v2,False),
                                  "afterRemovingTileAxisTerms":by_epoch(np,v1,v2,True)}
        filters.append({"filter":group["filter"],"marchExposureSeconds":group["byDate"][0]["exposureSeconds"],
                        "septemberExposureSeconds":group["byDate"][1]["exposureSeconds"],"result":answer})
    assert seen==axes["flatFileSha256"] and len(seen)==56
    return {"schema":"BKL051_F06_COVARIANCE_SPATIAL_EPOCH_TRANSFER_V1",
            "axesReportSha256":AXES,"flatDecoderSha256":FLAT,"tileEstimatorSha256":KERNEL,
            "flatSha256":seen,"flatFrames":len(seen),"marchPairsPerFilter":5,"septemberPairsPerFilter":2,
            "matchedDarksBothEpochsAvailable":False,"darkSubtractionApplied":False,
            "cyclicShiftsAreDescriptiveControlsNotPValues":True,
            "geometryFixedToNativeSensorCoordinates":True,"instrumentSerialAttested":False,
            "physicalGainQualified":False,"admissionRequested":False,"scientificClosure":False,"filters":filters}


if __name__=="__main__":
    root,runtime,out=map(Path,sys.argv[1:])
    report=run(root,runtime)
    with out.open("x", encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")
