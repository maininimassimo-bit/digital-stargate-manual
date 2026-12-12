from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import runpy
from statistics import median
import sys


HERE = Path(__file__).parent
PINS = {
    "sensibilita-ifu.py": "8e82043336016f1853297500d8b877204e3764ce016d9787384cffa28c2f2f57",
    "riscontro-a.json": "ad350b78327c53c510815acea0c1a861eb8e57c8ced00cf0e7b2260ca47e0633",
    "gruppi-24-omessi4-a.json": "276e87acda2e73f337ddd1755b8df9025cb32c2560fbd6e6bcd15a81079d087b",
}


def pinned(name):
    raw = (HERE / name).read_bytes()
    if sha256(raw).hexdigest() != PINS[name]:
        raise ValueError(f"{name}: digest differs")
    return raw


def response(values, excluded, members):
    return median(values[ifu] for ifu in members if ifu not in excluded)


def main():
    pinned("sensibilita-ifu.py")
    meas = runpy.run_path(str(HERE/"sensibilita-ifu.py"))
    summary = json.loads(pinned("riscontro-a.json"))
    observed = json.loads(pinned("gruppi-24-omessi4-a.json"))
    groups,sizes = meas["reduce_groups"](HERE,summary["readReports"])
    ifus = sorted(groups)
    assert ifus == list(range(1,25)) and sum(sizes.values()) == 1036
    column = meas["LABELS"].index("pose4MinusPose3")
    variants = {mode:{ifu:groups[ifu][mode][column] for ifu in ifus} for mode in meas["VARIANTS"]}
    models = {}
    exceptions = []
    for mode, values in variants.items():
        by_size = {}
        for omitted in (0,1,2,3,4):
            cases = [(group,response(values,group,ifus)) for group in combinations(ifus,omitted)]
            non_positive = [group for group,measure in cases if measure<=0]
            smallest = min(measure for _,measure in cases)
            largest = max(measure for _,measure in cases)
            by_size[str(omitted)] = {
                "subsets":len(cases),"nonPositive":len(non_positive),"smallest":smallest,
                "largest":largest,"firstMinimumOmitted":next(group for group,value in cases if value==smallest),
                "numberOfMinimumOmissions":sum(value==smallest for _,value in cases),
            }
            if mode=="widerCore" and omitted==4:
                exceptions = non_positive
                wider_lower_bound = smallest
            if omitted==4:
                previous = observed["bySpectralChoice"][mode]["pose4MinusPose3"]
                assert (smallest,largest,len(non_positive)) == (
                    previous["subsetMedianMinimum"],previous["subsetMedianMaximum"],previous["nonPositiveSubsets"])
        models[mode] = by_size
    counts = Counter(ifu for group in exceptions for ifu in group)
    pool = sorted(counts)
    all_quartets = set(combinations(pool,4))
    lower_sets = [group for group in exceptions
                  if response(variants["widerCore"],group,ifus) == wider_lower_bound]
    assert len(exceptions) == 715 and exceptions == sorted(exceptions)
    assert all(response(variants["nominal"],group,ifus) > 0 for group in exceptions)
    widest = variants["widerCore"]
    ordered = sorted(widest.items(),key=lambda entry:(entry[1],entry[0]))
    report = {
        "inputPins":PINS,"contrast":"pose4MinusPose3","ifus":24,"sliceMembershipIdentical":True,
        "subsetResults":models,
        "widerCore":{
            "medianByIfu":wide_values(widest,sizes),
            "rankedIfus":[ifu for ifu,_ in ordered],
            "nonPositiveFourOmissionPool":pool,
            "nonPositiveOmissionCounts":dict(sorted(counts.items())),
            "nonPositiveExactlyAllQuartetsFromPool":all_quartets == set(exceptions),
            "nonPositiveForPositiveIfuOnly":all(widest[ifu]>0 for ifu in pool),
            "nonPositiveNominalOnSameOmission":0,
            "minimumExample":{"omitted":lower_sets[0],"median":wider_lower_bound},
        },
        "subsetIndependenceAssumed":False,"physicalSkyModelVerified":False,
    }
    output = Path(sys.argv[1])
    with output.open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=out)


def wide_values(values,sizes):
    return {str(ifu):{"median":value,"matchedSlices":sizes[str(ifu)]}
            for ifu,value in sorted(values.items())}


if __name__=="__main__":
    main()
