"""Compare the frozen M51 flat series at repeated filters, in ADU."""
from datetime import date
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
from statistics import median
import sys


HERE=Path(__file__).resolve().parent
WORK=HERE.parent
READER=WORK/"BKL051-F06-deriva-flat-M51-20261204"/"verifica.py"
READER_PIN="15899b4e72417c2b2a4fd192328e99d8e9aa9b55fbbe61bbc1a447974f603754"
PRIOR=WORK/"BKL051-F06-trasferimento-fotonico-M51-20261204"/"riscontro.json"
PRIOR_PIN="3a677a0ec7e8b7968ce59c09628ba193cb7e42f0866a7825823b3d9acee86729"
SOURCE_PREFIX=PureWindowsPath("K:/DigitalStarGate/BKL051/work")
PAIRS=(("CAL-SERIES-01","CAL-SERIES-06"),("CAL-SERIES-02","CAL-SERIES-07"),
       ("CAL-SERIES-04","CAL-SERIES-08"),("CAL-SERIES-05","CAL-SERIES-09"))


def need(ok,message):
    if not ok:
        raise ValueError(message)


def pinned(path,wanted):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==wanted,f"Unexpected digest: {path.name}")
    return raw


def main():
    report=Path(sys.argv[1])
    reader={"__name__":"frozen_xisf","__file__":str(READER)}
    exec(compile(pinned(READER,READER_PIN),str(READER),"exec"),reader)
    prior=json.loads(pinned(PRIOR,PRIOR_PIN))
    material=json.loads(reader["pinned"](reader["MATERIAL"]/"material.json",reader["MATERIAL_SHA"]))
    design=reader["bound_json"](material["calibrationPairDesign"])
    contract=reader["bound_json"](material["calibrationContract"])
    groups={row["groupRef"]:row for row in design["groups"]}
    refs={row["inputRef"]:row for row in contract["snapshot"]["rows"]}
    regions=[dict(regionRef="FULL_FRAME",x=0,y=0,width=2752,height=2160),
             *design["requiredPredeclaredRegions"]]
    need(len(regions)==10,"Unexpected spatial design")
    sys.path.insert(0,str(reader["RUNTIME"]))
    import numpy as np

    read_files={}
    results=[]
    for early,late in PAIRS:
        a,b=groups[early],groups[late]
        need(a["frameKind"]==b["frameKind"]=="FLAT" and a["filter"]==b["filter"] and
             len(a["pairs"])==5 and len(b["pairs"])==2,"Group design changed")
        dates=[date.fromisoformat(g["acquisitionDate"]) for g in (a,b,groups["CAL-SERIES-00"])]
        need((dates[1]-dates[0]).days==178 and (dates[2]-dates[1]).days==28,"Date gaps changed")
        late_pairs=[]
        for pair in b["pairs"]:
            left,right=pair["inputRefs"]
            data=[]
            for key in (left,right):
                row=refs[key]
                need(key not in read_files and row["frameKind"]=="FLAT" and row["filter"]==b["filter"] and
                     (row["camera"],row["gainSetting"],row["offsetSetting"],row["setTemperatureC"])==
                     ("695A-M",15,132,-10) and row["geometry"]==[2752,2160,1],"Input scope changed")
                path=WORK.joinpath(*PureWindowsPath(row["path"]).relative_to(SOURCE_PREFIX).parts)
                image=reader["pixels"](np,row,{**row,"path":path})
                need(int(image.min())>0 and int(image.max())<65535,"Flat endpoints reached")
                read_files[key]=row["sha256"]
                data.append(image)
            measurements={}
            for r in regions:
                x,y=r["x"],r["y"]
                section=np.s_[y:y+r["height"],x:x+r["width"]]
                ms=reader["metrics"](reader["sums"](data[0][section],data[1][section],np))
                measurements[r["regionRef"]]=dict(meanAdu=(ms["meanLeft"]+ms["meanRight"])/2,
                                  halfDifferenceVarianceAdu2=ms["unscaledDifferenceSampleVarianceAdu2"]/2)
            late_pairs.append(dict(pair=[left,right],measurements=measurements))
        comparisons={}
        for r in regions:
            name=r["regionRef"]
            summary=prior["regions"][name]["groupMedians"]
            older=summary[early]
            bias=summary["CAL-SERIES-00"]["medianMeanAdu"]
            m=median(row["measurements"][name]["meanAdu"] for row in late_pairs)
            v=median(row["measurements"][name]["halfDifferenceVarianceAdu2"] for row in late_pairs)
            signal_early=older["medianMeanAdu"]-bias
            signal_late=m-bias
            need(older["filter"]==b["filter"] and min(signal_early,signal_late)>0 and v>0,
                 "Incomparable region")
            initial=older["medianHalfPairedVarianceAdu2"]
            comparisons[name]=dict(marchMeanAdu=older["medianMeanAdu"],septemberMeanAdu=m,
                   marchHalfDifferenceVarianceAdu2=initial,septemberHalfDifferenceVarianceAdu2=v,
                   varianceRatio=v/initial,signalRatioAfterIllustrativeBiasShift=signal_late/signal_early,
                   variancePerSignalRatioAfterIllustrativeBiasShift=(v/signal_late)/(initial/signal_early))
        results.append(dict(filter=b["filter"],groups=[early,late],marchExposureSeconds=a["exposureSeconds"],
                            septemberExposureSeconds=b["exposureSeconds"],septemberPairs=late_pairs,
                            regions=comparisons))
    need(len(read_files)==16,"Repeated or missing independent read")
    data=dict(schema="BKL051_F06_M51_SEASONAL_FILTER_REPLAY_V1",readerSha256=READER_PIN,
              priorReportSha256=PRIOR_PIN,pairDesignSha256=material["calibrationPairDesign"]["sha256"],
              earlyPairs=20,latePairs=8,lateFiles=read_files,daysBetweenFlatSessions=178,daysFromLateFlatsToBias=28,
              biasUsedForIllustrativeSignalTranslation=True,byFilter=results,physicalGainQualified=False,
              readNoiseQualified=False,nativeExecutions=0,scientificClosures=0)
    encoded=(json.dumps(data,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    with report.open("xb") as f:
        f.write(encoded)
    print(json.dumps({row["filter"]:row["regions"]["FULL_FRAME"] for row in results}))


if __name__=="__main__":
    main()