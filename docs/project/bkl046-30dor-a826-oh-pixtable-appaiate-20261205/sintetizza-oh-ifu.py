"""Summarise detector-matched OH evidence across the available A826 IFUs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import statistics as stat

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("reports",type=Path)
parser.add_argument("output",type=Path)
parser.add_argument("--ifus",type=int,choices=range(1,25),nargs="+",required=True)
args=parser.parse_args()


def measure(values):
    if not values:
        return {"n":0}
    return {"n":len(values),"median":stat.median(values),"min":min(values),"max":max(values),
            "positive":sum(v>0 for v in values)}


requested=sorted(set(args.ifus))
if len(requested)!=len(args.ifus):
    raise ValueError("Repeated IFU selection")
offsets=(-8,0,8)
pooled={offset:[] for offset in offsets}
by_detector={offset:{} for offset in offsets}
summaries={}
pins={}
for ifu in requested:
    file=args.reports/f"IFU-{ifu:02}.json"
    raw=file.read_bytes()
    item=json.loads(raw)
    if (item["ifu"]!=ifu or item["common"]["orderedPoses"]!=[1,2]
        or set(item["results"])!={"1","2"} or item["featureCentreAirAngstrom"]!=6568.780):
        raise ValueError(f"{file.name}: mismatched scope")
    metrics=item["common"]["measurement"]["centreOffsetsA"]
    sums={}
    for offset in offsets:
        data=metrics[str(offset)]
        rows=data["slices"]
        ids=[row["slice"] for row in rows]
        if (len(rows)!=data["slicesCompared"] or len(ids)!=len(set(ids))
            or any(not 1<=n<=48 for n in ids)):
            raise ValueError(f"{file.name}: invalid slice membership")
        values=[]
        for row in rows:
            a,b=row["posesMinusSky"]
            sky=row["skyCountPerSecond"]
            if (min(row["bandCountsBlueCoreRed"])<8
                or any(abs(actual-reference+sky)>1e-10
                       for actual,reference in zip((a,b),row["posesCountPerSecond"],strict=True))):
                raise ValueError(f"{file.name}: invalid contrast or support")
            values.append((a,b,b-a))
        pooled[offset].extend(values)
        by_detector[offset][ifu]=values
        sums[str(offset)]=dict(zip(("pose1MinusSky","pose2MinusSky","pose2MinusPose1"),
                                  (measure([row[i] for row in values]) for i in range(3)),strict=True))
    summaries[str(ifu)]=sums
    pins[file.name]=sha256(raw).hexdigest()
aggregate={}
for offset,values in pooled.items():
    by_axis={}
    for index,name in enumerate(("pose1MinusSky","pose2MinusSky","pose2MinusPose1")):
        detector_medians=[s[str(offset)][name]["median"] for s in summaries.values()
                          if s[str(offset)][name]["n"]]
        pool=measure([row[index] for row in values])
        detector=measure(detector_medians)
        exclusions={}
        if pool["n"]:
            for drop in requested:
                remaining=[row[index] for ifu,rows in by_detector[offset].items()
                           if ifu!=drop for row in rows]
                if remaining:
                    exclusions[str(drop)]={"remainingSlices":len(remaining),
                                           "median":stat.median(remaining)}
        sensitivity={}
        if exclusions:
            medians=[case["median"] for case in exclusions.values()]
            sensitivity={"minMedian":min(medians),"maxMedian":max(medians),
                         "maxShift":max(abs(median-pool["median"]) for median in medians)}
        by_axis[name]={"pooledSlices":pool,"medianAcrossDetectorMedians":detector,
                       "leaveOneIfuOut":exclusions,"exclusionSensitivity":sensitivity}
    aggregate[str(offset)]=by_axis
report={"ifus":requested,"packetSha256":pins,"posedRelativeToSky":[1,2],
        "scope":"detector-matched descriptive contrasts on joint slice support",
        "byIfu":summaries,"byOffsetAngstrom":aggregate,
        "registeredCelestialAperture":False,"scientificEquivalenceVerified":False}
with args.output.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps({"ifus":requested,"centre":aggregate["0"]}))