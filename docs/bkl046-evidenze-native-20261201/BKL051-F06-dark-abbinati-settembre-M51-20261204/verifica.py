"""Measure same-session dark controls for the September M51 flats, in ADU."""
from datetime import datetime
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import struct
import sys
import xml.etree.ElementTree as ET


HERE=Path(__file__).resolve().parent
WORK=HERE.parent
INVENTORY=WORK/"dark695-fd-search-20261023-r1"/"dark-header-rows.jsonl"
FLATS=WORK/"BKL051-F06-ripetizione-stagionale-M51-20261204"/"riscontro.json"
READER=WORK/"BKL051-F06-deriva-flat-M51-20261204"/"verifica.py"
PINS={
    "inventory":"a7ca7902e32949466beb7ae465304ee9d38d2ade29247858491dd92dc3eb0f7e",
    "flats":"e15b4d1172ab3b539df3cfbbf0ea9acfefe8b61fa1f0f3d49f2986e009b56fa8",
    "reader":"15899b4e72417c2b2a4fd192328e99d8e9aa9b55fbbe61bbc1a447974f603754",
}
FILESYSTEM=Path("F:/Astrofotografia")
CAMERA={"INSTRUME":"695A-M","IMAGETYP":"DARK","GAIN":"15","OFFSET":"132","XBINNING":"1",
        "YBINNING":"1","SET-TEMP":"-10.0"}
NS="{http://www.pixinsight.com/xisf}"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def pinned(path,name):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==PINS[name],f"Unexpected digest: {name}")
    return raw


def decode(row,np):
    file=Path(row["path"])
    need(file.suffix.casefold()==".xisf" and file.is_relative_to(FILESYSTEM) and
         file.resolve(strict=True)==FILESYSTEM.resolve(strict=True)/file.relative_to(FILESYSTEM),"Dark file scope")
    before=file.stat()
    raw=file.read_bytes()
    after=file.stat()
    fields=("st_size","st_mtime_ns","st_ino","st_dev")
    need(all(getattr(before,k)==getattr(after,k) for k in fields) and
         before.st_size==len(raw)==row["bytes"] and raw[:8]==b"XISF0100","Dark object changed")
    size,reserved=struct.unpack_from("<II",raw,8)
    end=16+size
    need(reserved==0 and end==row["headerBytesRead"] and
         sha256(raw[:end]).hexdigest()==row["headerSha256"],"Dark header changed")
    images=ET.fromstring(raw[16:end]).findall(NS+"Image")
    need(len(images)==1,"Multiple image planes")
    image=images[0]
    attrs=image.attrib
    need(attrs["geometry"]=="2752:2160:1" and attrs["sampleFormat"]=="UInt16" and
         attrs["imageType"]=="DARK" and attrs.get("byteOrder","little")=="little" and
         not attrs.get("compression"),"Dark pixel layout")
    scheme,offset,length=attrs["location"].split(":")
    offset,length=int(offset),int(length)
    need(scheme=="attachment" and offset>=end and length==2752*2160*2 and
         offset+length==len(raw),"Dark attachment boundary")
    return np.frombuffer(raw,dtype="<u2",offset=offset).reshape(2160,2752),sha256(raw).hexdigest()


