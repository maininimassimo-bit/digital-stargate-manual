import hashlib
from itertools import combinations
import json
from pathlib import Path
from statistics import median
import sys


PIN = "bc4fee78c5b6e5d5eccf9fdba8caab897db99c9885077998aea44bb0e655d166"
BANDS = ("F550M", "F658N", "F660N", "F814W")
VISITS = ("01", "02")


def analyze(left, right, candidates, reports):
    paired = []
    for record in candidates:
        a, b = record["measures"][left], record["measures"][right]
        if a is None or b is None:
            continue
        paired.append(dict(x=record["x"], y=record["y"], widths=[a[2], b[2]], rms=[a[3], b[3]],
                           deltaArcsec=b[2]-a[2]))
    values = [row["deltaArcsec"] for row in paired]
    dropped = [median(values[:i]+values[i+1:]) for i in range(len(values))] if len(values) > 1 else []
    unpaired = reports[right]["medianFwhmArcsec"] - reports[left]["medianFwhmArcsec"]
    return dict(left=left,right=right,number=len(paired),unpairedMedianDifferenceArcsec=unpaired,
                pairedMedianDifferenceArcsec=median(values) if values else None,
                pairedSigns={"positive":sum(x>0 for x in values),"negative":sum(x<0 for x in values),
                             "equal":sum(x==0 for x in values)},
                dropOneMedianRangeArcsec=[min(dropped),max(dropped)] if dropped else None,pairs=paired)


def main():
    source,out=map(Path,sys.argv[1:])
    raw=source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PIN:
        raise ValueError("Frozen PSF catalog changed")
    old=json.loads(raw)
    records,stats=old["records"],old["bands"]
    keys=[f"{visit}-{band}" for visit in VISITS for band in BANDS]
    positions={(record["x"],record["y"]) for record in records}
    if set(stats)!=set(keys) or len(positions)!=len(records) or len(records)!=old["candidates"]:
        raise ValueError("PSF candidate inventory changed")
    complete=[record for record in records if all(record["measures"][key] is not None for key in keys)]
    if len(complete)!=old["common"]:
        raise ValueError("Common-source count differs")
    for key in keys:
        samples=[record["measures"][key][2] for record in records if record["measures"][key] is not None]
        if len(samples)!=stats[key]["accepted"] or median(samples)!=stats[key]["medianFwhmArcsec"]:
            raise ValueError("Original per-image summary does not reproduce")
        if median(record["measures"][key][2] for record in complete)!=stats[key]["commonMedianFwhmArcsec"]:
            raise ValueError("Original common-source summary does not reproduce")

    intervisit=[analyze(f"01-{band}",f"02-{band}",records,stats) for band in BANDS]
    intravisit=[analyze(f"{visit}-{first}",f"{visit}-{second}",records,stats)
                for visit in VISITS for first,second in combinations(BANDS,2)]
    report=dict(schema="BKL046_N11B_ACS_PSF_PAIRWISE_SOURCE_WIDTHS_V1",sourceSha256=PIN,sourceCandidates=len(records),
                commonAllImages=len(complete),intervisit=intervisit,intravisit=intravisit,
                outputIsDescriptive=True,empiricalKernelQualified=False,nativeExecutions=0)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,indent=2,allow_nan=False)
        stream.write("\n")


if __name__=="__main__":
    main()