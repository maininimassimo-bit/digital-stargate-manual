import hashlib
import json
from pathlib import Path
import sys
import statistics


PIN="20a3701dde7c3c507bd387912db3b4e718fe17c53100210fd277e454bc9350b3"
VISITS=("visit01","visit95")


def percentile(values, proportion):
    order=sorted(values)
    rank=proportion*(len(order)-1)
    lo=int(rank)
    hi=min(lo+1,len(order)-1)
    return order[lo]+(rank-lo)*(order[hi]-order[lo])


def metrics(values):
    errors=[value-1 for value in values]
    return dict(n=len(values),medianSigned=statistics.median(errors),
                p90Abs=percentile([abs(x) for x in errors],.9))


def main():
    source,target=map(Path,sys.argv[1:])
    raw=source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PIN:
        raise ValueError("Frozen aperture ledger changed")
    records=json.loads(raw)["sources"]
    cohort=[r for r in records if all(r[v]["status"]=="SATURATED_CORE" for v in VISITS)]
    if len(cohort)!=64:
        raise ValueError("Unexpected shared saturated cohort")
    variants=None
    cubes={}
    for star in cohort:
        visits={}
        for visit in VISITS:
            row=star[visit]
            options={f"r{item['radius']}-c{item['collar']}-a{'-'.join(map(str,item['skyAnnulus']))}":
                     item.get("ratio") if item["status"]=="OK" else None
                     for item in row["apertureSensitivity"]}
            visits[visit]=(row["ratioNormalized"],row["trailPixels"],options)
            if variants is None:
                variants=tuple(options)
            if tuple(options)!=variants:
                raise ValueError("Different aperture menu")
        cubes[star["sourceOrdinal"]]=visits

    availability=[]
    for variant in variants:
        group={visit:[s[visit][2][variant] for s in cubes.values() if s[visit][2][variant] is not None]
               for visit in VISITS}
        common=[s for s in cubes.values() if all(s[v][2][variant] is not None for v in VISITS)]
        availability.append(dict(
            variant=variant, bothVisits=len(common),
            perVisit={v:dict(valid=len(group[v]),refused=len(cohort)-len(group[v]),
                             measured=metrics(group[v]) if group[v] else None) for v in VISITS},
            pairedSameSupport={v:dict(alternative=metrics([s[v][2][variant] for s in common]),
                                      baseline=metrics([s[v][0] for s in common])) for v in VISITS} if common else None,
        ))
    transfers=[]
    for train,test in (VISITS,VISITS[::-1]):
        # A policy must retain at least 90% of stars during training.
        eligible={"baseline"}
        for row in availability:
            if row["perVisit"][train]["valid"] >= .9*len(cohort):
                eligible.add(row["variant"])
        def pick_star(star,key,visit):
            baseline,_,menu=star[visit]
            return baseline if key=="baseline" else menu[key]
        train_shared=[star for star in cubes.values() if all(pick_star(star,key,train) is not None for key in eligible)]
        if len(train_shared)<.9*len(cohort):
            raise ValueError("Comparable training support below threshold")
        train_results={key:metrics([pick_star(star,key,train) for star in train_shared]) for key in sorted(eligible)}
        chosen=min(train_results,key=lambda key:(train_results[key]["p90Abs"],key!="baseline",key))
        test_pairs=[star for star in cubes.values() if pick_star(star,chosen,test) is not None]
        transfers.append(dict(
            train=train,test=test,chosen=chosen,trainingCombinations=train_results,
            evaluationAlternative=metrics([pick_star(star,chosen,test) for star in test_pairs]),
            evaluationBaseline=metrics([star[test][0] for star in test_pairs]),
            refusedInEvaluation=len(cohort)-len(test_pairs),
        ))
    trails=[]
    for visit in VISITS:
        for label,min_pixels,max_pixels in (("0-1",0,1),("2-3",2,3),("4-5",4,5),("6+",6,10000)):
            sub=[star[visit][0] for star in cubes.values() if min_pixels<=star[visit][1]<=max_pixels]
            trails.append(dict(visit=visit,pixels=label,baseline=metrics(sub) if sub else None))
    result=dict(schema="BKL046_GO9433_APERTURE_MASK_TRANSFER_V1",sourceSha256=PIN,sharedCohort=len(cohort),
                availability=availability,transfers=transfers,trailStrata=trails,
                absoluteFluxVerified=False,nativeExecutions=0,scientificClosures=0)
    with target.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
