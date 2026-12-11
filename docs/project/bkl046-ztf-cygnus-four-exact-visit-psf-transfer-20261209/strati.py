"""Check separation strata and pair influence on the frozen four-visit result."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


HERE = Path(__file__).parent
PRIOR = HERE
AUTHORITY = "aa93763588fb2f761bd0912681e5ac11ec5af9defc0ea319dbbb5a768b1350c5"
ARMS = (0.9,1,1.1)
VISITS = ("20180701398715","20180715425949","20180730366562","20180814427847")
FIELDS = ("common","withinVisit","transferred","contrast")


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def paired_stats(differences):
    values = list(differences.values())
    if len(values)<2:
        raise ValueError("Insufficient already-frozen stratum for omission range")
    spread = [median(values[:i]+values[i+1:]) for i in range(len(values))]
    return dict(pairs=len(values), medianDeltaMag=median(values),
                improved=sum(x<0 for x in values), worsened=sum(x>0 for x in values),
                tied=sum(x==0 for x in values), leaveOnePairOutMedianRangeMag=[min(spread),max(spread)])


def observed_cells(raw):
    if (tuple(raw["visits"]),raw["completePairCount"],raw["retainedIsolatedControls"],raw["pairStatusCounts"]) != (VISITS,21,59,{"OK":252}):
        raise ValueError("Unexpected frozen four-visit evidence")
    by_cell = {}
    separations = {}
    cohort = None
    for fold in raw["transferMeasurements"]:
        for row in fold["byVisit"]:
            target = row["target"]
            if set(row["donors"]) != set(VISITS)-{target}:
                raise ValueError("Target visit leaks into correction")
            key = fold["axis"],fold["side"],fold["width"],target
            pairs = {entry["id"]:entry for entry in row["pairs"]}
            if len(pairs) != 21 or key in by_cell:
                raise ValueError("Pair or fold roster differs")
            if cohort is None:
                cohort = set(pairs)
            if set(pairs) != cohort:
                raise ValueError("Pair cohort differs across comparisons")
            for ident, entry in pairs.items():
                current = entry["separationArcsec"]
                if ident in separations and current != separations[ident]:
                    raise ValueError("Pair separation changed")
                separations[ident] = current
            by_cell[key] = pairs
    expected = {(axis,side,w,visit) for axis in ("ra","dec") for side in (0,1) for w in ARMS for visit in VISITS}
    if set(by_cell) != expected:
        raise ValueError("Four-visit factorial roster differs")
    values = {}
    for visit in VISITS:
        for width in ARMS:
            values[visit,width] = {}
            rows = [by_cell[axis,side,width,visit] for axis,side in (("ra",0),("ra",1),("dec",0),("dec",1))]
            for ident in sorted(cohort):
                values[visit,width][ident] = {field:median(abs(row[ident][field]) for row in rows) for field in FIELDS}
    return separations,values


def comparisons(values, strata):
    results = []
    for width in (0.9,1.1):
        for label, ids in strata:
            visits = {}
            changes = {}
            for visit in VISITS:
                candidates, nominal = values[visit,width],values[visit,1]
                endpoints = {
                    "transferVsCommon": {i:candidates[i]["transferred"]-candidates[i]["common"] for i in ids},
                    "transferVsNominalWidth": {i:candidates[i]["transferred"]-nominal[i]["common"] for i in ids},
                    "contrastVsNominalWidth": {i:candidates[i]["contrast"]-nominal[i]["contrast"] for i in ids},
                }
                changes[visit] = endpoints
                visits[visit] = {name:paired_stats(delta) for name,delta in endpoints.items()}
            summary = {}
            for endpoint in next(iter(changes.values())):
                direct = {i:[changes[visit][endpoint][i] for visit in VISITS] for i in ids}
                summary[endpoint] = dict(paired_stats({i:median(diffs) for i,diffs in direct.items()}),
                                         improvedEveryVisit=sum(all(x<0 for x in diffs) for diffs in direct.values()),
                                         worsenedEveryVisit=sum(all(x>0 for x in diffs) for diffs in direct.values()))
            results.append(dict(width=width,stratum=label,byVisit=visits,combinedByPair=summary))
    return results


def main(output):
    plan = json.loads(pinned(HERE/"protocollo-strati.json",AUTHORITY))
    pinned(PRIOR/"protocollo.json",plan["earlierPlanSha256"])
    raw = json.loads(pinned(PRIOR/"riscontro.json",plan["measurementSha256"]))
    if not raw["fourthVisitTested"] or not raw["fourVisitInputSupportVerified"] or raw["scientificClosures"] or raw["nativeExecutions"]:
        raise ValueError("The prior result is not the expected partial scientific evidence")
    separations,values = observed_cells(raw)
    strata = [(f"{low:g}–<{high:g}", sorted(i for i,s in separations.items() if low<=s<high)) for low,high in plan["strata"]]
    if [len(ids) for _,ids in strata] != [6,10,5] or {i for _,ids in strata for i in ids} != set(separations):
        raise ValueError("Separation bins differ from the frozen cohort")
    strata.insert(0,("allPairs",sorted(separations)))
    result = dict(schema=plan["schema"],protocolSha256=AUTHORITY,visits=VISITS,
                  pairCountsByStratum={label:len(ids) for label,ids in strata},comparisons=comparisons(values,strata),
                  fourthVisitTested=True,crossFieldValidated=False,scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
