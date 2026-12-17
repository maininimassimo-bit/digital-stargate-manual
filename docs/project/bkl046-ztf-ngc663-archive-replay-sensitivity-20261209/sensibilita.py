"""Audit sensitivity of the frozen NGC 663 external transfer to paired omissions."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

RESULT = "e27364281c8ad26420bba0f21db95b533d51fafe5c829c69855d02c88c65fa69"
COHORT = "216ad6fd995d7a315a8c1f1bd44c840bf2c9f66b9fccbcf916d92f7bbd07ecc9"


def load(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Frozen input differs: {path.name}")
    return json.loads(raw)


def median_delta(rows, ids, visits, donor):
    values=[median(rows[i][v][donor] for v in visits)-median(rows[i][v]["nominal"] for v in visits) for i in ids]
    return dict(pairs=len(values),medianDeltaMag=median(values),improved=sum(v<-1e-10 for v in values),
                worsened=sum(v>1e-10 for v in values))


def main(report,cohort,output):
    result, targets = load(report,RESULT),load(cohort,COHORT)
    separation = {r["faint"]:r["separation"] for r in targets["candidates"]}
    visits = result["visits"]
    if len(visits)!=4 or result["completePairs"]!=67 or not result["coverageFloorMet"]:
        raise ValueError("Frozen experiment scope differs")
    audit=[]
    for arm in result["strata"]:
        lo,hi = arm["bounds"]
        for width, comparisons in arm["arms"].items():
            measurements = result["pairScores"][width]
            if any(len(entries)!=4 for entries in measurements.values()):
                raise ValueError("Visit support differs")
            ids = sorted(i for i in measurements if lo<=separation[i]<hi or hi==6 and separation[i]==hi)
            for donor, expected in comparisons.items():
                all_visits = tuple(range(4))
                full=median_delta(measurements,ids,all_visits,donor)
                if full!=expected["nominal"]:
                    raise ValueError("Published paired result did not reproduce")
                omit_visit={v:median_delta(measurements,ids,[j for j in all_visits if j!=n],donor)
                            for n,v in enumerate(visits)}
                omit_pair={p:median_delta(measurements,[i for i in ids if i!=p],all_visits,donor)
                           for p in ids}
                single={v:median_delta(measurements,ids,[n],donor)
                        for n,v in enumerate(visits)}
                audit.append(dict(bounds=[lo,hi],width=width,donor=donor,full=full,
                                  omitVisit=omit_visit,omitPair=omit_pair,singleVisit=single))
    record=dict(schema="BKL046_ZTF_NGC663_OMISSION_AUDIT_V1",resultSha256=RESULT,
                cohortSha256=COHORT,arms=audit,refitted=False,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(record,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
