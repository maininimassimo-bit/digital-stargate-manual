from datetime import date
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import statistics
import sys

HERE = Path(__file__).parent
WORK = HERE.parent
HELPER = WORK / "BKL051-F06-deriva-flat-M51-20261204/verifica.py"
HELPER_SHA = "15899b4e72417c2b2a4fd192328e99d8e9aa9b55fbbE61bbc1a447974f603754".lower()


def fit(points):
    mean_x = statistics.mean(x for x,y in points)
    mean_y = statistics.mean(y for x,y in points)
    denominator = sum((x-mean_x)**2 for x,y in points)
    if denominator <= 0:
        raise ValueError("Flat means are constant")
    slope = sum((x-mean_x)*(y-mean_y) for x,y in points)/denominator
    return {"descriptiveSlope":slope, "interceptAdu2":mean_y-slope*mean_x}


def main():
    report = Path(sys.argv[1])
    raw = HELPER.read_bytes()
    if sha256(raw).hexdigest() != HELPER_SHA:
        raise ValueError("Frozen XISF reader differs")
    text = raw.decode()
    original = 'attrs["imageType"] == "FLAT"'
    if text.count(original) != 1:
        raise ValueError("XISF reader anchor differs")
    scope = {"__name__":"frozen_xisf","__file__":str(HELPER)}
    exec(compile(text.replace(original,'attrs["imageType"] == row["frameKind"]',1),str(HELPER),"exec"),scope)
    need = scope["need"]
    material = json.loads(scope["pinned"](scope["MATERIAL"]/"material.json",scope["MATERIAL_SHA"]))
    contract = scope["bound_json"](material["calibrationContract"])
    design = scope["bound_json"](material["calibrationPairDesign"])
    refs = {row["inputRef"]:row for row in contract["snapshot"]["rows"]}
    ids = ("CAL-SERIES-00","CAL-SERIES-01","CAL-SERIES-02","CAL-SERIES-03","CAL-SERIES-04","CAL-SERIES-05")
    groups = {row["groupRef"]:row for row in design["groups"] if row["groupRef"] in ids}
    need(tuple(groups)==ids and all(len(g["pairs"])==5 for g in groups.values()),"GROUP_SCOPE")
    selected = {key for group in groups.values() for pair in group["pairs"] for key in pair["inputRefs"]}
    need(len(selected)==60,"INPUT_COUNT")
    width,height,planes = (2752,2160,1)
    need(all(tuple(refs[key][name] for name in ("camera","gainSetting","offsetSetting","setTemperatureC"))
             == ("695A-M",15,132,-10) and refs[key]["geometry"]==[width,height,planes]
             for key in selected),"HEADER_SETTING_SCOPE")
    prefix = PureWindowsPath("K:/DigitalStarGate/BKL051/work")
    files = {key:WORK.joinpath(*PureWindowsPath(refs[key]["path"]).relative_to(prefix).parts) for key in selected}
    controls = groups[ids[0]]
    gap = (date.fromisoformat(controls["acquisitionDate"])-date.fromisoformat(groups[ids[4]]["acquisitionDate"])).days
    need(gap == 206,"DATE_SCOPE")
    regions = [{"regionRef":"FULL_FRAME","x":0,"y":0,"width":width,"height":height},
               *design["requiredPredeclaredRegions"]]
    plan = {"materialSha256":scope["MATERIAL_SHA"],"contractSha256":material["calibrationContract"]["sha256"],
            "pairDesignSha256":material["calibrationPairDesign"]["sha256"],"xisfReaderSha256":HELPER_SHA,
            "groups":list(groups),"inputDigests":{key:refs[key]["sha256"] for key in sorted(selected)},
            "regions":regions,"biasDateGapDays":gap,"noClippingOrOutlierRemoval":True,
            "varianceEstimator":"centered differences, sample variance divided by 2, descriptive",
            "fitPolicy":"one median per March filter series, all five and leave one filter out, October bias mean subtracted only as an illustrative intercept shift",
            "temporalApplicabilityQualified":False}
    write = scope["stable_write"]
    plan_pin=write(HERE/"protocollo.json",plan)
    sys.path.insert(0,str(scope["RUNTIME"]))
    import numpy as np
    pairs = {}
    endpoints = {}
    for key in ids:
        group=groups[key]
        rows=[]
        for pair in group["pairs"]:
            a,b = pair["inputRefs"]
            for ref in (a,b):
                need(refs[ref]["frameKind"]==group["frameKind"],"GROUP_KIND")
            x,y = (scope["pixels"](np,refs[ref],{**refs[ref],"path":files[ref]}) for ref in (a,b))
            endpoints[a] = {"min":int(x.min()),"max":int(x.max()),"count0":int(np.count_nonzero(x==0)),
                            "count65535":int(np.count_nonzero(x==65535))}
            endpoints[b] = {"min":int(y.min()),"max":int(y.max()),"count0":int(np.count_nonzero(y==0)),
                            "count65535":int(np.count_nonzero(y==65535))}
            by_region={}
            for r in regions:
                x0,y0=r["x"],r["y"]
                subset=np.s_[y0:y0+r["height"],x0:x0+r["width"]]
                ms=scope["metrics"](scope["sums"](x[subset],y[subset],np))
                by_region[r["regionRef"]]={"meanAdu":(ms["meanLeft"]+ms["meanRight"])/2,
                                            "halfPairedVarianceAdu2":ms["unscaledDifferenceSampleVarianceAdu2"]/2}
            rows.append({"pair":pair["inputRefs"],"byRegion":by_region})
        pairs[key]=rows
    summarized={}
    for region in regions:
        name=region["regionRef"]
        medians={}
        for key in ids:
            obs=[row["byRegion"][name] for row in pairs[key]]
            medians[key] = {"filter":groups[key]["filter"],
                            "medianMeanAdu":statistics.median(row["meanAdu"] for row in obs),
                            "medianHalfPairedVarianceAdu2":statistics.median(row["halfPairedVarianceAdu2"] for row in obs)}
        baseline=medians[ids[0]]["medianMeanAdu"]
        points={key:(medians[key]["medianMeanAdu"]-baseline,medians[key]["medianHalfPairedVarianceAdu2"])
                for key in ids[1:]}
        summarized[name]={"groupMedians":medians,"biasSigmaAdu":medians[ids[0]]["medianHalfPairedVarianceAdu2"]**0.5,
                          "flatMedianSignalSpanAdu":max(p[0] for p in points.values())-min(p[0] for p in points.values()),
                          "allMarchFilters":fit(list(points.values())),
                          "omitOneFilter":{key:fit([p for k,p in points.items() if k!=key]) for key in points}}
    result={"planSha256":plan_pin,"framesVerified":len(endpoints),"pairedMeasurements":pairs,
            "endpointsByInput":endpoints,"regions":summarized,"gainElectronsPerAduQualified":False,
            "readNoiseElectronsQualified":False,"physicalVariance":None,"scientificClosures":0}
    print(write(report,result))


if __name__ == "__main__":
    main()