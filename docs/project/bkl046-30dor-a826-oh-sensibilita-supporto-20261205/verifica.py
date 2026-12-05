"""Decompose the change from adding A826 pose three into slice and pixel support."""
from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys

project,output=map(Path,sys.argv[1:])
old_dir=project/"BKL046-30Dor-A826-OH-pixtable-appaiate-20261205"
new_dir=project/"BKL046-30Dor-A826-OH-tre-pose-20261205"
TWO="982e2026c2d5aa1e1866d7b10e4a631bdc18a83f9b05488fa5423faf3a74586e"
THREE="5bfcfe4ebe16e54efa86b75b54aedd57b1c34dc1bcfc1fdd55b9558f3634f653"
AXES=("pose1MinusSky","pose2MinusSky","pose2MinusPose1")
BANDS=("-8","0","8")


def pinned(path,wanted):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=wanted:
        raise ValueError(f"Hash differs for {path.name}")
    return json.loads(raw)


old=pinned(old_dir/"riscontro-comune-24ifu.json",TWO)
new=pinned(new_dir/"riscontro.json",THREE)
if old["ifus"]!=new["ifus"] or new["ifus"]!=list(range(1,25)) or new["orderedPoses"]!=[1,2,3]:
    raise ValueError("Unexpected IFU or pose scope")


def extract(raw,offset,ifu):
    measurement=raw["common"]["measurement"]["centreOffsetsA"][offset]
    result={}
    for row in measurement["slices"]:
        key=(ifu,row["slice"])
        a,b=row["posesMinusSky"][:2]
        if key in result or min(row["bandCountsBlueCoreRed"])<8:
            raise ValueError("Duplicate slice or insufficient band support")
        result[key]=(a,b,b-a)
    return result


before={band:{} for band in BANDS}
after={band:{} for band in BANDS}
for ifu in new["ifus"]:
    name=f"IFU-{ifu:02}.json"
    previous=pinned(old_dir/"insieme-pose01-02"/name,old["packetSha256"][name])
    current=pinned(new_dir/"ifu"/name,new["reportSha256"][name])
    if previous["ifu"]!=ifu or current["ifu"]!=ifu or current["sky"]!=previous["sky"]:
        raise ValueError("Unexpected scope for detector")
    for band in BANDS:
        a,b=extract(previous,band,ifu),extract(current,band,ifu)
        if b.keys()-a.keys():
            raise ValueError("Intersection added a slice")
        before[band].update(a)
        after[band].update(b)

results={}
for band in BANDS:
    a,b=before[band],after[band]
    common=sorted(b)
    missing=sorted(a.keys()-b.keys())
    if not common:
        raise ValueError("Shared analysis has no support")
    comparison={}
    for axis,label in enumerate(AXES):
        overall=statistics.median(values[axis] for values in a.values())
        on_common=statistics.median(a[key][axis] for key in common)
        updated=statistics.median(b[key][axis] for key in common)
        if overall!=old["byOffsetAngstrom"][band][label]["pooledSlices"]["median"] or \
           updated!=new["byOffsetAngstrom"][band][label]["pooledSlices"]["median"]:
            raise ValueError("Published medians did not reproduce")
        differences=[b[key][axis]-a[key][axis] for key in common]
        excluded=statistics.median(a[key][axis] for key in missing) if missing else None
        keep_effect=on_common-overall
        within_effect=updated-on_common
        if abs(keep_effect+within_effect-(updated-overall))>1e-12:
            raise ValueError("Support effects did not telescope")
        comparison[label]={"twoPoseFull":overall,"twoPoseOnSurvivingSlices":on_common,
                           "threePoseOnSurvivingSlices":updated,"sliceSelectionShift":keep_effect,
                           "withinSliceResamplingOfSupportShift":within_effect,"totalShift":updated-overall,
                           "medianOfMatchedSliceChanges":statistics.median(differences),
                           "excludedSlicesBeforeMedian":excluded}
    detector_drops={str(ifu):sum(key[0]==ifu for key in missing) for ifu in new["ifus"]}
    results[band]={"twoPoseSliceCount":len(a),"threePoseSliceCount":len(b),"excludedSlices":len(missing),
                   "exclusionsByIfu":detector_drops,"contrasts":comparison}
report={"schema":"BKL046_A826_OH_SUPPORT_DECOMPOSITION_V1","twoPoseRollupSha256":TWO,
        "threePoseRollupSha256":THREE,"results":results,
        "physicalSkyModelVerified":False,"scientificClosures":0}
with output.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")
print(json.dumps(report["results"]["0"],sort_keys=True))
