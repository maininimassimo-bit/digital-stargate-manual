from argparse import ArgumentParser
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from statistics import median


PIN = "2fe33819177677fa98df9e66f6a35ac771bea1279b78757b1b2a04c40054acf7"
VARIANTS = ("nominal","sidebandsNearer","sidebandsFarther","narrowerCore","widerCore")
LABELS = tuple(f"pose{i}MinusSky" for i in range(1,5)) + tuple(
    f"pose{b+1}MinusPose{a+1}" for a,b in combinations(range(4),2))


def contrasts(values):
    return [*values,*(values[b]-values[a] for a,b in combinations(range(4),2))]


def read_input(path, expected):
    content = path.read_bytes()
    if sha256(content).hexdigest() != expected:
        raise ValueError(f"{path.name}: digest differs")
    return json.loads(content)


def reduce_groups(directory, manifest):
    grouped, sizes = {}, {}
    for name,pin in manifest.items():
        doc=read_input(directory/name,pin)
        if (doc["fourPoseRollupSha256"] != PIN or not doc["baselineReproduced"]
            or not doc["reverseDetectorOrderingIdentical"] or set(doc["variantSlices"]) != set(VARIANTS)):
            raise ValueError(f"Unverified IFU scope: {name}")
        ifu = doc["ifu"]
        if ifu in grouped or name != f"IFU-{ifu:02}.json":
            raise ValueError(f"Repeated or misnamed IFU: {name}")
        variant = {}
        for mode,rows in doc["variantSlices"].items():
            data = {row["slice"]:contrasts(row["posesMinusSky"]) for row in rows}
            if len(data)!=len(rows):
                raise ValueError(f"Duplicate slice for {name} {mode}")
            variant[mode] = data
        common = set.intersection(*(set(variant[key]) for key in VARIANTS))
        if not common:
            raise ValueError(f"No common slice support in {name}")
        sizes[str(ifu)] = len(common)
        grouped[ifu] = {mode:[median(variant[mode][index][contrast] for index in sorted(common))
                             for contrast in range(len(LABELS))] for mode in VARIANTS}
    return grouped,sizes


def contrast_report(groups, sets, variant, label):
    column = LABELS.index(label)
    nominal = {key:by_mode["nominal"][column] for key,by_mode in groups.items()}
    active = {key:by_mode[variant][column] for key,by_mode in groups.items()}
    observed, paired_change = [], []
    for group in sets:
        observed.append(median(active[key] for key in group))
        paired_change.append(median(active[key]-nominal[key] for key in group))
    return {"equalIfuMedian":median(active.values()),"positiveIfus":sum(x>0 for x in active.values()),
            "subsetMedianMinimum":min(observed),"subsetMedianMaximum":max(observed),
            "nonPositiveSubsets":sum(value<=0 for value in observed),
            "pairedChangeMinimum":min(paired_change),"pairedChangeMaximum":max(paired_change)}


def main():
    parser = ArgumentParser()
    parser.add_argument("summary",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--binding-sha256",required=True)
    parser.add_argument("--omit",type=int,choices=(0,1,2,4),default=4)
    args = parser.parse_args()
    summary = read_input(args.summary,args.binding_sha256)
    if summary["fourPoseRollupSha256"]!=PIN or summary["ifus"]!=len(summary["readReports"]):
        raise ValueError("Unexpected summary scope")
    groups,sizes = reduce_groups(args.summary.parent,summary["readReports"])
    if len(groups) != summary["ifus"] or len(groups) <= args.omit:
        raise ValueError("Incompatible IFU group count")
    keep=len(groups)-args.omit
    subsets=list(combinations(sorted(groups),keep))
    report = {"inputSummarySha256":args.binding_sha256,"ifus":len(groups),
              "slicesOnAllFiveSpectralChoices":sum(sizes.values()),"commonSlicesPerIfu":sizes,
              "groupsOmitted":args.omit,"numberOfSubsets":len(subsets),
              "allFiveChoicesOnSameSlices":True,"overlappingSubsetsIndependenceAssumed":False,
              "nativeCalibrationOrSkyModelValidated":False,
              "bySpectralChoice":{mode:{label:contrast_report(groups,subsets,mode,label)
                                      for label in LABELS} for mode in VARIANTS}}
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=out)
    print(json.dumps({key:report[key] for key in ("ifus","slicesOnAllFiveSpectralChoices","numberOfSubsets")}))


if __name__=="__main__":
    main()
