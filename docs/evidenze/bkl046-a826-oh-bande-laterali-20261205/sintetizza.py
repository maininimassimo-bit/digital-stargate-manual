from argparse import ArgumentParser
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from statistics import median


ROLLUP = "2fe33819177677fa98df9e66f6a35ac771bea1279b78757b1b2a04c40054acf7"
VARIANTS = ("nominal","sidebandsNearer","sidebandsFarther","narrowerCore","widerCore")
LABELS = tuple(f"pose{i}MinusSky" for i in range(1,5)) + tuple(
    f"pose{b+1}MinusPose{a+1}" for a,b in combinations(range(4),2))


def contrasts(values):
    return [*values,*(values[b]-values[a] for a,b in combinations(range(4),2))]


def summarize(records,names):
    nominal = records["nominal"]
    aggregate = {}
    for variant,rows in records.items():
        shared = sorted(set(rows)&set(nominal))
        if not shared:
            raise ValueError(f"No common support for {variant}")
        cells = {}
        for index,label in enumerate(LABELS):
            base = [values[index] for values in nominal.values()]
            common_before = [nominal[key][index] for key in shared]
            common_after = [rows[key][index] for key in shared]
            current = [values[index] for values in rows.values()]
            paired = [b-a for a,b in zip(common_before,common_after,strict=True)]
            ifu_paired = {ifu:median(row for key,row in zip(shared,paired,strict=True) if key[0]==ifu)
                          for ifu in sorted({key[0] for key in shared})}
            cells[label] = {"nominalAllMedian":median(base),"candidateAllMedian":median(current),
                            "nominalSharedMedian":median(common_before),"candidateSharedMedian":median(common_after),
                            "pairedDifferenceMedian":median(paired),
                            "pairedIFUMedianMinimum":min(ifu_paired.values()),
                            "pairedIFUMedianMaximum":max(ifu_paired.values()),
                            "positiveSharedSlices":sum(val>0 for val in common_after)}
        aggregate[variant] = {"slices":len(rows),"slicesAlsoNominal":len(shared),
                              "ifusAlsoNominal":len({key[0] for key in shared}),"contrasts":cells}
    return {"readReports":names,"ifus":len(names),"completeIfuCoverage":len(names)==24,
            "result":aggregate,"physicalSkyModelVerified":False,"scientificClosure":False}


def main():
    parser = ArgumentParser()
    parser.add_argument("directory",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--through",type=int,choices=range(1,25),default=24)
    args = parser.parse_args()
    records = {key:{} for key in VARIANTS}
    digests = {}
    protocol = None
    for ifu in range(1,args.through+1):
        name = f"IFU-{ifu:02}.json"
        data = (args.directory/name).read_bytes()
        doc = json.loads(data)
        if (doc["ifu"]!=ifu or doc["fourPoseRollupSha256"]!=ROLLUP
            or not doc["baselineReproduced"] or not doc["reverseDetectorOrderingIdentical"]
            or set(doc["variantSlices"])!=set(VARIANTS)):
            raise ValueError(f"Report scope differs: {name}")
        if protocol is None:
            protocol = doc["bands"]
        elif doc["bands"]!=protocol:
            raise ValueError("Spectral bands differ between IFUs")
        digests[name] = sha256(data).hexdigest()
        for key in VARIANTS:
            for row in doc["variantSlices"][key]:
                identifier = (ifu,row["slice"])
                if identifier in records[key] or len(row["posesMinusSky"]) != 4:
                    raise ValueError("Duplicate or incompatible detector slice")
                records[key][identifier] = contrasts(row["posesMinusSky"])
    report = summarize(records,digests)
    report["spectralBandsAngstromRelativeToOH"] = protocol
    report["fourPoseRollupSha256"] = ROLLUP
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=out)
    print(json.dumps({"ifus":args.through,"shared":{k:r["slicesAlsoNominal"] for k,r in report["result"].items()}}))


if __name__=="__main__":
    main()
