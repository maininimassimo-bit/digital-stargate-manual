"""Trace exact caliper breakpoints for the frozen finite ZTF M20 matching graph."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy
import sys

PINS={
    "misura.py":"634a395c2e165d0a12b03390cd98e785b0ed5c587bb971aa0b01cc16ffe9f415",
    "impronte.json":"c9fe901143e92d683dded199d0101d23798d5f52d0e7eb7f6ce788f97d0fc928",
    "riscontro.json":"774156f702ddef558a9c211ad56e48cb4824b2755459554b843955e697bf7395",
}


def main(base, out):
    for name,pin in PINS.items():
        assert sha256((base/name).read_bytes()).hexdigest()==pin
    source=runpy.run_path(str(base/"misura.py"))
    pins=source["read"](base/"impronte.json")
    protocol=source["read"](base/"protocollo-originale.json",pins["protocol"])
    roster=source["rows"](base,protocol)
    previous=source["read"](base/"riscontro.json",PINS["riscontro.json"])
    scales=protocol["features"]
    years=sorted({row[0] for row in roster.values()})
    edges={}
    for lunar,left in roster.items():
        if left[1]!="lunar":
            continue
        for control,right in roster.items():
            if right[:2]!=(left[0],"control"):
                continue
            distance={name:abs((left[2][name]-right[2][name])/scale) for name,scale in scales.items()}
            threshold=max(distance.values())
            edges[lunar,control]=(threshold,[name for name,value in distance.items() if value==threshold])

    def evaluate(features,cap):
        annual=[source["annual_assignments"](roster,year,features,cap) for year in years]
        assignments=[tuple(pair for subset in groups for pair in subset)
                     for groups in product(*(a[1] for a in annual))]
        cardinality=sum(a[0] for a in annual)
        if not cardinality:
            return dict(matches=0,assignments=0,metrics={})
        outcomes=source["quantile_bounds"](roster,assignments,assignments[0])
        fields=("minimumMedian","maximumMedian","positiveMedians","negativeMedians","zeroMedians")
        return dict(matches=cardinality,assignments=len(assignments),
                    metrics={metric:{name:item[name] for name in fields} for metric,item in outcomes.items()})

    anchors={"strict":protocol["caliperMultipliers"][0],"wide":protocol["caliperMultipliers"][1],
             "sameYearOnly":None}
    for name,cap in anchors.items():
        found=evaluate(scales,cap)
        old=previous["results"][name]
        assert (found["matches"],found["assignments"])==(old["maximumMatches"],old["assignmentCount"])
        assert all(value==old["outcomes"][metric][field]
                   for metric,items in found["metrics"].items() for field,value in items.items())

    thresholds=sorted(set(t for t,_ in edges.values()))
    steps=[]
    last_compatible=0
    for threshold in thresholds:
        current=evaluate(scales,threshold)
        changes=[dict(lunar=lunar,control=control,limitingFeatures=limits)
                 for (lunar,control),(t,limits) in sorted(edges.items()) if t==threshold]
        n=sum(t<=threshold for t,_ in edges.values())
        assert n-last_compatible==len(changes)
        last_compatible=n
        steps.append(dict(multiplier=threshold,eligibleEdges=n,newEdges=changes,**current))
    assert steps[-1]["eligibleEdges"]==len(edges)
    omission={name:evaluate({k:v for k,v in scales.items() if k!=name},anchors["strict"]) for name in scales}
    result=dict(schema="BKL046_ZTF_M20_CALIPER_BREAKPOINTS_V1",sourcePins=PINS,
                milestones=anchors,numberOfEdges=len(edges),breakpoints=steps,
                leaveOneCaliperOutAtStrict=omission,nativeExecutions=0,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(result,file,sort_keys=True,indent=2,allow_nan=False)
        file.write("\n")
    for metric in ("localIntensityDn","robustNoiseDn2","correctedNoiseDn2"):
        values=[(step["multiplier"],step["metrics"][metric]) for step in steps]
        first_possible_nonpositive=next((x for x,v in values if v["minimumMedian"]<=0),None)
        first_both=next((x for x,v in values if v["minimumMedian"]<0<v["maximumMedian"]),None)
        print(metric,first_possible_nonpositive,first_both)
    print("first_five",next(step["multiplier"] for step in steps if step["matches"]==5),
          "breakpoints",len(steps),"edges",len(edges))
    print("omissions", {key:(value["matches"],value["assignments"]) for key,value in omission.items()})


if __name__=="__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))

