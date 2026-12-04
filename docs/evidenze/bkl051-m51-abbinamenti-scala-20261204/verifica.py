from datetime import datetime
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import struct
import sys
import xml.etree.ElementTree as ET

MATERIAL, PROPOSAL, DEPS = map(Path, sys.argv[1:])
NS="{http://www.pixinsight.com/xisf}"
W,H=2752,2160
CROP=slice(24,2136)
SCALES=(1,4,16,64)
COUNT=10


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin,length=None):
    raw=path.read_bytes()
    if digest(raw)!=pin or (length is not None and len(raw)!=length):
        raise ValueError(f"Pin differs for {path.name}")
    return raw


def decode(raw,row,np):
    if raw[:8]!=b"XISF0100":
        raise ValueError("Invalid XISF")
    length,reserved=struct.unpack_from("<II",raw,8)
    if reserved or length+16!=row["headerByteLength"]:
        raise ValueError("XISF header length differs")
    text=raw[16:16+length]
    if digest(raw[:16+length])!=row["headerSha256"] or b"<!DOCTYPE" in text.upper() or b"<!ENTITY" in text.upper():
        raise ValueError("XISF header differs")
    root=ET.fromstring(text)
    image,=root.findall(NS+"Image")
    want=f"attachment:{row['attachmentOffset']}:{row['attachmentByteLength']}"
    if (image.get("location")!=want or image.get("geometry")!=f"{W}:{H}:1" or
            image.get("sampleFormat")!="UInt16" or image.get("byteOrder","little")!="little" or
            image.get("compression") or row["attachmentByteLength"]!=2*W*H or
            row["attachmentOffset"]+row["attachmentByteLength"]!=len(raw)):
        raise ValueError("XISF camera profile differs")
    return np.frombuffer(raw,dtype="<u2",count=W*H,offset=row["attachmentOffset"]).reshape(H,W)


def sample_var(values,np):
    count=values.size
    bound=int(np.max(np.abs(values)))
    if bound*bound*count>np.iinfo(np.int64).max:
        raise ValueError("Difference exceeds exact accumulation range")
    total=int(values.sum(dtype=np.int64))
    square=int(np.square(values,dtype=np.int64).sum(dtype=np.int64))
    return (count*square-total*total)/(count*(count-1))


def alternatives(indices):
    if not indices:
        yield ()
        return
    first,*others=indices
    for position,second in enumerate(others):
        remaining=others[:position]+others[position+1:]
        for matching in alternatives(remaining):
            yield ((first,second),*matching)


def describe(items,np):
    return dict(minimum=float(np.min(items)),median=float(np.median(items)),maximum=float(np.max(items)))


def main():
    sys.path.insert(0,str(DEPS))
    import numpy as np
    bundle=json.loads(read(MATERIAL/"material.json","c4a89d5fa979de38ac264d8cf619c44204cc35fdfc6fe7bd353d73a1bc1e8120"))
    custody=bundle["f06Storage"]["custody"]
    copies=json.loads(read(Path(custody["path"]),custody["sha256"],custody["byteLength"]))["copies"]
    raw_proposal=read(PROPOSAL,"e2dd87770515d0a488205572914721e4e6cb628f195a4ae2319ab81831a10785")
    proposed=json.loads(raw_proposal)
    if proposed["selectedGroupRef"]!="CAL-SERIES-04" or proposed["selectedFrameCount"]!=COUNT:
        raise ValueError("Wrong launch group")
    frames=[]
    times=[]
    for row,copy in zip(proposed["selectedRows"],copies,strict=True):
        if any(row[key]!=copy[key] for key in ("inputRef","byteLength","sha256")):
            raise ValueError("Copy provenance differs")
        raw=read(Path(copy["path"]),copy["sha256"],copy["byteLength"])
        frames.append(decode(raw,row,np)[CROP,:])
        times.append(datetime.fromisoformat(row["dateObs"]))
    seconds=[(time-times[0]).total_seconds() for time in times]
    if len(seconds)!=COUNT or not all(a<b for a,b in zip(seconds,seconds[1:])):
        raise ValueError("Capture order differs")
    pair_metrics={}
    pixels=frames[0].size
    for pair in combinations(range(COUNT),2):
        a,b=pair
        delta=np.subtract(frames[a],frames[b],dtype=np.int32)
        variance=sample_var(delta,np)
        stats={}
        for width in SCALES:
            blocks=delta.reshape(delta.shape[0]//width,width,delta.shape[1]//width,width).sum((1,3),dtype=np.int64)
            stats[str(width)]=sample_var(blocks,np)/(width*width*variance)
        pair_metrics[pair]=dict(midExposureLagSeconds=seconds[b]-seconds[a],
                                residualVarianceRawAdu2=variance,blockSumVsPixelVariance=stats)
    canonical=tuple((a,a+1) for a in range(0,COUNT,2))
    matchings=list(alternatives(list(range(COUNT))))
    if len(matchings)!=945 or matchings.count(canonical)!=1 or any(len(matching)!=5 for matching in matchings):
        raise ValueError("Pair assignment coverage differs")
    def record(matching):
        rows=[pair_metrics[key] for key in matching]
        return dict(meanResidualVarianceAdu2=float(np.mean([row["residualVarianceRawAdu2"] for row in rows])),
                    meanLagSeconds=float(np.mean([row["midExposureLagSeconds"] for row in rows])),
                    **{f"meanBlockRatio{size}":float(np.mean([row["blockSumVsPixelVariance"][str(size)] for row in rows]))
                       for size in SCALES})
    canonical_value=record(canonical)
    all_values=[record(matching) for matching in matchings]
    comparisons={}
    for key,value in canonical_value.items():
        others=np.array([row[key] for row in all_values])
        comparisons[key]=dict(canonical=value,distribution=describe(others,np),
            rankAscending=1+int(np.count_nonzero(others<value)),
            tiedAssignments=int(np.count_nonzero(others==value)))
    sorted_pairs=sorted(pair_metrics.values(),key=lambda row:row["midExposureLagSeconds"])
    quartiles=np.array_split(np.arange(len(sorted_pairs)),4)
    lag_sections=[dict(pairs=len(group),
        lag=describe([sorted_pairs[k]["midExposureLagSeconds"] for k in group],np),
        variance=describe([sorted_pairs[k]["residualVarianceRawAdu2"] for k in group],np),
        scale64=describe([sorted_pairs[k]["blockSumVsPixelVariance"]["64"] for k in group],np)) for group in quartiles]
    result=dict(group=proposed["selectedGroupRef"],sourceFrames=COUNT,uniquePairsExamined=len(pair_metrics),
                disjointAssignmentsExamined=len(matchings),registeredAdjacentAssignmentPresent=True,
                crop=dict(rows=[24,2136],columns=[0,W],pixels=pixels),scales=list(SCALES),
                comparison=comparisons,lagQuartiles=lag_sections,repeatedUseAcrossAssignments=True,
                physicalGainQualified=False,readNoiseQualified=False,nativeExecutions=0,
                admissionRequested=False,scientificClosures=0)
    print(json.dumps(result,sort_keys=True,indent=2))

if __name__=="__main__":
    main()