def main():
    report=Path(sys.argv[1])
    raw=pinned(INVENTORY,"inventory")
    rows=[json.loads(line) for line in raw.splitlines() if line.strip()]
    need(len(rows)==1775,"Archive scan coverage changed")
    matches=[r for r in rows if all(r["keywords"].get(k)==[v] for k,v in CAMERA.items())]
    need(len(matches)==20,"Unexpected matching dark count")
    flats=json.loads(pinned(FLATS,"flats"))
    helper={"__name__":"frozen_xisf","__file__":str(READER)}
    exec(compile(pinned(READER,"reader"),str(READER),"exec"),helper)
    material=json.loads(helper["pinned"](helper["MATERIAL"]/"material.json",helper["MATERIAL_SHA"]))
    contract=helper["bound_json"](material["calibrationContract"])
    refs={row["inputRef"]:row for row in contract["snapshot"]["rows"]}
    design=helper["bound_json"](material["calibrationPairDesign"])
    regions=[dict(regionRef="FULL_FRAME",x=0,y=0,width=2752,height=2160),
             *design["requiredPredeclaredRegions"]]
    sys.path.insert(0,str(helper["RUNTIME"]))
    import numpy as np

    all_digests=set()
    results=[]
    for group in flats["byFilter"]:
        exposure=Decimal(str(group["septemberExposureSeconds"]))
        selected=sorted((r for r in matches if Decimal(r["keywords"]["EXPTIME"][0])==exposure),
                        key=lambda r:r["keywords"]["DATE-OBS"][0])
        need(len(selected)==5,"Missing exact dark group")
        timings=[datetime.fromisoformat(r["keywords"]["DATE-OBS"][0]) for r in selected]
        flat_times=[datetime.fromisoformat(refs[key]["dateObs"]) for item in group["septemberPairs"] for key in item["pair"]]
        need(all(t.date().isoformat()=="2026-09-16" for t in timings+flat_times),"Date group changed")
        matrices=[]
        frozen=[]
        for i,row in enumerate(selected):
            image,pin=decode(row,np)
            need(pin not in all_digests,"Duplicate dark payload")
            all_digests.add(pin)
            matrices.append(image)
            frozen.append(dict(ref=f"D{i+1}",sha256=pin,headerSha256=row["headerSha256"],
                               min=int(image.min()),max=int(image.max())))
        per_region={}
        for r in regions:
            x,y=r["x"],r["y"]
            section=np.s_[y:y+r["height"],x:x+r["width"]]
            dark_pairs=[helper["metrics"](helper["sums"](matrices[i][section],matrices[i+1][section],np))
                        for i in (0,2)]
            d_mean=median((r["meanLeft"]+r["meanRight"])/2 for r in dark_pairs)
            d_var=median(r["unscaledDifferenceSampleVarianceAdu2"]/2 for r in dark_pairs)
            region=group["regions"][r["regionRef"]]
            net_mean=region["septemberMeanAdu"]-d_mean
            net_var=region["septemberHalfDifferenceVarianceAdu2"]-d_var
            need(net_mean>0 and net_var>0,"Invalid dark-subtracted moment")
            per_region[r["regionRef"]]=dict(darkMeanAdu=d_mean,darkHalfDifferenceVarianceAdu2=d_var,
                darkVarianceFractionOfFlat=d_var/region["septemberHalfDifferenceVarianceAdu2"],
                darkSubtractedMeanAdu=net_mean,darkSubtractedHalfDifferenceVarianceAdu2=net_var,
                descriptivePhotoResponseVariancePerSignal=net_var/net_mean)
        gaps=[min(abs((t-flat).total_seconds()) for t in timings) for flat in flat_times]
        results.append(dict(filter=group["filter"],exposureSeconds=str(exposure),sourceFrames=frozen,
                            maxNearestFlatToDarkSeconds=max(gaps),pairRefs=[["D1","D2"],["D3","D4"]],
                            heldOutDark="D5",regions=per_region))
    need(len(all_digests)==20,"Dark identity coverage")
    data=dict(schema="BKL051_F06_M51_SAME_DAY_DARK_CONTROL_V1",pins=PINS,archivedHeadersScanned=len(rows),
              darkFilesVerified=len(all_digests),darkPairs=8,flatPairs=8,heldOutDarks=4,
              sameInstrumentSerialAttested=False,physicalGainQualified=False,readNoiseQualified=False,
              linearityTestQualified=False,nativeExecutions=0,scientificClosures=0,byFilter=results)
    with report.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(data,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps({row["filter"]:[row["maxNearestFlatToDarkSeconds"],row["regions"]["FULL_FRAME"]] for row in results}))


if __name__=="__main__":
    main()