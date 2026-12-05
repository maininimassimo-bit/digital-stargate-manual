"""Aggregate the detector-matched OH contrast shared by four A826 science poses."""
import argparse
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import statistics

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("reports", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--through-ifu", type=int, choices=range(1,25), default=24,
                    help="Validate a complete ordered prefix and label partial coverage")
args = parser.parse_args()
reports, output = args.reports, args.output
PLAN_SHA="d3094d3b7674943cfac1b2104731cd42524392c579acec200dae1476d4c43594"
OFFSETS=(-8,0,8)
POSES=(1,2,3,4)
IFUS=range(1,args.through_ifu+1)
PAIRS=tuple(combinations(range(len(POSES)),2))
NAMES=tuple(f"pose{i}MinusSky" for i in POSES)+tuple(f"pose{b+1}MinusPose{a+1}" for a,b in PAIRS)


def statistics_for(values):
    if not values:
        return {"n":0}
    return {"n":len(values),"median":statistics.median(values),"min":min(values),
            "max":max(values),"positive":sum(val>0 for val in values)}


pooled={offset:{} for offset in OFFSETS}
pins={}
protocol_bytes=(reports.parent/"protocollo.json").read_bytes()
if sha256(protocol_bytes).hexdigest()!=PLAN_SHA:
    raise ValueError("Frozen experiment protocol differs")
protocol=json.loads(protocol_bytes)
if protocol["orderedPoses"]!=list(POSES) or protocol["ifuRange"]!=[1,24]:
    raise ValueError("Frozen experiment scope differs")
prior=reports.parent.parent/"BKL046-30Dor-A826-OH-tre-pose-20261205"
THREE_POSE_SHA="5bfcfe4ebe16e54efa86b75b54aedd57b1c34dc1bcfc1fdd55b9558f3634f653"
three_pose_bytes=(prior/"riscontro.json").read_bytes()
if sha256(three_pose_bytes).hexdigest()!=THREE_POSE_SHA:
    raise ValueError("Frozen three-pose rollup differs")
three_pose=json.loads(three_pose_bytes)
support_changes={}
for ifu in IFUS:
    path=reports/f"IFU-{ifu:02}.json"
    raw=path.read_bytes()
    item=json.loads(raw)
    if (item["ifu"]!=ifu or item["common"]["orderedPoses"]!=list(POSES)
        or set(item["results"])!={"1","2","3","4"} or item["featureCentreAirAngstrom"]!=6568.780
        or item["registeredCelestialAperture"] is not False):
        raise ValueError(f"{path.name}: wrong experimental scope")
    metrics=item["common"]["measurement"]["centreOffsetsA"]
    previous_bytes=(prior/"ifu"/path.name).read_bytes()
    if sha256(previous_bytes).hexdigest()!=three_pose["reportSha256"][path.name]:
        raise ValueError(f"{path.name}: frozen three-pose report differs")
    previous=json.loads(previous_bytes)
    if item["sky"]!=previous["sky"] or any(
        item["results"][str(pose)]!=previous["results"][str(pose)] for pose in (1,2,3)
    ):
        raise ValueError(f"{path.name}: sky or existing paired fits changed")
    old_measurement=previous["common"]["measurement"]
    new_measurement=item["common"]["measurement"]
    support_changes[str(ifu)]={}
    for key in ("detectorRowsCommon","jointGoodRows"):
        if new_measurement[key]>old_measurement[key]:
            raise ValueError(f"{path.name}: common support grew after adding a pose")
        support_changes[str(ifu)][key]={"three":old_measurement[key],"four":new_measurement[key]}
    for offset in OFFSETS:
        rows=metrics[str(offset)]["slices"]
        numbers=[row["slice"] for row in rows]
        if (len(rows)!=metrics[str(offset)]["slicesCompared"] or len(set(numbers))!=len(numbers)
            or any(not 1<=value<=48 for value in numbers)):
            raise ValueError(f"{path.name}: invalid support census")
        previous_by_slice={row["slice"]:row for row in old_measurement["centreOffsetsA"][str(offset)]["slices"]}
        for row in rows:
            before=previous_by_slice.get(row["slice"])
            if before is None or any(
                n>m for n,m in zip(row["bandCountsBlueCoreRed"],before["bandCountsBlueCoreRed"],strict=True)
            ):
                raise ValueError(f"{path.name}: added a slice or detector sample after intersecting more inputs")
        values=[]
        for row in rows:
            y=row["posesCountPerSecond"]
            differences=row["posesMinusSky"]
            sky=row["skyCountPerSecond"]
            if (len(y)!=len(POSES) or len(differences)!=len(POSES) or min(row["bandCountsBlueCoreRed"])<8
                or any(abs(actual-base+sky)>1e-10 for actual,base in zip(differences,y,strict=True))):
                raise ValueError(f"{path.name}: detector contrast differs")
            values.append(differences+[differences[b]-differences[a] for a,b in PAIRS])
        pooled[offset][ifu]=values
    pins[path.name]=sha256(raw).hexdigest()

aggregate={}
for offset,detectors in pooled.items():
    by_axis={}
    for index,name in enumerate(NAMES):
        flat=[row[index] for rows in detectors.values() for row in rows]
        values=statistics_for(flat)
        by_detector={str(ifu):statistics_for([row[index] for row in rows]) for ifu,rows in detectors.items()}
        exclusion={}
        for drop in IFUS:
            remained=[row[index] for ifu,rows in detectors.items() if ifu!=drop for row in rows]
            if remained:
                exclusion[str(drop)]=statistics.median(remained)
        by_axis[name]={"pooledSlices":values,"byIfu":by_detector,"leaveOneIfuOutMedian":exclusion,
                       "maxLeaveOneIfuShift":max(abs(v-values["median"]) for v in exclusion.values()) if exclusion else None}
    aggregate[str(offset)]=by_axis
report={"completeIfuCoverage":args.through_ifu==24,"protocolSha256":PLAN_SHA,"threePoseRollupSha256":THREE_POSE_SHA,"perIfuSupport":support_changes,"ifus":list(IFUS),"reportSha256":pins,"orderedPoses":list(POSES),"byOffsetAngstrom":aggregate,
        "registeredCelestialAperture":False,"scientificEquivalenceVerified":False}
with output.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")
