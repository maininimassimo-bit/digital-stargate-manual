"""Measure descriptive same-filter transfer across disjoint historical QHY flat sequences."""
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import runpy
from statistics import median
import sys

HELPER="15899b4e72417c2b2a4fd192328e99d8e9aa9b55fbbe61bbc1a447974f603754"
GROUPS={
    "Blu":("01","06"),
    "Green":("02","07"),
    "L-Pro":("04","08"),
    "Red":("05","09"),
}


def main(root,out):
    helper=root/"BKL051-F06-deriva-flat-M51-20261204/verifica.py"
    assert sha256(helper.read_bytes()).hexdigest()==HELPER
    upstream=runpy.run_path(str(helper))
    material=json.loads(upstream["pinned"](upstream["MATERIAL"]/"material.json",upstream["MATERIAL_SHA"]))
    contract=upstream["bound_json"](material["calibrationContract"])
    design=upstream["bound_json"](material["calibrationPairDesign"])
    groups={g["groupRef"][-2:]:g for g in design["groups"]}
    refs={r["inputRef"]:r for r in contract["snapshot"]["rows"]}
    assert len(design["requiredPredeclaredRegions"])==9
    sys.path.insert(0,str(upstream["RUNTIME"]))
    import numpy as np
    pairs_out=[]
    inputs={}
    def pixels(ref):
        info=refs[ref]
        assert ref not in inputs
        assert tuple(info[k] for k in ("camera","gainSetting","offsetSetting","setTemperatureC"))==("695A-M",15,132,-10)
        prefix=PureWindowsPath("K:/DigitalStarGate/BKL051/work")
        relative=PureWindowsPath(info["path"]).relative_to(prefix)
        assert ".." not in relative.parts
        image=upstream["pixels"](np,info,dict(info,path=root.joinpath(*relative.parts)))
        inputs[ref]=info["sha256"]
        return image

    for band,identifiers in GROUPS.items():
        rows=[]
        for identifier in identifiers:
            group=groups[identifier]
            assert group["filter"]==band and group["frameKind"]=="FLAT"
            assert len(group["pairs"])==(5 if identifier==identifiers[0] else 2)
            models=[]
            for pair in group["pairs"]:
                a,b=pair["inputRefs"]
                left,right=pixels(a),pixels(b)
                for key in (a,b):
                    assert refs[key]["dateObs"][:10]==group["acquisitionDate"]
                    assert refs[key]["exposureSeconds"]==group["exposureSeconds"]
                full=upstream["sums"](left,right,np)
                full_q=full[1]/full[2]
                plen=full[0]
                measures=dict(fullFrameAdu=upstream["metrics"](full,full)["scaledDifferenceSampleVarianceAdu2"]
                              /(full[1]/plen+(full_q**2)*full[2]/plen))
                for region in design["requiredPredeclaredRegions"]:
                    x,y=region["x"],region["y"]
                    subset=np.s_[y:y+region["height"],x:x+region["width"]]
                    local=upstream["sums"](left[subset],right[subset],np)
                    complement=tuple(a-b for a,b in zip(full,local,strict=True))
                    q=complement[1]/complement[2]
                    observable=upstream["metrics"](local,complement)["scaledDifferenceSampleVarianceAdu2"]
                    measures[region["regionRef"]]=observable/(local[1]/local[0]+q*q*local[2]/local[0])
                models.append(dict(inputRefs=[a,b],globalMeanNormalization=full_q,
                                   rawFrameMeanADU=[full[1]/plen,full[2]/plen],varianceToRawSignalADU=measures))
            rows.append(dict(group=identifier,date=group["acquisitionDate"],exposure=group["exposureSeconds"],
                             pairs=models))
        assert rows[0]["date"]=="2026-03-22" and rows[1]["date"]=="2026-09-16"
        a,b=rows
        stats={}
        for region in a["pairs"][0]["varianceToRawSignalADU"]:
            x=[r["varianceToRawSignalADU"][region] for r in a["pairs"]]
            y=[r["varianceToRawSignalADU"][region] for r in b["pairs"]]
            stats[region]=dict(march=[min(x),median(x),max(x)],september=[min(y),median(y),max(y)],
                               septemberToMarchMedian=median(y)/median(x),
                               observedPairRangesDisjoint=max(x)<min(y) or max(y)<min(x))
        pairs_out.append(dict(filter=band,dates=rows,regionalComparison=stats))
    assert len(inputs)==len(set(inputs.values()))==56
    result=dict(schema="BKL051_F06_SAME_FILTER_HELD_DATE_NOISE_DIAGNOSTIC_V1",
                stageContractSha256=material["calibrationContract"]["sha256"],
                stagePairDesignSha256=material["calibrationPairDesign"]["sha256"],
                inputFileSha256=inputs,pairCount=len(inputs)//2,
                nightGroupsPerFilter=2,regionalScaleTrainingOnComplement=True,
                rawADUIncludesOffset=True,periodMatchedDarksUsed=False,illuminationMonitorUsed=False,
                relativeDiagnosticOnly=True,physicalGainQualified=False,scientificAcceptance=False,filters=pairs_out)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(result,indent=2,allow_nan=False)+"\n")
    for band in pairs_out:
        stats=band["regionalComparison"]
        print(band["filter"],stats["fullFrameAdu"],sum(r["observedPairRangesDisjoint"] for r in stats.values())-int(
            stats["fullFrameAdu"]["observedPairRangesDisjoint"]),flush=True)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
